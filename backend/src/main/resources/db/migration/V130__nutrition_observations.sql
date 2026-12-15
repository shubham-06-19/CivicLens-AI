CREATE SCHEMA IF NOT EXISTS nutrition;
CREATE TABLE nutrition.institution (
 id uuid PRIMARY KEY, area_id uuid NOT NULL REFERENCES core.area_of_interest(id),
 name varchar(160) NOT NULL, created_by varchar(200) NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE nutrition.reviewer_grant (
 institution_id uuid NOT NULL REFERENCES nutrition.institution(id), subject varchar(200) NOT NULL,
 PRIMARY KEY(institution_id,subject)
);
CREATE TABLE nutrition.menu_version (
 id uuid PRIMARY KEY, institution_id uuid NOT NULL REFERENCES nutrition.institution(id), service_date date NOT NULL,
 version integer NOT NULL CHECK(version > 0), items jsonb NOT NULL, created_by varchar(200) NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(institution_id,service_date,version)
);
CREATE TABLE nutrition.observation (
 id uuid PRIMARY KEY, institution_id uuid NOT NULL REFERENCES nutrition.institution(id),
 menu_id uuid NOT NULL REFERENCES nutrition.menu_version(id), job_id uuid NOT NULL UNIQUE REFERENCES core.analysis_job(id),
 image_id uuid NOT NULL REFERENCES core.artifact(id), request_hash char(64) NOT NULL,
 idempotency_key varchar(128) NOT NULL, submitted_by varchar(200) NOT NULL,
 authorization_basis varchar(300) NOT NULL, attribution varchar(500) NOT NULL,
 analysis jsonb, image_sha256 char(64), phash char(16), embedding jsonb, duplicate_alerts jsonb NOT NULL DEFAULT '[]',
 created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(submitted_by,idempotency_key)
);
CREATE INDEX nutrition_observation_history_idx ON nutrition.observation(institution_id,created_at DESC);
CREATE TABLE nutrition.review (
 id uuid PRIMARY KEY, observation_id uuid NOT NULL REFERENCES nutrition.observation(id),
 reviewer varchar(200) NOT NULL, disposition varchar(16) NOT NULL CHECK(disposition IN ('CONFIRM','CORRECT','DEFER')),
 visible_items jsonb NOT NULL, comparison jsonb NOT NULL, reason varchar(1000) NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX nutrition_review_history_idx ON nutrition.review(observation_id,created_at DESC);
