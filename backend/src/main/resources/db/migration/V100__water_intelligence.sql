CREATE SCHEMA IF NOT EXISTS water;

CREATE TABLE water.analysis_request (
    job_id uuid PRIMARY KEY REFERENCES core.analysis_job(id) ON DELETE CASCADE,
    area_id uuid NOT NULL REFERENCES core.area_of_interest(id),
    start_date date NOT NULL,
    end_date date NOT NULL,
    threshold double precision NOT NULL DEFAULT 0.0 CHECK (threshold BETWEEN -1.0 AND 1.0),
    max_cloud_cover double precision NOT NULL DEFAULT 20.0 CHECK (max_cloud_cover BETWEEN 0.0 AND 100.0),
    created_by varchar(200) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (end_date >= start_date),
    CHECK (end_date - start_date <= 730)
);
CREATE INDEX water_analysis_request_area_dates_idx ON water.analysis_request(area_id, start_date, end_date);

CREATE TABLE water.analysis_result (
    job_id uuid PRIMARY KEY REFERENCES water.analysis_request(job_id) ON DELETE CASCADE,
    finding_id uuid NOT NULL UNIQUE REFERENCES core.finding(id),
    observations jsonb NOT NULL,
    summary jsonb NOT NULL,
    comparison jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);
