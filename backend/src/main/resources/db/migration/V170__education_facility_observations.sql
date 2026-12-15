CREATE SCHEMA IF NOT EXISTS education;
CREATE TABLE education.facility (
 id uuid PRIMARY KEY, area_id uuid NOT NULL REFERENCES core.area_of_interest(id),
 name varchar(160) NOT NULL, declared_conditions varchar(1000) NOT NULL,
 created_by varchar(200) NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE education.reviewer_grant (
 facility_id uuid NOT NULL REFERENCES education.facility(id), subject varchar(200) NOT NULL,
 PRIMARY KEY(facility_id,subject)
);
CREATE TABLE education.photo (
 id uuid PRIMARY KEY, facility_id uuid NOT NULL REFERENCES education.facility(id),
 artifact_id uuid NOT NULL REFERENCES core.artifact(id), category varchar(32) NOT NULL
 CHECK(category IN ('CLASSROOM','BUILDING','SANITATION','DRINKING_WATER','ACCESSIBILITY')),
 viewpoint varchar(80) NOT NULL, captured_at timestamptz NOT NULL,
 source_url varchar(1000), attribution varchar(500) NOT NULL, license varchar(200) NOT NULL,
 authorization_basis varchar(300) NOT NULL, submitted_by varchar(200) NOT NULL,
 privacy_state varchar(16) NOT NULL DEFAULT 'PENDING' CHECK(privacy_state IN ('PENDING','APPROVED','REJECTED')),
 privacy_reviewer varchar(200), privacy_reviewed_at timestamptz,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX education_photo_facility_idx ON education.photo(facility_id,captured_at);
CREATE TABLE education.inspection (
 job_id uuid PRIMARY KEY REFERENCES core.analysis_job(id), photo_id uuid NOT NULL REFERENCES education.photo(id),
 submitted_by varchar(200) NOT NULL, request_key varchar(128) NOT NULL,
 result jsonb, created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(photo_id,request_key)
);
CREATE TABLE education.review (
 job_id uuid NOT NULL REFERENCES education.inspection(job_id), version integer NOT NULL CHECK(version>0),
 reviewer varchar(200) NOT NULL, disposition varchar(24) NOT NULL
 CHECK(disposition IN ('CANDIDATE','NO_VISIBLE_DEFECT','UNCERTAIN')),
 candidates jsonb NOT NULL CHECK(jsonb_typeof(candidates)='array'),
 declared_comparison varchar(24) NOT NULL CHECK(declared_comparison IN ('AGREES','DISCREPANCY','UNASSESSED')),
 reason varchar(1000) NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(job_id,version)
);
ALTER TABLE education.inspection ADD COLUMN embedding jsonb;
ALTER TABLE education.photo ADD COLUMN purged_at timestamptz;
