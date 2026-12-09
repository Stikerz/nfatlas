"""Allow 'password_reset' as an OTP purpose.

Password reset (FINDING-001 §5.2) issues a one-time code like registration
and login MFA do, but `ck_otps_purpose_enum` has listed exactly two
purposes since migration 0002, so the insert failed at the database.

Worth noting that it failed *there* rather than silently succeeding. The
check constraint caught a new purpose arriving before anyone had decided
it was allowed — which is the behaviour you want from a column whose
values gate what an unauthenticated endpoint may mint.

`password_reset` is deliberately absent from `schemas.OTPPurpose`, so the
public `POST /otps` endpoint still cannot issue one: `POST /otps` is
unauthenticated and takes a user_id, so anything that enum accepts, anyone
holding a user_id can mint. Reset codes come only from
`password_service.request_reset`, which is keyed on email and silent about
whether the address exists.

Revision ID: 0015_otp_purpose_password_reset
Revises: 0014_drop_prize_image
Create Date: 2026-12-08 09:00:00
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0015_otp_purpose_password_reset"
down_revision: Union[str, None] = "0014_drop_prize_image"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_OLD = "purpose IN ('registration', 'login_mfa')"
_NEW = "purpose IN ('registration', 'login_mfa', 'password_reset')"


def upgrade() -> None:
    op.execute("ALTER TABLE otps DROP CONSTRAINT ck_otps_purpose_enum")
    op.execute(f"ALTER TABLE otps ADD CONSTRAINT ck_otps_purpose_enum CHECK ({_NEW})")


def downgrade() -> None:
    # Rows written while the new purpose was allowed would violate the old
    # constraint. Delete them rather than let the ALTER fail half way: a
    # consumed or expired reset code has no value, and an unspent one is
    # not something to preserve across a schema rollback.
    op.execute("DELETE FROM otps WHERE purpose = 'password_reset'")
    op.execute("ALTER TABLE otps DROP CONSTRAINT ck_otps_purpose_enum")
    op.execute(f"ALTER TABLE otps ADD CONSTRAINT ck_otps_purpose_enum CHECK ({_OLD})")
