from alembic import op

revision = "0004_evidence"
down_revision = "0003_scans"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE detections (
            id uuid PRIMARY KEY, scan_id uuid NOT NULL REFERENCES scans,
            detection_index integer NOT NULL CHECK (detection_index >= 0),
            evidence jsonb NOT NULL, UNIQUE (scan_id,detection_index)
        );
        CREATE TABLE anomalies (
            id uuid PRIMARY KEY, scan_id uuid NOT NULL REFERENCES scans,
            type text NOT NULL, status text NOT NULL CHECK (status = 'OPEN'),
            planogram_slot_id uuid REFERENCES planogram_slots, evidence jsonb NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (scan_id,type,planogram_slot_id)
        );
        CREATE INDEX anomaly_history_idx ON anomalies (scan_id,created_at DESC,id DESC);
        GRANT SELECT ON detections, anomalies TO shelfpilot_app;
        GRANT INSERT ON detections, anomalies TO shelfpilot_worker;
    """)


def downgrade() -> None:
    op.execute("DROP TABLE anomalies, detections")
