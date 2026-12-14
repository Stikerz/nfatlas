"""Identity module ORM models.

Ownership: this module — and only this module — reads/writes rows in these
tables. Cross-module access goes through `atlas.identity.service`. CI grep
in `.github/workflows/ci.yaml` enforces the boundary.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Integer, String, text
from sqlalchemy.dialects.postgresql import CITEXT, INET, UUID
from sqlalchemy.orm import Mapped, mapped_column

from atlas.db import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "date_of_birth <= (CURRENT_DATE - INTERVAL '18 years')",
            name="date_of_birth_18_or_over",
        ),
        CheckConstraint(
            "phone_e164 ~ '^\\+234[789]\\d{9}$'",
            name="phone_e164_nigerian_msisdn",
        ),
        CheckConstraint(
            "status IN ('pending_verification', 'active', 'closed')",
            name="status_enum",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    email: Mapped[str] = mapped_column(CITEXT, unique=True, nullable=False)
    phone_e164: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )


class OTP(Base):
    __tablename__ = "otps"
    __table_args__ = (
        CheckConstraint(
            "channel IN ('mailhog', 'sms')",
            name="channel_enum",
        ),
        CheckConstraint(
            # 'password_reset' is a purpose the DATABASE allows and the
            # public API does not. `schemas.OTPPurpose` deliberately omits
            # it, so `POST /otps` — unauthenticated, takes a user_id —
            # cannot mint one. Reset codes come only from
            # `password_service.request_reset`. Migration 0015.
            "purpose IN ('registration', 'login_mfa', 'password_reset')",
            name="purpose_enum",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
    )
    code_hash: Mapped[str] = mapped_column(String, nullable=False)
    channel: Mapped[str] = mapped_column(String, nullable=False)
    purpose: Mapped[str] = mapped_column(String, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resend_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
    )
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ip_addr: Mapped[str | None] = mapped_column(INET, nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String, nullable=True)


class SelfExclusion(Base):
    """ADR-010 registry. Sole writer: `atlas.identity.self_exclusion`.

    Keyed on `user_id`, not `bvn_hash` as the base ADR specified — see the
    ADR-010 amendment of 2026-11-24. `bvn_hash` is nullable until ADR-007
    (KYC) lands and Phase B can backfill it.

    There is deliberately no `revoked_at`: V1 exclusion is permanent, and
    the absence of a reversal column is the enforcement.
    """

    __tablename__ = "self_exclusions"
    __table_args__ = (
        CheckConstraint(
            "excluded_by IN ('user_self', 'operator', 'regulator')",
            name="ck_self_exclusions_excluded_by_enum",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True
    )
    bvn_hash: Mapped[str | None] = mapped_column(String, nullable=True, unique=True)
    excluded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    excluded_by: Mapped[str] = mapped_column(String, nullable=False)
    excluded_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    reason: Mapped[str | None] = mapped_column(String, nullable=True)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
