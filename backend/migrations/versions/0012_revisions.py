"""Group evidence into numbered versions. Each photo's bytes stay with its original upload."""

import sqlalchemy as sa
from alembic import op

revision = "0012_revisions"
down_revision = "0011_shared"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("evidence_submissions", sa.Column(
        "version", sa.Integer(), sa.CheckConstraint("version >= 1"), nullable=False, server_default="1",
    ))
    # One chain per assignment. The original evidence ID is the stable public submission ID.
    # Only a revision request can have a successor. A pending or approved version
    # is last even if timestamps collide or a server clock moved backwards.
    op.execute("""
        WITH ranked AS (
            SELECT id, ROW_NUMBER() OVER (
                PARTITION BY task_id, worker_id
                ORDER BY CASE WHEN review_decision = 'REQUEST_REVISION' THEN 0 ELSE 1 END,
                         submitted_at, id
            ) AS sequence_number
            FROM evidence_submissions
        )
        UPDATE evidence_submissions
        SET version = (SELECT sequence_number FROM ranked WHERE ranked.id = evidence_submissions.id)
    """)
    op.create_index("uq_evidence_version", "evidence_submissions", ["task_id", "worker_id", "version"], unique=True)
    op.create_table(
        "evidence_version_photos",
        sa.Column("evidence_id", sa.String(32),
                  sa.ForeignKey("evidence_submissions.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("photo_id", sa.String(32),
                  sa.ForeignKey("evidence_photos.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.UniqueConstraint("evidence_id", "position", name="uq_version_photo_order"),
        sa.CheckConstraint("position BETWEEN 1 AND 5", name="ck_version_photo_limit"),
    )
    op.create_index("ix_version_photo", "evidence_version_photos", ["photo_id"])
    op.execute("""
        INSERT INTO evidence_version_photos (evidence_id, photo_id, position)
        SELECT evidence_id, id, position FROM evidence_photos
    """)


def downgrade():
    raise RuntimeError("Restore the pre-upgrade snapshot to avoid losing photos retained across revisions.")
