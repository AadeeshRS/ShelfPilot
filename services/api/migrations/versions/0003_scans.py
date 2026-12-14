from alembic import op

revision = "0003_scans"
down_revision = "0002_domain"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE scans (
            id uuid PRIMARY KEY, store_id uuid NOT NULL, shelf_id uuid NOT NULL,
            actor_user_id uuid NOT NULL REFERENCES users, planogram_version_id uuid NOT NULL,
            planogram_snapshot jsonb NOT NULL,
            status text NOT NULL DEFAULT 'CREATED'
                CHECK (status IN ('CREATED','UPLOADED','QUEUED','PROCESSING','ANALYZED','FAILED')),
            sha256 text NOT NULL CHECK (sha256 ~ '^[a-f0-9]{64}$'),
            size_bytes integer NOT NULL CHECK (size_bytes BETWEEN 1 AND 8388608),
            quality_status text, inference_source text, model_version text,
            evidence_metadata jsonb, error_code text,
            anomaly_count integer NOT NULL DEFAULT 0 CHECK (anomaly_count >= 0),
            attempt_count integer NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
            lease_until timestamptz,
            version bigint NOT NULL DEFAULT 1 CHECK (version > 0),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY (store_id,shelf_id) REFERENCES shelves (store_id,id),
            FOREIGN KEY (shelf_id,planogram_version_id) REFERENCES planogram_versions (shelf_id,id),
            CHECK ((status = 'PROCESSING') = (lease_until IS NOT NULL)),
            CHECK ((status = 'FAILED') = (error_code IS NOT NULL)),
            CHECK ((status = 'ANALYZED') = (quality_status IS NOT NULL)),
            CHECK ((status = 'ANALYZED') = (inference_source IS NOT NULL)),
            CHECK ((status = 'ANALYZED') = (model_version IS NOT NULL)),
            CHECK ((status = 'ANALYZED') = (evidence_metadata IS NOT NULL))
        );
        CREATE INDEX scan_history_idx ON scans (store_id,created_at DESC,id DESC);
        CREATE INDEX scan_recovery_idx ON scans (status,lease_until);
        CREATE TABLE idempotency_records (
            store_id uuid NOT NULL REFERENCES stores, actor_user_id uuid NOT NULL REFERENCES users,
            method text NOT NULL, route_key text NOT NULL, idempotency_key text NOT NULL,
            request_hash text NOT NULL, response_status integer NOT NULL,
            response_json jsonb NOT NULL,
            expires_at timestamptz NOT NULL DEFAULT now() + interval '24 hours',
            PRIMARY KEY (store_id,actor_user_id,method,route_key,idempotency_key)
        );
        CREATE INDEX idempotency_expiry_idx ON idempotency_records (expires_at);
        CREATE TABLE outbox_events (
            scan_id uuid PRIMARY KEY REFERENCES scans,
            created_at timestamptz NOT NULL DEFAULT now(),
            published_at timestamptz, attempts integer NOT NULL DEFAULT 0
        );
        GRANT SELECT, INSERT ON scans TO shelfpilot_app;
        GRANT UPDATE (status,version,updated_at) ON scans TO shelfpilot_app;
        GRANT SELECT, INSERT, DELETE ON idempotency_records TO shelfpilot_app;
        GRANT INSERT ON outbox_events TO shelfpilot_app;
        GRANT SELECT ON scans, stores, outbox_events TO shelfpilot_worker;
        GRANT UPDATE (status,quality_status,inference_source,model_version,evidence_metadata,
            error_code,anomaly_count,attempt_count,lease_until,version,updated_at)
            ON scans TO shelfpilot_worker;
        GRANT UPDATE (published_at,attempts) ON outbox_events TO shelfpilot_worker;
    """)


def downgrade() -> None:
    op.execute("DROP TABLE outbox_events, idempotency_records, scans")
