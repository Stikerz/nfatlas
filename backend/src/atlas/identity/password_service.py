"""Password set + verify.

bcrypt cost 12 per week-3-build-plan §2 Day 3. Password set requires a prior
consumed OTP with purpose='registration' for the user (plan §5 test list).
"""

from __future__ import annotations

import uuid

import bcrypt
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from atlas.audit_log import writer as audit
from atlas.identity import mailhog_sender, otp_service
from atlas.identity.models import User

BCRYPT_COST = 12

# Deliberately NOT a member of `schemas.OTPPurpose`. `POST /otps` is
# unauthenticated and takes a user_id, so any purpose that enum accepts can
# be minted by anyone holding one. Reset codes are issued only by
# `request_reset`, which is keyed on email and says nothing back.
RESET_PURPOSE = "password_reset"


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


class PasswordResetFailed(HTTPException):
    """One error for every way a reset confirmation can fail.

    Wrong code, expired code, unknown address, closed account, no password
    to reset — all 400 `password_reset_failed`. Distinguishing them turns
    this endpoint into an oracle: "is this address registered", and worse,
    "is this named person's account closed", which on a prize platform is
    a disclosure about someone's gambling-related account closure.
    """

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "password_reset_failed",
                "message": "That reset code is not valid. Request a new one.",
            },
        )


async def _resettable_user(session: AsyncSession, *, email: str) -> User | None:
    """The user a reset may act on, or None. Never raises, never discloses.

    Three conditions, and each exists because of something that has
    already gone wrong here:

    1. The account exists.
    2. It is not closed (ADR-010). Closure is permanent, and REVIEW-005
       found a password-writing path that reopened accounts because nobody
       asked this question on it. Asking it here is not optional.
    3. A password is already set. An account mid-registration has nothing
       to reset and belongs in the registration flow; letting reset finish
       registration would be a second, quieter route to setting a first
       password on an account you do not own.
    """
    user = (
        await session.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()
    if user is None:
        return None
    if user.password_hash is None:
        return None

    # Imported inside the function: a module-level import here is the
    # cycle password_service -> self_exclusion -> session_service ->
    # password_service. Same reason as in set_password.
    from atlas.identity import self_exclusion

    if user.status == "closed" or await self_exclusion.is_excluded(
        session, user_id=user.id
    ):
        return None
    return user


async def request_reset(session: AsyncSession, *, email: str) -> bool:
    """Issue a reset code if the address can have one. Returns whether it did.

    The return value is for the caller's audit trail, NOT for the HTTP
    response: the endpoint answers 202 either way. Every branch that ends
    without sending — unknown address, closed account, no password yet,
    rate limited — must be indistinguishable from the branch that sends.

    Rate limiting is swallowed on purpose. `otp_service.issue` raises 429
    on the second request inside a minute; surfacing it would rebuild the
    enumeration oracle out of the limiter, answering "this address is
    registered" for any account an attacker had just probed.
    """
    user = await _resettable_user(session, email=email)
    if user is None:
        return False

    try:
        otp, code = await otp_service.issue(
            session, user_id=user.id, purpose=RESET_PURPOSE
        )
    except otp_service.RateLimited:
        return False

    await mailhog_sender.send_otp(
        phone_e164=user.phone_e164, code=code, purpose=RESET_PURPOSE
    )
    await audit.append(
        session,
        actor_type="user",
        actor_id=str(user.id),
        event_name="user.password_reset_requested",
        subject_type="user",
        subject_id=str(user.id),
        payload={"user_id": str(user.id), "otp_id": str(otp.id)},
    )
    return True


async def confirm_reset(
    session: AsyncSession,
    *,
    email: str,
    code: str,
    plaintext: str,
) -> None:
    """Consume a reset code and replace the password. Raises on any failure.

    Re-checks every condition `request_reset` checked, rather than
    trusting that holding a code implies they still hold. An account can
    be closed between the two calls, and a code issued before closure must
    not be spendable after it. REVIEW-005's takeover existed because one
    guard was assumed to be enough.

    Revokes every live session. A reset asserts the old credential may be
    burned; leaving sessions alive would let an attacker who had already
    logged in keep their access at the exact moment the owner is trying to
    take the account back.

    Writes `password_hash` and nothing else. In particular it must never
    touch `status` — that is how `set_password` resurrected closed
    accounts, and `check_status_writers.py` cannot see it here because
    this module is already on its allowlist.
    """
    user = await _resettable_user(session, email=email)
    if user is None:
        raise PasswordResetFailed()

    try:
        await otp_service.verify(
            session, user_id=user.id, purpose=RESET_PURPOSE, code=code
        )
    except otp_service.OTPVerificationFailed as exc:
        raise PasswordResetFailed() from exc

    user.password_hash = hash_password(plaintext)
    await session.flush()

    from atlas.identity import session_service

    revoked = await session_service.revoke_all_for_user(
        session, user_id=user.id, revoked_by="user"
    )

    await audit.append(
        session,
        actor_type="user",
        actor_id=str(user.id),
        event_name="user.password_reset_completed",
        subject_type="user",
        subject_id=str(user.id),
        payload={"user_id": str(user.id), "sessions_revoked": revoked},
    )
