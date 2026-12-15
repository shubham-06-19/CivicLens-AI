CREATE SCHEMA IF NOT EXISTS sanitation;
CREATE TABLE sanitation.area_reviewer (
 area_id uuid NOT NULL REFERENCES core.area_of_interest(id), subject varchar(200) NOT NULL,
 PRIMARY KEY(area_id,subject)
);
CREATE TABLE sanitation.run (
 id uuid PRIMARY KEY, area_id uuid NOT NULL REFERENCES core.area_of_interest(id),
 job_id uuid NOT NULL UNIQUE REFERENCES core.analysis_job(id), submitted_by varchar(200) NOT NULL,
 idempotency_key varchar(128) NOT NULL, request_hash char(64) NOT NULL,
 source_mode varchar(16) NOT NULL CHECK(source_mode IN ('UPLOAD','LIVE')),
 created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(submitted_by,idempotency_key)
);
CREATE TABLE sanitation.observation (
 id uuid PRIMARY KEY, run_id uuid NOT NULL REFERENCES sanitation.run(id),
 image_id uuid NOT NULL REFERENCES core.artifact(id), source_id varchar(200) NOT NULL,
 captured_at timestamptz NOT NULL, longitude double precision NOT NULL CHECK(longitude BETWEEN -180 AND 180),
 latitude double precision NOT NULL CHECK(latitude BETWEEN -90 AND 90),
 sha256 char(64) NOT NULL, phash char(16) NOT NULL, embedding jsonb,
 details jsonb NOT NULL, duplicate_alerts jsonb NOT NULL DEFAULT '[]',
 UNIQUE(run_id,source_id)
);
CREATE INDEX sanitation_observation_history ON sanitation.observation(captured_at DESC);
CREATE TABLE sanitation.review (
 id uuid PRIMARY KEY, observation_id uuid NOT NULL REFERENCES sanitation.observation(id),
 version integer NOT NULL CHECK(version>0), reviewer varchar(200) NOT NULL,
 status varchar(24) NOT NULL CHECK(status IN ('CANDIDATE','NO_VISIBLE_WASTE','UNCERTAIN','UNUSABLE')),
 candidates jsonb NOT NULL CHECK(jsonb_typeof(candidates)='array'),
 reason varchar(1000) NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(observation_id,version)
);
