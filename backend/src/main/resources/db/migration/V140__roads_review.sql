CREATE SCHEMA IF NOT EXISTS roads;

CREATE TABLE roads.analysis_result (
    job_id uuid PRIMARY KEY REFERENCES core.analysis_job(id) ON DELETE CASCADE,
    summary jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE roads.observation_review (
    finding_id uuid PRIMARY KEY REFERENCES core.finding(id) ON DELETE CASCADE,
    status varchar(24) NOT NULL CHECK (status IN ('CANDIDATE', 'NO_VISIBLE_DEFECT', 'UNCERTAIN', 'NOT_ROAD_SCENE')),
    candidates jsonb NOT NULL CHECK (jsonb_typeof(candidates) = 'array'),
    version integer NOT NULL CHECK (version > 0),
    reviewed_by varchar(255) NOT NULL,
    reviewed_at timestamptz NOT NULL DEFAULT now()
);
