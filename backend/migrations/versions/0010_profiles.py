"""Separate marketplace profiles without changing account IDs or participant history."""

import sqlalchemy as sa
from alembic import op

revision = "0010_profiles"
down_revision = "0009_roles"
branch_labels = depends_on = None


def upgrade():
    op.create_table(
        "role_profiles",
        sa.Column("account_id", sa.String(32), sa.ForeignKey("accounts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("role", sa.String(6), primary_key=True),
        sa.Column("first_name", sa.String(80)),
        sa.Column("last_name", sa.String(80)),
        sa.Column("operating_city", sa.String(100)),
        sa.Column("occupation", sa.String(100)),
        sa.Column("skills", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("avatar", sa.LargeBinary()),
        sa.CheckConstraint("role IN ('CREATE','TAKE')", name="ck_profile_role"),
        sa.CheckConstraint(
            "operating_city IN ('Ankara','İstanbul','İzmir','Bursa','Antalya')", name="ck_profile_city",
        ),
    )
    # A legacy account needs every role in which it participated, including pending or withdrawn applicants.
    # A preference alone must never create two profiles.
    op.execute("""
        WITH history AS (
            SELECT employer_id AS account_id, 'CREATE' AS role FROM tasks
            UNION SELECT assigned_worker_id, 'TAKE' FROM tasks WHERE assigned_worker_id IS NOT NULL
            UNION SELECT worker_id, 'TAKE' FROM task_applications
        )
        INSERT INTO role_profiles (account_id, role, first_name, last_name, operating_city, occupation, skills, avatar)
        SELECT a.id, COALESCE(h.role, CASE WHEN a.preference = 'CREATE' THEN 'CREATE' ELSE 'TAKE' END),
               a.first_name, a.last_name, a.operating_city, a.occupation, a.skills, a.avatar
        FROM accounts a LEFT JOIN history h ON h.account_id = a.id
    """)
    # Preserve credentials, idle windows and hard expiry. Only realign sessions whose role is unavailable.
    op.execute("""
        UPDATE auth_sessions SET active_role = (
            SELECT role FROM role_profiles WHERE account_id = auth_sessions.account_id
        ) WHERE NOT EXISTS (
            SELECT 1 FROM role_profiles
            WHERE account_id = auth_sessions.account_id AND role = auth_sessions.active_role
        )
    """)
    with op.batch_alter_table("auth_sessions") as batch:
        batch.create_foreign_key("fk_session_profile", "role_profiles", ["account_id", "active_role"],
                                 ["account_id", "role"], ondelete="CASCADE")
    with op.batch_alter_table("accounts") as batch:
        batch.drop_constraint("ck_accounts_city", type_="check")
        for column in ("first_name", "last_name", "operating_city", "occupation", "skills", "avatar"):
            batch.drop_column(column)


def downgrade():
    raise RuntimeError("Restore the pre-profile snapshot to avoid combining distinct role profiles.")
