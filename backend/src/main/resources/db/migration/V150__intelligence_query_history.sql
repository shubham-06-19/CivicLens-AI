CREATE SCHEMA IF NOT EXISTS intelligence;
CREATE TABLE intelligence.query_history (
    id uuid PRIMARY KEY,
    area_id uuid NOT NULL REFERENCES core.area_of_interest(id),
    actor_id varchar(200) NOT NULL,
    question varchar(1000) NOT NULL,
    response jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX intelligence_history_actor_idx ON intelligence.query_history(actor_id, area_id, created_at DESC);
