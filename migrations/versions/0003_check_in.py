import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.add_column("bookings", sa.Column("checked_in_at", sa.DateTime(timezone=True)))
    op.create_index(
        "ix_no_show",
        "bookings",
        ["starts_at"],
        postgresql_where=sa.text("status = 'confirmed' AND checked_in_at IS NULL"),
    )


def downgrade():
    op.drop_index("ix_no_show", table_name="bookings")
    op.drop_column("bookings", "checked_in_at")
