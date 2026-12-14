CREATE SCHEMA IF NOT EXISTS flood;

CREATE TABLE flood.analysis_selection (
    job_id uuid PRIMARY KEY REFERENCES core.analysis_job(id) ON DELETE CASCADE,
    area_id uuid NOT NULL REFERENCES core.area_of_interest(id),
    baseline_observation_id uuid NOT NULL REFERENCES core.source_observation(id),
    event_observation_id uuid NOT NULL REFERENCES core.source_observation(id),
    incidence_tolerance_deg double precision NOT NULL CHECK (incidence_tolerance_deg IN (1,2,3)),
    speckle_filter varchar(32) NOT NULL CHECK (speckle_filter IN ('none','median3-db')),
    water_threshold_offset_db double precision NOT NULL CHECK (water_threshold_offset_db BETWEEN -1 AND 1),
    change_percentile double precision NOT NULL CHECK (change_percentile IN (90,95,99)),
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (baseline_observation_id <> event_observation_id)
);

CREATE INDEX flood_selection_area_idx ON flood.analysis_selection(area_id, created_at DESC);
