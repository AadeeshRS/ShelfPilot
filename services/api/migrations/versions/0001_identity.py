from alembic import op

revision = "0001_identity"
down_revision = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE tenants (
            id uuid PRIMARY KEY,
            name text NOT NULL,
            status text NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','INACTIVE')),
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE TABLE stores (
            id uuid PRIMARY KEY,
            tenant_id uuid NOT NULL REFERENCES tenants,
            name text NOT NULL,
            code text NOT NULL,
            timezone text NOT NULL,
            status text NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','INACTIVE')),
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (tenant_id, code)
        );
        CREATE TABLE users (
            id uuid PRIMARY KEY,
            auth_subject uuid NOT NULL UNIQUE,
            display_name text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE TABLE store_memberships (
            store_id uuid NOT NULL REFERENCES stores,
            user_id uuid NOT NULL REFERENCES users,
            role text NOT NULL CHECK (role IN ('ASSOCIATE','MANAGER','ADMIN')),
            active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (store_id, user_id)
        );
        CREATE INDEX membership_user_idx ON store_memberships (user_id, store_id);
        GRANT SELECT ON tenants, stores, users, store_memberships TO shelfpilot_app;
    """)


def downgrade() -> None:
    op.execute("DROP TABLE store_memberships, users, stores, tenants")
