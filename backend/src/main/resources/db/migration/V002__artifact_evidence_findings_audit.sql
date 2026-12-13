CREATE TABLE core.artifact (
 id uuid PRIMARY KEY, storage_key varchar(700) NOT NULL UNIQUE, sha256 char(64) NOT NULL,
 byte_size bigint NOT NULL CHECK(byte_size>=0), media_type varchar(160) NOT NULL, domain varchar(32) NOT NULL,
 retention_until timestamptz, created_at timestamptz NOT NULL DEFAULT now(), created_by varchar(200) NOT NULL
);
CREATE INDEX artifact_sha_idx ON core.artifact(sha256);
CREATE TABLE core.source_observation (
 id uuid PRIMARY KEY, provider varchar(100) NOT NULL, source_id varchar(300) NOT NULL,
 observed_at timestamptz NOT NULL, license_id varchar(200) NOT NULL, attribution text NOT NULL,
 metadata jsonb NOT NULL DEFAULT '{}'::jsonb, created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(provider,source_id)
);
CREATE TABLE core.analysis_execution (
 id uuid PRIMARY KEY, job_id uuid NOT NULL REFERENCES core.analysis_job(id), attempt integer NOT NULL,
 worker_id varchar(160) NOT NULL, status varchar(24) NOT NULL, started_at timestamptz NOT NULL DEFAULT now(),
 finished_at timestamptz, runtime_metadata jsonb NOT NULL DEFAULT '{}'::jsonb, error_code varchar(80), UNIQUE(job_id,attempt)
);
CREATE TABLE core.finding (
 id uuid PRIMARY KEY, job_id uuid NOT NULL REFERENCES core.analysis_job(id), domain varchar(32) NOT NULL,
 finding_type varchar(100) NOT NULL, status varchar(24) NOT NULL,
 geometry geometry(Geometry,4326), properties jsonb NOT NULL, valid_coverage double precision NOT NULL CHECK(valid_coverage BETWEEN 0 AND 1),
 uncertainty jsonb NOT NULL DEFAULT '{}'::jsonb, algorithm_id varchar(160) NOT NULL, algorithm_version varchar(100) NOT NULL,
 supersedes_id uuid REFERENCES core.finding(id), created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX finding_geom_gix ON core.finding USING gist(geometry);
CREATE INDEX finding_job_domain_idx ON core.finding(job_id,domain,finding_type);
CREATE TABLE core.evidence_record (
 id uuid PRIMARY KEY, finding_id uuid NOT NULL REFERENCES core.finding(id), artifact_id uuid REFERENCES core.artifact(id),
 source_observation_id uuid REFERENCES core.source_observation(id), kind varchar(100) NOT NULL,
 sha256 char(64), details jsonb NOT NULL DEFAULT '{}'::jsonb, created_at timestamptz NOT NULL DEFAULT now(),
 CHECK(artifact_id IS NOT NULL OR source_observation_id IS NOT NULL)
);
CREATE TABLE core.audit_event (
 id uuid PRIMARY KEY, actor_id varchar(200) NOT NULL, action varchar(120) NOT NULL,
 resource_type varchar(100) NOT NULL, resource_id varchar(200) NOT NULL, correlation_id varchar(128) NOT NULL,
 occurred_at timestamptz NOT NULL DEFAULT now(), safe_metadata jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX audit_resource_time_idx ON core.audit_event(resource_type,resource_id,occurred_at);
