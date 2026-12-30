-- Runs every time the app starts. Safe to repeat: it only creates what is missing,
-- and it never touches recruiters_raw or table_copy.

CREATE TABLE IF NOT EXISTS uploads (
    upload_id     integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    file_name     text        NOT NULL,
    uploaded_at   timestamptz NOT NULL DEFAULT now(),
    rows_new      integer     NOT NULL,
    rows_updated  integer     NOT NULL,
    rows_same     integer     NOT NULL,
    rows_rejected integer     NOT NULL
);

CREATE TABLE IF NOT EXISTS incidents (
    incident_id    text    PRIMARY KEY,
    incident_date  date    NOT NULL,
    entity_id      text    NOT NULL,
    entity_name    text    NOT NULL,
    entity_address text    NOT NULL,
    entity_city    text    NOT NULL,
    entity_pincode text    NOT NULL CHECK (entity_pincode ~ '^[1-9][0-9]{5}$'),
    no_grievance   integer NOT NULL CHECK (no_grievance BETWEEN 1 AND 1000),
    login_area     text    NOT NULL,
    country        text    NOT NULL,
    fraud_type     text    NOT NULL,
    review_status  text    NOT NULL,
    ip_address     text    NOT NULL,
    upload_id      integer NOT NULL REFERENCES uploads
);

CREATE TABLE IF NOT EXISTS rejected_rows (
    upload_id  integer NOT NULL REFERENCES uploads,
    row_number integer NOT NULL,
    reasons    text    NOT NULL,
    raw_row    jsonb   NOT NULL
);

-- Power BI reads this view. The column names match cleanedfinaldata.csv exactly,
-- so the existing visuals keep working when you switch the source.
CREATE OR REPLACE VIEW powerbi_incidents AS
SELECT entity_name, entity_address, no_grievance, incident_id, incident_date,
       entity_id, login_area, country, fraud_type, review_status,
       entity_pincode AS "Entity_Pincode",
       entity_city,
       ip_address     AS "IP_Address"
FROM incidents;
