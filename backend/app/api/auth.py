from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import get_settings
from app.core.database import get_db_connection
from app.core.rate_limit import rate_limit
from app.core.security import (
    AuthenticatedUser,
    create_token,
    decode_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)
from app.models.schemas import (
    DemoTenantInfo,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TenantUserCreate,
    TenantUserOut,
    TokenResponse,
    UserProfile,
)
from app.services.seed import DEMO_TENANTS

router = APIRouter(prefix="/api/auth", tags=["Authentication & Multi-Tenancy"])


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or f"org-{uuid.uuid4().hex[:6]}"


def _log_audit(tenant_id: str, user_id: str, email: str, action: str, resource: str, meta: dict | None = None) -> None:
    with get_db_connection() as conn:
        conn.execute(
            """
            INSERT INTO audit_logs (id, tenant_id, user_id, user_email, action, resource, metadata_json, latency_ms, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"aud_{uuid.uuid4().hex[:12]}",
                tenant_id,
                user_id,
                email,
                action,
                resource,
                json.dumps(meta or {}),
                0.0,
                datetime.now(timezone.utc).isoformat(),
            ),
        )


def _issue_tokens(user: UserProfile) -> TokenResponse:
    settings = get_settings()
    access = create_token(
        subject=user.user_id,
        tenant_id=user.tenant_id,
        role=user.role,
        email=user.email,
        token_type="access",
    )
    refresh = create_token(
        subject=user.user_id,
        tenant_id=user.tenant_id,
        role=user.role,
        email=user.email,
        token_type="refresh",
    )
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=user,
    )


@router.get("/demo-tenants", response_model=list[DemoTenantInfo])
def list_demo_tenants() -> list[DemoTenantInfo]:
    """Lists pre-seeded demo workspaces when ENABLE_DEMO_MODE=true."""
    if not get_settings().ENABLE_DEMO_MODE:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo workspaces are disabled in this deployment.",
        )

    with get_db_connection() as conn:
        counts = {
            row["tenant_id"]: row["cnt"]
            for row in conn.execute("SELECT tenant_id, COUNT(*) AS cnt FROM documents GROUP BY tenant_id").fetchall()
        }

    return [
        DemoTenantInfo(
            tenant_name=t["name"],
            tenant_slug=t["slug"],
            industry=t["industry"],
            email=t["admin_email"],
            password=t["admin_password"],
            role=t["role"],
            document_count=counts.get(t["tenant_id"], len(t["docs"])),
            language=t.get("language", "en"),
        )
        for t in DEMO_TENANTS
    ]


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("auth_register", "RATE_LIMIT_AUTH_PER_MIN"))],
)
def register_organization(req: RegisterRequest) -> TokenResponse:
    email_norm = req.email.strip().lower()
    now = datetime.now(timezone.utc).isoformat()
    tenant_id = f"ten_{uuid.uuid4().hex[:10]}"
    user_id = f"usr_{uuid.uuid4().hex[:10]}"
    base_slug = _slugify(req.organization_name)
    slug = f"{base_slug}-{uuid.uuid4().hex[:4]}"
    namespace = f"ns_{slug.replace('-', '_')}"

    with get_db_connection() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email_norm,)).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        conn.execute(
            """
            INSERT INTO tenants (id, name, slug, plan, vector_namespace, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (tenant_id, req.organization_name.strip(), slug, "enterprise", namespace, now),
        )
        conn.execute(
            """
            INSERT INTO users (id, tenant_id, email, full_name, password_hash, role, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, tenant_id, email_norm, req.full_name.strip(), hash_password(req.password), "owner", now),
        )

    _log_audit(tenant_id, user_id, email_norm, "TENANT_CREATED", f"tenant:{slug}", {"plan": "enterprise"})
    profile = UserProfile(
        user_id=user_id,
        tenant_id=tenant_id,
        tenant_name=req.organization_name.strip(),
        tenant_slug=slug,
        email=email_norm,
        full_name=req.full_name.strip(),
        role="owner",
    )
    return _issue_tokens(profile)


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(rate_limit("auth_login", "RATE_LIMIT_AUTH_PER_MIN"))],
)
def login(req: LoginRequest) -> TokenResponse:
    email_norm = req.email.strip().lower()
    with get_db_connection() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.tenant_id, u.email, u.full_name, u.password_hash, u.role,
                   t.name AS tenant_name, t.slug AS tenant_slug
            FROM users u
            JOIN tenants t ON u.tenant_id = t.id
            WHERE u.email = ?
            """,
            (email_norm,),
        ).fetchone()

    if not row or not verify_password(req.password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    _log_audit(row["tenant_id"], row["id"], row["email"], "AUTH_LOGIN", "jwt:access_token")
    profile = UserProfile(
        user_id=row["id"],
        tenant_id=row["tenant_id"],
        tenant_name=row["tenant_name"],
        tenant_slug=row["tenant_slug"],
        email=row["email"],
        full_name=row["full_name"],
        role=row["role"],
    )
    return _issue_tokens(profile)


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(req: RefreshRequest) -> TokenResponse:
    payload = decode_token(req.refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token required.")

    with get_db_connection() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.tenant_id, u.email, u.full_name, u.role,
                   t.name AS tenant_name, t.slug AS tenant_slug
            FROM users u
            JOIN tenants t ON u.tenant_id = t.id
            WHERE u.id = ? AND u.tenant_id = ?
            """,
            (payload.get("sub"), payload.get("tenant_id")),
        ).fetchone()

    if not row:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token subject.")

    profile = UserProfile(
        user_id=row["id"],
        tenant_id=row["tenant_id"],
        tenant_name=row["tenant_name"],
        tenant_slug=row["tenant_slug"],
        email=row["email"],
        full_name=row["full_name"],
        role=row["role"],
    )
    return _issue_tokens(profile)


@router.get("/me", response_model=UserProfile)
def get_me(user: AuthenticatedUser = Depends(get_current_user)) -> UserProfile:
    return UserProfile(
        user_id=user.user_id,
        tenant_id=user.tenant_id,
        tenant_name=user.tenant_name,
        tenant_slug=user.tenant_slug,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
    )


@router.get("/users", response_model=list[TenantUserOut])
def list_tenant_users(user: AuthenticatedUser = Depends(get_current_user)) -> list[TenantUserOut]:
    """Lists team members scoped strictly to the authenticated user's tenant."""
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, tenant_id, email, full_name, role, created_at
            FROM users
            WHERE tenant_id = ?
            ORDER BY created_at ASC
            """,
            (user.tenant_id,),
        ).fetchall()
    return [
        TenantUserOut(
            user_id=r["id"],
            tenant_id=r["tenant_id"],
            email=r["email"],
            full_name=r["full_name"],
            role=r["role"],
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.post("/users", response_model=TenantUserOut, status_code=status.HTTP_201_CREATED)
def create_tenant_user(
    req: TenantUserCreate,
    user: AuthenticatedUser = Depends(require_roles("owner", "admin")),
) -> TenantUserOut:
    """Provisions an additional RBAC user (admin, member, viewer) inside the caller's tenant."""
    email_norm = req.email.strip().lower()
    user_id = f"usr_{uuid.uuid4().hex[:10]}"
    now = datetime.now(timezone.utc).isoformat()

    with get_db_connection() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email_norm,)).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists.",
            )
        conn.execute(
            """
            INSERT INTO users (id, tenant_id, email, full_name, password_hash, role, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, user.tenant_id, email_norm, req.full_name.strip(), hash_password(req.password), req.role, now),
        )

    _log_audit(
        user.tenant_id,
        user.user_id,
        user.email,
        "RBAC_USER_CREATED",
        f"user:{user_id}",
        {"role": req.role},
    )
    return TenantUserOut(
        user_id=user_id,
        tenant_id=user.tenant_id,
        email=email_norm,
        full_name=req.full_name.strip(),
        role=req.role,
        created_at=now,
    )
