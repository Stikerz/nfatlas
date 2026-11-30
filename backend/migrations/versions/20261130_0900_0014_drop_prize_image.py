"""drop draws.prize_image_url — reverting the photography spike

Revision ID: 0014_drop_prize_image
Revises: 0013_prize_image
Create Date: 2026-11-30 09:00

0013 added this column as part of `spike/prize-photography`, which was
evaluated and deliberately NOT proposed for merge: `prize-photography-scope.md`
§1.2 records that a bare URL column trusts whatever an operator pastes,
makes availability a third party's problem, and validates neither content
type nor size. It reached `main` by accident — the spike branch was merged
into `docs/walkthrough-refresh` to produce the walkthrough captures, and
PR #23 carried it in.

Dropped rather than deleting 0013, so that databases which already applied
it converge with those that never did. The chain stays linear and valid in
both cases.

The work is not lost: `spike/prize-photography` keeps the full
implementation, wireframe 16 §4.1 keeps the evaluation, and AMEND-004
keeps the integrity design (hash the image on upload, commit it with the
prize copy). Photography returns when the upload-and-hosting design in
`prize-photography-scope.md` §4 lands — with a column that means something
Atlas controls.

No data loss concern: no environment outside a developer laptop has ever
held a row with this column set.
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0014_drop_prize_image"
down_revision: Union[str, None] = "0013_prize_image"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE draws DROP COLUMN IF EXISTS prize_image_url;")


def downgrade() -> None:
    op.execute("ALTER TABLE draws ADD COLUMN IF NOT EXISTS prize_image_url TEXT;")
