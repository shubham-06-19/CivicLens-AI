CREATE SCHEMA IF NOT EXISTS development;
CREATE TABLE development.project (
    id uuid PRIMARY KEY,
    area_id uuid NOT NULL REFERENCES core.area_of_interest(id),
    name varchar(160) NOT NULL,
    created_by varchar(200) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE development.site (
    id uuid PRIMARY KEY,
    project_id uuid NOT NULL REFERENCES development.project(id),
    name varchar(160) NOT NULL,
    location geometry(Point,4326) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX development_site_location_idx ON development.site USING gist(location);
CREATE TABLE development.milestone (
    id uuid PRIMARY KEY,
    project_id uuid NOT NULL REFERENCES development.project(id),
    name varchar(160) NOT NULL,
    version integer NOT NULL CHECK (version > 0),
    target_date date NOT NULL,
    notes varchar(1000) NOT NULL,
    created_by varchar(200) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(project_id,name,version)
);
CREATE TABLE development.analysis_request (
    job_id uuid PRIMARY KEY REFERENCES core.analysis_job(id) ON DELETE CASCADE,
    project_id uuid NOT NULL REFERENCES development.project(id),
    site_id uuid REFERENCES development.site(id),
    milestone_id uuid REFERENCES development.milestone(id),
    baseline_date date NOT NULL,
    event_date date NOT NULL CHECK (event_date > baseline_date),
    threshold double precision NOT NULL CHECK (threshold > 0 AND threshold <= 1),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE development.analysis_result (
    job_id uuid PRIMARY KEY REFERENCES development.analysis_request(job_id) ON DELETE CASCADE,
    finding_id uuid NOT NULL UNIQUE REFERENCES core.finding(id),
    summary jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE development.site_photo (
    artifact_id uuid PRIMARY KEY REFERENCES core.artifact(id),
    job_id uuid NOT NULL REFERENCES development.analysis_request(job_id),
    attribution varchar(300) NOT NULL,
    authorized_by varchar(200) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE development.review (
    job_id uuid PRIMARY KEY REFERENCES development.analysis_request(job_id) ON DELETE CASCADE,
    status varchar(24) NOT NULL CHECK (status IN ('CANDIDATE','NO_VISIBLE_CHANGE','UNCERTAIN')),
    notes varchar(1000) NOT NULL,
    photo_artifact_id uuid REFERENCES core.artifact(id),
    version integer NOT NULL CHECK (version > 0),
    reviewed_by varchar(200) NOT NULL,
    reviewed_at timestamptz NOT NULL DEFAULT now()
);
