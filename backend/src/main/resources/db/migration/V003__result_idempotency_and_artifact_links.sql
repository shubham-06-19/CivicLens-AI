ALTER TABLE core.analysis_job ADD COLUMN lease_epoch bigint NOT NULL DEFAULT 0 CHECK (lease_epoch >= 0);

CREATE TABLE core.processor_result (
    execution_id uuid PRIMARY KEY REFERENCES core.analysis_execution(id),
    payload_sha256 char(64) NOT NULL,
    received_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE core.analysis_job_artifact (
    job_id uuid NOT NULL REFERENCES core.analysis_job(id),
    artifact_id uuid NOT NULL REFERENCES core.artifact(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (job_id, artifact_id)
);
CREATE INDEX evidence_finding_created_idx ON core.evidence_record(finding_id, created_at);
