CREATE SCHEMA IF NOT EXISTS heat;

CREATE TABLE heat.analysis_record (
    job_id uuid PRIMARY KEY REFERENCES core.analysis_job(id),
    landsat_scene_id varchar(160) NOT NULL,
    landsat_observed_at timestamptz NOT NULL,
    sentinel_scene_id varchar(160) NOT NULL,
    sentinel_observed_at timestamptz NOT NULL,
    algorithm_id varchar(160) NOT NULL,
    algorithm_version varchar(64) NOT NULL,
    analysis_status varchar(32) NOT NULL DEFAULT 'EXPLORATORY_ONLY'
        CHECK (analysis_status = 'EXPLORATORY_ONLY'),
    valid_coverage double precision NOT NULL CHECK (valid_coverage BETWEEN 0 AND 1),
    summary jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX heat_analysis_landsat_date_idx ON heat.analysis_record(landsat_observed_at);
CREATE INDEX heat_analysis_sentinel_date_idx ON heat.analysis_record(sentinel_observed_at);
