"""Password set + verify.

bcrypt cost 12 per week-3-build-plan §2 Day 3. Password set requires a prior
consumed OTP with purpose='registration' for the user (plan §5 test list).
"""

from __future__ import annotations

import uuid

import bcrypt
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from atlas.audit_log import writer as audit
from atlas.identity import otp_service
from atlas.identity.models import User

BCRYPT_COST = 12


class OTPPrerequisiteMissing(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "otp_prerequisite_missing",
                "message": "Verify a registration OTP before setting a password.",
            },
        )


class PasswordAlreadySet(HTTPException):
    """This account already has a password. Registration sets it once; any
    later change must go through a reset flow that proves identity."""

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "password_already_set",
                "message": "This account already has a password.",
            },
        )


class AccountClosedForPasswordSet(HTTPException):
    """The account is permanently closed (ADR-010). Setting a password must
    not become a route back in."""

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "account_closed",
                "message": "This account has been closed and cannot be reopened.",
            },
        )


class InvalidCredentials(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "invalid_credentials",
                "message": "Email or password is incorrect.",
            },
        )


def hash_password(plaintext: str) -> str:
    return bcrypt.hashpw(
        plaintext.encode("utf-8"),
        bcrypt.gensalt(rounds=BCRYPT_COST),
    ).decode("utf-8")


def verify_password(plaintext: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plaintext.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


async def set_password(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    plaintext: str,
) -> None:
    """Set the password during REGISTRATION only. Not a reset.

    SECURITY (2026-11-30). This endpoint is unauthenticated — it has to be,
    because registration happens before a session exists — and its only
    guard was "has this user ever verified a registration OTP". That is
    permanently true once someone registers, so anyone holding a user_id
    could set that account's password and sign in as them. Verified live:
    HTTP 204, then a successful login as the victim.

    It also set `status = "active"` unconditionally, which reactivated
    self-excluded accounts and defeated ADR-010's irreversibility at the
    login gate.

    Three conditions close both:

    1. Refuse if a password is already set. Registration sets it exactly
       once; every later change belongs to a reset flow that proves
       identity. This is the condition that closes the takeover, because
       every registered account has a password.
    2. Refuse for a self-excluded user. ADR-010 permits no reversal, and
       this path must not become one.
    3. Only promote `pending_verification`. Never resurrect `closed`.
    """
    user = await session.get(User, user_id)
    if user is None:
        raise otp_service.UnknownUser()

    if user.password_hash is not None:
        raise PasswordAlreadySet()

    # Imported inside the function on purpose. A module-level import here
    # is a cycle: password_service -> self_exclusion -> session_service ->
    # password_service. It passed the test suite (pytest happens to import
    # in a benign order) and crashed `make bootstrap`, which the demo
    # rehearsal caught. Keep it local.
    from atlas.identity import self_exclusion

    if await self_exclusion.is_excluded(session, user_id=user_id):
        raise AccountClosedForPasswordSet()

    if not await otp_service.user_has_verified_otp(
        session, user_id=user_id, purpose="registration"
    ):
        raise OTPPrerequisiteMissing()

    user.password_hash = hash_password(plaintext)
    if user.status == "pending_verification":
        user.status = "active"
    await session.flush()

    await audit.append(
        session,
        actor_type="user",
        actor_id=str(user_id),
        event_name="user.password_set",
        subject_type="user",
        subject_id=str(user_id),
        payload={"user_id": str(user_id)},
    )
