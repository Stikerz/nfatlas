"""Identity HTTP routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from atlas.admin import service as admin_service
from atlas.db import get_session
from atlas.idempotency.dependency import IdempotencyGuard, idempotency_guard
from atlas.identity import (
    mailhog_sender,
    otp_service,
    password_service,
    self_exclusion,
    session_service,
)
from atlas.identity import (
    service as identity_service,
)
from atlas.identity.auth import current_session
from atlas.identity.models import Session as SessionRow
from atlas.identity.models import User
from atlas.identity.schemas import (
    OTPIssueRequest,
    OTPIssueResponse,
    OTPVerifyRequest,
    OTPVerifyResponse,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    PasswordSetRequest,
    RegisterRequest,
    RegisterResponse,
    SelfExcludeRequest,
    SelfExcludeResponse,
    SelfExclusionList,
    SelfExclusionSummary,
    SessionCreateRequest,
    SessionCreateResponse,
    SessionCurrentResponse,
)

router = APIRouter(prefix="/api/v1", tags=["identity"])

_REGISTER = "POST /api/v1/users"
_OTP_ISSUE = "POST /api/v1/otps"
_OTP_VERIFY = "POST /api/v1/otps/verify"
_PASSWORD_SET = "POST /api/v1/users/{id}/password"
_PASSWORD_RESET_REQUEST = "POST /api/v1/password-resets"
_PASSWORD_RESET_CONFIRM = "POST /api/v1/password-resets/confirm"
_SESSION_CREATE = "POST /api/v1/sessions"
_SELF_EXCLUDE = "POST /api/v1/users/me/self-exclude"


@router.post(
    "/users",
    status_code=status.HTTP_201_CREATED,
    response_model=RegisterResponse,
)
async def register(
    body: RegisterRequest,
    db: AsyncSession = Depends(get_session),
    idempotency: IdempotencyGuard = Depends(idempotency_guard(endpoint=_REGISTER)),
) -> RegisterResponse:
    if idempotency.cached_response is not None:
        return RegisterResponse.model_validate(idempotency.cached_response)
    response = await identity_service.register(db, body)
    await idempotency.record(
        db,
        status_code=status.HTTP_201_CREATED,
        response_body=response.model_dump(mode="json"),
    )
    await db.commit()
    return response


@router.post(
    "/otps",
    status_code=status.HTTP_201_CREATED,
    response_model=OTPIssueResponse,
)
async def issue_otp(
    body: OTPIssueRequest,
    db: AsyncSession = Depends(get_session),
    idempotency: IdempotencyGuard = Depends(idempotency_guard(endpoint=_OTP_ISSUE)),
) -> OTPIssueResponse:
    if idempotency.cached_response is not None:
        return OTPIssueResponse.model_validate(idempotency.cached_response)

    otp, code = await otp_service.issue(db, user_id=body.user_id, purpose=body.purpose)

    # Look up phone for mailhog wire address.
    from atlas.identity.models import User

    user = await db.get(User, body.user_id)
    assert user is not None  # unknown_user already raised
    await mailhog_sender.send_otp(
        phone_e164=user.phone_e164,
        code=code,
        purpose=body.purpose,
    )

    response = OTPIssueResponse(otp_id=otp.id, expires_at=otp.expires_at)
    await idempotency.record(
        db,
        status_code=status.HTTP_201_CREATED,
        response_body=response.model_dump(mode="json"),
    )
    await db.commit()
    return response


@router.post(
    "/otps/verify",
    status_code=status.HTTP_200_OK,
    response_model=OTPVerifyResponse,
)
async def verify_otp(
    body: OTPVerifyRequest,
    db: AsyncSession = Depends(get_session),
    idempotency: IdempotencyGuard = Depends(idempotency_guard(endpoint=_OTP_VERIFY)),
) -> OTPVerifyResponse:
    if idempotency.cached_response is not None:
        return OTPVerifyResponse.model_validate(idempotency.cached_response)

    try:
        await otp_service.verify(
            db, user_id=body.user_id, purpose=body.purpose, code=body.code
        )
    except otp_service.OTPVerificationFailed as exc:
        # Persist the otp.verification_failed audit event (plan §5) AND the
        # cached 400 response — retries with the same key get the same 400
        # per ADR-004.
        await idempotency.record(
            db,
            status_code=exc.status_code,
            response_body=exc.detail if isinstance(exc.detail, dict) else {"detail": exc.detail},
        )
        await db.commit()
        raise

    response = OTPVerifyResponse(verified=True)
    await idempotency.record(
        db,
        status_code=status.HTTP_200_OK,
        response_body=response.model_dump(mode="json"),
    )
    await db.commit()
    return response


@router.post(
    "/users/{user_id}/password",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def set_password(
    user_id: uuid.UUID,
    body: PasswordSetRequest,
    db: AsyncSession = Depends(get_session),
    idempotency: IdempotencyGuard = Depends(idempotency_guard(endpoint=_PASSWORD_SET)),
) -> None:
    if idempotency.cached_response is not None:
        return None

    await password_service.set_password(db, user_id=user_id, plaintext=body.password)
    await idempotency.record(db, status_code=status.HTTP_204_NO_CONTENT, response_body={})
    await db.commit()
    return None


@router.post(
    "/password-resets",
    status_code=status.HTTP_202_ACCEPTED,
)
async def request_password_reset(
    body: PasswordResetRequest,
    db: AsyncSession = Depends(get_session),
    idempotency: IdempotencyGuard = Depends(
        idempotency_guard(endpoint=_PASSWORD_RESET_REQUEST)
    ),
) -> dict[str, str]:
    """Start a password reset. Always 202, whatever the address is.

    FINDING-001 §5.2. Until this existed, a user who forgot their password
    had no route back in: the app told them to contact support, and
    REVIEW-006 §4 found support has no published address.

    **The uniform response is the security property, not politeness.** A
    reset endpoint that answers differently for a registered address hands
    over a membership list for a prize platform, and answering differently
    for a closed account discloses that a named person closed theirs over
    gambling-related harm. Unknown address, closed account, no password
    yet, rate limited: one answer.
    """
    accepted = {"status": "accepted"}
    if idempotency.cached_response is not None:
        return accepted

    await password_service.request_reset(db, email=body.email)

    await idempotency.record(
        db, status_code=status.HTTP_202_ACCEPTED, response_body=accepted
    )
    await db.commit()
    return accepted


@router.post(
    "/password-resets/confirm",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def confirm_password_reset(
    body: PasswordResetConfirmRequest,
    db: AsyncSession = Depends(get_session),
    idempotency: IdempotencyGuard = Depends(
        idempotency_guard(endpoint=_PASSWORD_RESET_CONFIRM)
    ),
) -> None:
    """Spend a reset code. One error shape for every failure.

    Re-checks what the request endpoint checked rather than treating a
    valid code as proof the account is still resettable — an account can
    be closed in between, and REVIEW-005's takeover existed because one
    guard was assumed to be enough.
    """
    if idempotency.cached_response is not None:
        return None

    try:
        await password_service.confirm_reset(
            db, email=body.email, code=body.code, plaintext=body.password
        )
    except password_service.PasswordResetFailed as exc:
        # Cache the 400 like the OTP-verify route does: a retry with the
        # same key gets the same answer (ADR-004) rather than a second
        # attempt at the limiter's expense. The failed OTP attempt the
        # otp_service already recorded is kept by this commit.
        await idempotency.record(
            db,
            status_code=exc.status_code,
            response_body=exc.detail if isinstance(exc.detail, dict) else {},
        )
        await db.commit()
        raise

    await idempotency.record(
        db, status_code=status.HTTP_204_NO_CONTENT, response_body={}
    )
    await db.commit()
    return None


@router.post(
    "/sessions",
    status_code=status.HTTP_201_CREATED,
    response_model=SessionCreateResponse,
)
async def create_session(
    body: SessionCreateRequest,
    request: Request,
    db: AsyncSession = Depends(get_session),
    idempotency: IdempotencyGuard = Depends(idempotency_guard(endpoint=_SESSION_CREATE)),
) -> SessionCreateResponse:
    if idempotency.cached_response is not None:
        return SessionCreateResponse.model_validate(idempotency.cached_response)

    row, token = await session_service.create(
        db,
        email=str(body.email),
        password=body.password,
        ip_addr=request.client.host if request.client else None,
        user_agent=request.headers.get("User-Agent"),
    )
    response = SessionCreateResponse(
        session_id=row.id,
        user_id=row.user_id,
        access_token=token,
        expires_at=row.expires_at,
    )
    await idempotency.record(
        db,
        status_code=status.HTTP_201_CREATED,
        response_body=response.model_dump(mode="json"),
    )
    await db.commit()
    return response


@router.post(
    "/sessions/current/logout",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def logout(
    db: AsyncSession = Depends(get_session),
    session: SessionRow = Depends(current_session),
) -> None:
    await session_service.revoke_current(db, session_id=session.id)
    await db.commit()
    return None


@router.get(
    "/sessions/current",
    status_code=status.HTTP_200_OK,
    response_model=SessionCurrentResponse,
)
async def get_current_session(
    db: AsyncSession = Depends(get_session),
    session: SessionRow = Depends(current_session),
) -> SessionCurrentResponse:
    user = await db.get(User, session.user_id)
    assert user is not None  # active session implies existing user
    roles = await admin_service.roles_for(db, user_id=session.user_id)
    return SessionCurrentResponse(
        session_id=session.id,
        user_id=session.user_id,
        email=user.email,
        issued_at=session.issued_at,
        expires_at=session.expires_at,
        roles=roles,
        is_admin=admin_service.SUPERADMIN_ROLE in roles,
    )


@router.post(
    "/users/me/self-exclude",
    status_code=status.HTTP_201_CREATED,
    response_model=SelfExcludeResponse,
)
async def self_exclude(
    body: SelfExcludeRequest,
    db: AsyncSession = Depends(get_session),
    session: SessionRow = Depends(current_session),
    idempotency: IdempotencyGuard = Depends(
        idempotency_guard(endpoint=_SELF_EXCLUDE)
    ),
) -> SelfExcludeResponse:
    """Permanent self-exclusion (ADR-010 Phase A).

    One-way door. Closes the account, revokes every session including this
    one, and writes the exclusion registry row. There is no un-exclude
    endpoint and there will not be one in V1.

    `confirmation` must be the literal "EXCLUDE" (enforced by the schema)
    and `otp_code` must be a valid `login_mfa` OTP, per ADR-010's
    confirmation requirements. The client requests that OTP via
    POST /api/v1/otps immediately beforehand.
    """
    if idempotency.cached_response is not None:
        return SelfExcludeResponse.model_validate(idempotency.cached_response)

    # MFA challenge. Raises OTPVerificationFailed (401) on a bad or expired
    # code — deliberately before any state change, so a failed challenge
    # leaves the account untouched.
    await otp_service.verify(
        db,
        user_id=session.user_id,
        purpose="login_mfa",
        code=body.otp_code,
    )

    row, sessions_revoked = await self_exclusion.exclude(
        db, user_id=session.user_id
    )

    response = SelfExcludeResponse(
        user_id=row.user_id,
        excluded_at=row.excluded_at,
        sessions_revoked=sessions_revoked,
    )
    await idempotency.record(
        db,
        status_code=status.HTTP_201_CREATED,
        response_body=response.model_dump(mode="json"),
    )
    await db.commit()
    return response


@router.get(
    "/self-exclusions",
    status_code=status.HTTP_200_OK,
    response_model=SelfExclusionList,
)
async def list_self_exclusions(
    db: AsyncSession = Depends(get_session),
    session: SessionRow = Depends(current_session),
) -> SelfExclusionList:
    """Operator read-only list (ADR-010 Phase A, plan item A6).

    Read-only by design. There is no companion DELETE or PATCH: V1
    exclusion is permanent and the absence of an un-exclude affordance is
    part of the enforcement (ADR-010 amendment §Invariants added). An
    operator who needs to discuss a case does so with the user, not with
    this table.
    """
    if not await admin_service.is_superadmin(db, user_id=session.user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "operator_role_required",
                "message": "Self-exclusion registry access is an operator action.",
            },
        )

    rows = await self_exclusion.list_all(db)
    items: list[SelfExclusionSummary] = []
    for row in rows:
        user = await db.get(User, row.user_id)
        items.append(
            SelfExclusionSummary(
                user_id=row.user_id,
                email=user.email if user is not None else "(deleted)",
                excluded_at=row.excluded_at,
                excluded_by=row.excluded_by,
                excluded_by_id=row.excluded_by_id,
                reason=row.reason,
                bvn_enforced=row.bvn_hash is not None,
            )
        )
    return SelfExclusionList(items=items)
