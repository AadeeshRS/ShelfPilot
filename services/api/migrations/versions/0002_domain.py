from alembic import op

revision = "0002_domain"
down_revision = "0001_identity"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE products (
            id uuid PRIMARY KEY, tenant_id uuid NOT NULL REFERENCES tenants,
            sku_code text NOT NULL, name text NOT NULL, barcode text, active boolean DEFAULT true
                NOT NULL, UNIQUE (tenant_id, sku_code)
        );
        CREATE TABLE shelves (
            id uuid PRIMARY KEY, store_id uuid NOT NULL REFERENCES stores, code text NOT NULL,
            zone text NOT NULL, active boolean DEFAULT true NOT NULL,
            current_planogram_version_id uuid,
            UNIQUE (store_id, code), UNIQUE (store_id, id)
        );
        CREATE TABLE planogram_versions (
            id uuid PRIMARY KEY, shelf_id uuid NOT NULL REFERENCES shelves,
            version_number integer NOT NULL CHECK (version_number > 0),
            effective_at timestamptz NOT NULL, UNIQUE (shelf_id,version_number),
            UNIQUE (shelf_id,id)
        );
        ALTER TABLE shelves ADD FOREIGN KEY (id,current_planogram_version_id)
            REFERENCES planogram_versions(shelf_id,id);
        CREATE TABLE planogram_slots (
            id uuid PRIMARY KEY, planogram_version_id uuid NOT NULL REFERENCES planogram_versions,
            row_no integer NOT NULL CHECK (row_no >= 0),
            col_no integer NOT NULL CHECK (col_no >= 0),
            product_id uuid NOT NULL REFERENCES products,
            expected_facings integer NOT NULL CHECK (expected_facings >= 0),
            zone_polygon jsonb NOT NULL,
            UNIQUE (planogram_version_id,row_no,col_no)
        );
        CREATE TABLE inventory_snapshots (
            id uuid PRIMARY KEY, store_id uuid NOT NULL REFERENCES stores,
            product_id uuid NOT NULL REFERENCES products,
            on_hand integer NOT NULL CHECK (on_hand >= 0),
            reserved integer NOT NULL CHECK (reserved BETWEEN 0 AND on_hand),
            observed_at timestamptz NOT NULL, source text NOT NULL CHECK (source = 'synthetic'),
            recorded_by uuid NOT NULL REFERENCES users
        );
        CREATE TABLE tasks (
            id uuid PRIMARY KEY, store_id uuid NOT NULL, shelf_id uuid NOT NULL,
            proposal_id uuid CHECK (proposal_id IS NULL),
            product_id uuid NOT NULL REFERENCES products,
            quantity integer NOT NULL CHECK (quantity > 0),
            status text NOT NULL DEFAULT 'OPEN'
                CHECK (status IN ('OPEN','IN_PROGRESS','DONE','CANCELLED')),
            assignee_user_id uuid, version bigint NOT NULL DEFAULT 1 CHECK (version > 0),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            completed_at timestamptz,
            FOREIGN KEY (store_id, shelf_id) REFERENCES shelves (store_id,id),
            FOREIGN KEY (store_id, assignee_user_id) REFERENCES store_memberships (store_id,user_id)
        );
        CREATE INDEX task_history_idx ON tasks (store_id,created_at DESC,id DESC);
        CREATE TABLE audit_events (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            store_id uuid NOT NULL REFERENCES stores, actor_user_id uuid NOT NULL REFERENCES users,
            entity_type text NOT NULL, entity_id uuid NOT NULL, action text NOT NULL,
            before_json jsonb NOT NULL, after_json jsonb NOT NULL, request_id text NOT NULL,
            occurred_at timestamptz NOT NULL DEFAULT now()
        );
        GRANT SELECT ON products, shelves, planogram_versions, planogram_slots, tasks
            TO shelfpilot_app;
        GRANT UPDATE (status,assignee_user_id,version,updated_at,completed_at) ON tasks
            TO shelfpilot_app;
        GRANT INSERT (store_id, actor_user_id, entity_type, entity_id, action, before_json,
            after_json, request_id) ON audit_events TO shelfpilot_app;
    """)


def downgrade() -> None:
    op.execute("""
        DROP TABLE audit_events, tasks, inventory_snapshots, planogram_slots;
        ALTER TABLE shelves DROP CONSTRAINT shelves_id_current_planogram_version_id_fkey;
        DROP TABLE planogram_versions, shelves, products;
    """)
