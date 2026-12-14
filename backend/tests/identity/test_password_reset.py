"""Password reset — integration tests against real Postgres.

Closes FINDING-001 §5.2. Until now a user who forgot their password had no
route back into their account: the sign-in screen told them to contact
support, and REVIEW-006 §4 found that support has no published address.
The only recovery Atlas offered was a channel that does not exist.

Two properties dominate this suite, and both are here because of things
that have already gone wrong in this repo:

1.  **The request endpoint must not reveal whether an email is
    registered.** Every outcome is 202 — unknown address, closed account,
    rate limited, no password yet. An enumeration oracle on a
    prize-platform user list is worth money.

2.  **A closed account (ADR-010) must never be reset.** This is exactly
    the class of REVIEW-005's unauthenticated takeover: a path that
    writes `password_hash` and reopens an account nobody meant to reopen.
    Checked at both ends — no code is ever issued, and a code that
    somehow exists is refused anyway.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from datetime import date

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from atlas.identity import mailhog_sender, self_exclusion
from atlas.identity.models import OTP, Session, User

RESET_PURPOSE = "password_reset"
OLD_PASSWORD = "OriginalPassw0rd!"
NEW_PASSWORD = "BrandNewPassw0rd!"


@pytest.fixture(autouse=True)
def _stub_mailhog(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[tuple[str, str, str]]]:
    sent: list[tuple[str, str, str]] = []

    async def _stub(*, phone_e164: str, code: str, purpose: str) -> None:
        sent.append((phone_e164, code, purpose))

    monkeypatch.setattr(mailhog_sender, "send_otp", _stub)
    yield sent


async def _registered_user(
    client: AsyncClient,
    sent: list[tuple[str, str, str]],
    *,
    with_password: bool = True,
) -> tuple[uuid.UUID, str]:
    """Register, verify, and (by default) set a password. Returns (id, email)."""
    email = f"ngozi-{uuid.uuid4().hex[:8]}@example.com"
    phone = f"+23480{uuid.uuid4().int % 100000000:08d}"
    response = await client.post(
        "/api/v1/users",
        json={
            "email": email,
            "phone_e164": phone,
            "date_of_birth": date(1990, 5, 2).isoformat(),
            "terms_accepted": True,
        },
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert response.status_code == 201, response.text
    user_id = uuid.UUID(response.json()["user_id"])

    await client.post(
        "/api/v1/otps",
        json={"user_id": str(user_id), "purpose": "registration"},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    code = sent[-1][1]
    await client.post(
        "/api/v1/otps/verify",
        json={"user_id": str(user_id), "purpose": "registration", "code": code},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )

    if with_password:
        response = await client.post(
            f"/api/v1/users/{user_id}/password",
            json={"password": OLD_PASSWORD},
            headers={"Idempotency-Key": str(uuid.uuid4())},
        )
        assert response.status_code == 204, response.text

    return user_id, email


async def _request_reset(client: AsyncClient, email: str) -> None:
    response = await client.post(
        "/api/v1/password-resets",
        json={"email": email},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert response.status_code == 202, response.text


async def _login(client: AsyncClient, email: str, password: str) -> int:
    response = await client.post(
        "/api/v1/sessions",
        json={"email": email, "password": password},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    return response.status_code


class TestRequestRevealsNothing:
    async def test_unknown_email_is_accepted_and_sends_nothing(
        self, client: AsyncClient, _stub_mailhog: list[tuple[str, str, str]]
    ) -> None:
        before = len(_stub_mailhog)
        await _request_reset(client, "nobody-at-all@example.com")
        assert len(_stub_mailhog) == before, "a code was sent for an unknown address"

    async def test_known_email_is_accepted_and_sends_a_reset_code(
        self, client: AsyncClient, _stub_mailhog: list[tuple[str, str, str]]
    ) -> None:
        _, email = await _registered_user(client, _stub_mailhog)
        before = len(_stub_mailhog)

        await _request_reset(client, email)

        assert len(_stub_mailhog) == before + 1
        assert _stub_mailhog[-1][2] == RESET_PURPOSE

    async def test_closed_account_is_accepted_and_sends_nothing(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
        _stub_mailhog: list[tuple[str, str, str]],
    ) -> None:
        """ADR-010. Closure is permanent; reset must not be a way back in.

        The response is identical to a live account's, because telling an
        attacker "this one is closed" is itself a disclosure about a named
        person's gambling-related account closure.
        """
        user_id, email = await _registered_user(client, _stub_mailhog)
        await self_exclusion.exclude(db_session, user_id=user_id)
        await db_session.commit()
        before = len(_stub_mailhog)

        await _request_reset(client, email)

        assert len(_stub_mailhog) == before, "a reset code was sent to a closed account"

    async def test_account_without_a_password_is_accepted_and_sends_nothing(
        self, client: AsyncClient, _stub_mailhog: list[tuple[str, str, str]]
    ) -> None:
        """Nothing to reset. They belong in registration, not recovery."""
        _, email = await _registered_user(client, _stub_mailhog, with_password=False)
        before = len(_stub_mailhog)

        await _request_reset(client, email)

        assert len(_stub_mailhog) == before

    async def test_rate_limiting_does_not_leak_through_the_status_code(
        self, client: AsyncClient, _stub_mailhog: list[tuple[str, str, str]]
    ) -> None:
        """otp_service allows one code per 60s per (user, purpose).

        If that 429 reached the caller, the endpoint would answer "this
        address is registered" for every account that had just been
        probed — the enumeration oracle, rebuilt out of a rate limiter.
        """
        _, email = await _registered_user(client, _stub_mailhog)
        await _request_reset(client, email)
        before = len(_stub_mailhog)

        await _request_reset(client, email)  # asserts 202

        assert len(_stub_mailhog) == before, "the limiter should have suppressed this"


class TestConfirm:
    async def test_sets_the_new_password_and_retires_the_old_one(
        self, client: AsyncClient, _stub_mailhog: list[tuple[str, str, str]]
    ) -> None:
        _, email = await _registered_user(client, _stub_mailhog)
        await _request_reset(client, email)
        code = _stub_mailhog[-1][1]

        response = await client.post(
            "/api/v1/password-resets/confirm",
            json={"email": email, "code": code, "password": NEW_PASSWORD},
            headers={"Idempotency-Key": str(uuid.uuid4())},
        )
        assert response.status_code == 204, response.text

        assert await _login(client, email, NEW_PASSWORD) == 201
        assert await _login(client, email, OLD_PASSWORD) == 401

    async def test_revokes_every_session_the_user_already_had(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
        _stub_mailhog: list[tuple[str, str, str]],
    ) -> None:
        """A reset is an assertion that the old credential may be burned.

        Leaving live sessions behind would mean an attacker who had logged
        in keeps their access precisely when the real owner is trying to
        take the account back.
        """
        user_id, email = await _registered_user(client, _stub_mailhog)
        assert await _login(client, email, OLD_PASSWORD) == 201
        assert await _login(client, email, OLD_PASSWORD) == 201

        live = (
            await db_session.execute(
                select(Session).where(
                    Session.user_id == user_id, Session.revoked_at.is_(None)
                )
            )
        ).scalars().all()
        assert len(live) == 2

        await _request_reset(client, email)
        code = _stub_mailhog[-1][1]
        await client.post(
            "/api/v1/password-resets/confirm",
            json={"email": email, "code": code, "password": NEW_PASSWORD},
            headers={"Idempotency-Key": str(uuid.uuid4())},
        )

        db_session.expire_all()
        still_live = (
            await db_session.execute(
                select(Session).where(
                    Session.user_id == user_id, Session.revoked_at.is_(None)
                )
            )
        ).scalars().all()
        assert still_live == []

    async def test_wrong_code_fails_without_saying_why(
        self, client: AsyncClient, _stub_mailhog: list[tuple[str, str, str]]
    ) -> None:
        _, email = await _registered_user(client, _stub_mailhog)
        await _request_reset(client, email)

        response = await client.post(
            "/api/v1/password-resets/confirm",
            json={"email": email, "code": "000000", "password": NEW_PASSWORD},
            headers={"Idempotency-Key": str(uuid.uuid4())},
        )

        assert response.status_code == 400
        assert response.json()["detail"]["code"] == "password_reset_failed"
        assert await _login(client, email, OLD_PASSWORD) == 201

    async def test_unknown_email_fails_the_same_way_as_a_wrong_code(
        self, client: AsyncClient
    ) -> None:
        response = await client.post(
            "/api/v1/password-resets/confirm",
            json={
                "email": "nobody-at-all@example.com",
                "code": "000000",
                "password": NEW_PASSWORD,
            },
            headers={"Idempotency-Key": str(uuid.uuid4())},
        )
        assert response.status_code == 400
        assert response.json()["detail"]["code"] == "password_reset_failed"

    async def test_closed_account_is_refused_even_holding_a_valid_code(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
        _stub_mailhog: list[tuple[str, str, str]],
    ) -> None:
        """Defence in depth, and the lesson of REVIEW-005.

        The request endpoint already refuses to issue for a closed
        account. This asserts the second gate: someone who obtained a code
        BEFORE closing the account cannot spend it afterwards. The
        takeover bug existed because one guard was assumed to be enough.
        """
        user_id, email = await _registered_user(client, _stub_mailhog)
        await _request_reset(client, email)
        code = _stub_mailhog[-1][1]

        await self_exclusion.exclude(db_session, user_id=user_id)
        await db_session.commit()

        response = await client.post(
            "/api/v1/password-resets/confirm",
            json={"email": email, "code": code, "password": NEW_PASSWORD},
            headers={"Idempotency-Key": str(uuid.uuid4())},
        )

        assert response.status_code == 400
        assert response.json()["detail"]["code"] == "password_reset_failed"
        db_session.expire_all()
        user = await db_session.get(User, user_id)
        assert user is not None
        assert user.status == "closed", "a reset must never reopen a closed account"


class TestBoundaries:
    async def test_the_public_otp_endpoint_cannot_mint_a_reset_code(
        self, client: AsyncClient, _stub_mailhog: list[tuple[str, str, str]]
    ) -> None:
        """`password_reset` is deliberately NOT in the public OTPPurpose.

        `POST /otps` is unauthenticated and takes a user_id, so anything it
        can mint, anyone holding a user_id can mint. Reset codes are issued
        only by the reset endpoint, which is keyed on email and silent.
        """
        user_id, _ = await _registered_user(client, _stub_mailhog)

        response = await client.post(
            "/api/v1/otps",
            json={"user_id": str(user_id), "purpose": RESET_PURPOSE},
            headers={"Idempotency-Key": str(uuid.uuid4())},
        )

        assert response.status_code == 422, response.text

    async def test_reset_never_changes_account_status(
        self,
        client: AsyncClient,
        db_session: AsyncSession,
        _stub_mailhog: list[tuple[str, str, str]],
    ) -> None:
        """REVIEW-005's bug was a status write hidden in a password path.

        `check_status_writers.py` would fail CI on a new writer, but the
        allowlist already contains `password_service` — so the gate cannot
        see a status write added to this specific module. This test is the
        part the gate cannot cover.
        """
        user_id, email = await _registered_user(client, _stub_mailhog)
        await _request_reset(client, email)
        code = _stub_mailhog[-1][1]

        await client.post(
            "/api/v1/password-resets/confirm",
            json={"email": email, "code": code, "password": NEW_PASSWORD},
            headers={"Idempotency-Key": str(uuid.uuid4())},
        )

        db_session.expire_all()
        user = await db_session.get(User, user_id)
        assert user is not None
        assert user.status == "active"

    async def test_a_consumed_reset_code_cannot_be_replayed(
        self, client: AsyncClient, db_session: AsyncSession,
        _stub_mailhog: list[tuple[str, str, str]]
    ) -> None:
        user_id, email = await _registered_user(client, _stub_mailhog)
        await _request_reset(client, email)
        code = _stub_mailhog[-1][1]

        first = await client.post(
            "/api/v1/password-resets/confirm",
            json={"email": email, "code": code, "password": NEW_PASSWORD},
            headers={"Idempotency-Key": str(uuid.uuid4())},
        )
        assert first.status_code == 204

        second = await client.post(
            "/api/v1/password-resets/confirm",
            json={"email": email, "code": code, "password": "ThirdPassw0rd!"},
            headers={"Idempotency-Key": str(uuid.uuid4())},
        )
        assert second.status_code == 400
        assert await _login(client, email, NEW_PASSWORD) == 201

        consumed = (
            await db_session.execute(
                select(OTP).where(
                    OTP.user_id == user_id, OTP.purpose == RESET_PURPOSE
                )
            )
        ).scalars().all()
        assert len(consumed) == 1
        assert consumed[0].consumed_at is not None
