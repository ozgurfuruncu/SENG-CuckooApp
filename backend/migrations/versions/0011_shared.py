"""Share identity fields and retain differing role identities until a private choice."""

import sqlalchemy as sa
from alembic import op


revision = "0011_shared"
down_revision = "0010_profiles"
branch_labels = None
depends_on = None

CITY_CHECK = "operating_city IN ('Ankara','İstanbul','İzmir','Bursa','Antalya')"


def upgrade():
    with op.batch_alter_table("accounts") as batch:
        batch.add_column(sa.Column("first_name", sa.String(80)))
        batch.add_column(sa.Column("last_name", sa.String(80)))
        batch.add_column(sa.Column("operating_city", sa.String(100)))
        batch.add_column(sa.Column("avatar", sa.LargeBinary()))
        batch.create_check_constraint("ck_accounts_city", CITY_CHECK)

    op.create_table(
        "identity_choices",
        sa.Column("account_id", sa.String(32), sa.ForeignKey("accounts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("role", sa.String(6), primary_key=True),
        sa.Column("first_name", sa.String(80)),
        sa.Column("last_name", sa.String(80)),
        sa.Column("operating_city", sa.String(100)),
        sa.Column("avatar", sa.LargeBinary()),
        sa.CheckConstraint("role IN ('CREATE','TAKE')", name="ck_choice_role"),
        sa.CheckConstraint(CITY_CHECK, name="ck_choice_city"),
    )
    # A missing photo on one role is significant. Do not expose the other role's
    # photo or details to a different audience without an explicit user choice.
    op.execute("""
        INSERT INTO identity_choices (account_id, role, first_name, last_name, operating_city, avatar)
        SELECT p.account_id, p.role, p.first_name, p.last_name, p.operating_city, p.avatar
        FROM role_profiles p
        JOIN role_profiles other ON p.account_id = other.account_id AND p.role <> other.role
        WHERE p.first_name IS DISTINCT FROM other.first_name
           OR p.last_name IS DISTINCT FROM other.last_name
           OR p.operating_city IS DISTINCT FROM other.operating_city
           OR p.avatar IS DISTINCT FROM other.avatar
    """)
    op.execute("""
        UPDATE accounts SET (first_name, last_name, operating_city, avatar) = (
            SELECT first_name, last_name, operating_city, avatar FROM role_profiles
            WHERE account_id = accounts.id ORDER BY role LIMIT 1
        ) WHERE NOT EXISTS (SELECT 1 FROM identity_choices WHERE account_id = accounts.id)
    """)
    with op.batch_alter_table("role_profiles") as batch:
        batch.drop_constraint("ck_profile_city", type_="check")
        for field in ("first_name", "last_name", "operating_city", "avatar"):
            batch.drop_column(field)
        batch.add_column(sa.Column("description", sa.String(1000), nullable=False, server_default=""))
        batch.add_column(sa.Column("preferred_task_types", sa.JSON(), nullable=False, server_default="[]"))


def downgrade():
    raise RuntimeError("Restore the pre-upgrade snapshot to recover separate role identities.")
