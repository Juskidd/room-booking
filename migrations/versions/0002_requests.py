from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.execute("""
        CREATE TABLE booking_requests (
            user_id bigint REFERENCES users(id),
            key uuid,
            payload jsonb NOT NULL,
            result jsonb NOT NULL,
            PRIMARY KEY (user_id, key)
        )
    """)


def downgrade():
    op.drop_table("booking_requests")
