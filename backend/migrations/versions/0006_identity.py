"""Replace role authorization with a preference. Preserve unmapped legacy cities."""

import sqlalchemy as sa
from alembic import op

revision = "0006_identity"
down_revision = "0005_payment_milestones"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("accounts", sa.Column("first_name", sa.String(80)))
    op.add_column("accounts", sa.Column("last_name", sa.String(80)))
    op.add_column("accounts", sa.Column("avatar", sa.LargeBinary()))
    op.add_column("accounts", sa.Column("legacy_city", sa.String(100)))
    op.add_column("accounts", sa.Column("preference", sa.String(6), nullable=False, server_default="BOTH"))
    op.execute("UPDATE accounts SET preference = CASE role WHEN 'EMPLOYER' THEN 'CREATE' ELSE 'TAKE' END")

    connection = op.get_bind()
    city_map = {name.replace("İ", "I").lower(): name for name in ("Ankara", "İstanbul", "İzmir", "Bursa", "Antalya")}
    for city in connection.scalars(sa.text("SELECT DISTINCT operating_city FROM accounts WHERE operating_city IS NOT NULL")).all():
        canonical = city_map.get(city.strip().replace("İ", "I").lower())
        if canonical != city:
            connection.execute(sa.text(
                "UPDATE accounts SET operating_city = :canonical, legacy_city = :original WHERE operating_city = :original"
            ), {"canonical": canonical, "original": city})

    with op.batch_alter_table("accounts") as batch:
        batch.drop_constraint("ck_accounts_role", type_="check")
        batch.drop_column("role")
        batch.create_check_constraint("ck_accounts_preference", "preference IN ('CREATE','TAKE','BOTH')")
        batch.create_check_constraint(
            "ck_accounts_city", "operating_city IN ('Ankara','İstanbul','İzmir','Bursa','Antalya')"
        )

    op.create_table(
        "auth_sessions",
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column("account_id", sa.String(32), sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("idle_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_sessions_account", "auth_sessions", ["account_id"])
    op.create_index("ix_sessions_idle", "auth_sessions", ["idle_until"])
    op.create_table(
        "auth_tokens",
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("kind", sa.String(7), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("kind IN ('invite','recover')", name="ck_auth_tokens_kind"),
        sa.UniqueConstraint("email", "kind", name="uq_auth_tokens_email_kind"),
    )


def downgrade():
    op.drop_table("auth_tokens")
    op.drop_table("auth_sessions")
    op.add_column("accounts", sa.Column("role", sa.String(10), nullable=False, server_default="TASK_TAKER"))
    op.execute("UPDATE accounts SET role = 'EMPLOYER' WHERE preference = 'CREATE'")
    with op.batch_alter_table("accounts") as batch:
        batch.drop_constraint("ck_accounts_city", type_="check")
        batch.drop_constraint("ck_accounts_preference", type_="check")
        batch.create_check_constraint("ck_accounts_role", "role IN ('EMPLOYER','TASK_TAKER')")
        for name in ("first_name", "last_name", "avatar", "preference"):
            batch.drop_column(name)
    op.execute("UPDATE accounts SET operating_city = legacy_city WHERE legacy_city IS NOT NULL")
    op.drop_column("accounts", "legacy_city")
