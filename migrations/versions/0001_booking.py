from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute("""
        CREATE TABLE users (
            id bigserial PRIMARY KEY,
            username varchar(64) NOT NULL UNIQUE,
            password_hash varchar NOT NULL,
            is_admin boolean NOT NULL DEFAULT false
        )
    """)
    op.execute("""
        CREATE TABLE resources (
            id bigserial PRIMARY KEY,
            name varchar(120) NOT NULL,
            capacity integer NOT NULL CONSTRAINT valid_capacity CHECK (capacity BETWEEN 1 AND 500),
            is_active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE bookings (
            id bigserial PRIMARY KEY,
            resource_id bigint NOT NULL REFERENCES resources(id),
            user_id bigint NOT NULL REFERENCES users(id),
            starts_at timestamptz NOT NULL,
            ends_at timestamptz NOT NULL,
            status varchar NOT NULL DEFAULT 'pending',
            comment varchar(500),
            created_at timestamptz NOT NULL DEFAULT now(),
            calendar_data_stale boolean NOT NULL DEFAULT false,
            CONSTRAINT valid_interval CHECK (ends_at > starts_at),
            CONSTRAINT valid_status CHECK (status IN ('pending', 'confirmed', 'cancelled')),
            CONSTRAINT no_overlap EXCLUDE USING gist (
                resource_id WITH =,
                tstzrange(starts_at, ends_at, '[)') WITH &&
            ) WHERE (status <> 'cancelled')
        )
    """)
    op.create_index("ix_user_start", "bookings", ["user_id", "starts_at"])
    op.create_index("ix_resource_start", "bookings", ["resource_id", "starts_at"])
    op.execute(
        "CREATE INDEX ix_pending_created ON bookings (created_at) WHERE status = 'pending'"
    )


def downgrade():
    op.drop_table("bookings")
    op.drop_table("resources")
    op.drop_table("users")
