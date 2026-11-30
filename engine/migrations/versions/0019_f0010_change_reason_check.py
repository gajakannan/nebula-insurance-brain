"""F0010 change reasons: a CHECK guards the stored vocabulary (Proposed ADR-0083 D6).

`canonical_fact_change.reason` has held seven values since F0001; nothing in the database
enforced them. This revision adds the CHECK after a preflight that refuses the upgrade,
without repairing anything, when an existing row holds another value (count plus a
limited id list, the 0013 pattern). No table or column is added, no row is touched, and
the table stays append-only. The downgrade only drops the CHECK; it never alters rows.

Revision ID: 0019
Revises: 0018
"""

import logging
from collections.abc import Sequence

from alembic import op
from sqlalchemy import text

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

log = logging.getLogger("alembic.runtime.migration")

# WHY: migration history is immutable; the seven values are frozen here (ADR-0083 D1).
REASONS = ("superseded", "corrected", "retracted", "split", "expired", "invalidated", "merged")
LITERALS = ", ".join(f"'{reason}'" for reason in REASONS)
CONSTRAINT = "ck_canonical_fact_change_reason"


def upgrade() -> None:
    bind = op.get_bind()
    # WHY: hold the lock through the scan and the constraint so no writer can insert an
    # unlisted reason between them.
    bind.execute(text("LOCK TABLE canonical_fact_change IN ACCESS EXCLUSIVE MODE"))
    invalid = f"(reason IN ({LITERALS})) IS NOT TRUE"
    count = bind.execute(text(f"SELECT count(*) FROM canonical_fact_change WHERE {invalid}")).scalar_one()
    if count:
        ids = bind.execute(
            text(f"SELECT id FROM canonical_fact_change WHERE {invalid} ORDER BY id LIMIT 10")
        ).scalars()
        samples = ", ".join(str(change_id) for change_id in ids)
        raise RuntimeError(
            f"0019 upgrade refused: {count} canonical_fact_change rows hold a reason outside "
            f"the seven ADR-0083 values; sample change IDs: {samples}. No rows modified; "
            "explicit governed repair required."
        )
    op.execute(
        f"ALTER TABLE canonical_fact_change ADD CONSTRAINT {CONSTRAINT} CHECK (reason IN ({LITERALS}))"
    )
    log.info("0019 change-reason CHECK installed; existing rows preserved")


def downgrade() -> None:
    op.execute(f"ALTER TABLE canonical_fact_change DROP CONSTRAINT IF EXISTS {CONSTRAINT}")
    log.info("0019 change-reason CHECK dropped; rows untouched")
