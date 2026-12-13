CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS core;
CREATE TABLE core.area_of_interest (
 id uuid PRIMARY KEY, name varchar(160) NOT NULL, boundary geometry(MultiPolygon,4326) NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(), created_by varchar(200) NOT NULL,
 CONSTRAINT area_boundary_valid CHECK (ST_IsValid(boundary) AND NOT ST_IsEmpty(boundary))
);
CREATE INDEX area_boundary_gix ON core.area_of_interest USING gist(boundary);
CREATE TABLE core.analysis_job (
 id uuid PRIMARY KEY, domain varchar(32) NOT NULL, operation varchar(64) NOT NULL,
 area_id uuid NOT NULL REFERENCES core.area_of_interest(id), state varchar(24) NOT NULL,
 idempotency_key varchar(128) NOT NULL, request_hash char(64) NOT NULL,
 attempt integer NOT NULL DEFAULT 0 CHECK(attempt >= 0), max_attempts integer NOT NULL DEFAULT 3 CHECK(max_attempts > 0),
 priority integer NOT NULL DEFAULT 0, available_at timestamptz NOT NULL DEFAULT now(), lease_owner varchar(160), lease_until timestamptz,
 heartbeat_at timestamptz, cancel_requested_at timestamptz, deadline_at timestamptz NOT NULL,
 progress smallint NOT NULL DEFAULT 0 CHECK(progress BETWEEN 0 AND 100), input jsonb NOT NULL,
 error_code varchar(80), correlation_id varchar(128) NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(domain,idempotency_key), CHECK(state IN ('QUEUED','RUNNING','RETRY_WAIT','SUCCEEDED','FAILED','CANCEL_REQUESTED','CANCELLED'))
);
CREATE INDEX job_claim_idx ON core.analysis_job(priority DESC,available_at,created_at) WHERE state IN ('QUEUED','RETRY_WAIT');
