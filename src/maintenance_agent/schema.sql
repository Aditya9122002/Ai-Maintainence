-- Reference data and repair history. Loaded from data/synthetic/*.csv.
CREATE TABLE IF NOT EXISTS equipment (
    id text PRIMARY KEY, name text NOT NULL UNIQUE, type text NOT NULL, site text NOT NULL);
CREATE TABLE IF NOT EXISTS components (
    part_no text PRIMARY KEY, name text NOT NULL, stock integer NOT NULL CHECK (stock >= 0));
CREATE TABLE IF NOT EXISTS equipment_components (
    equipment_id text REFERENCES equipment, part_no text REFERENCES components,
    PRIMARY KEY (equipment_id, part_no));
CREATE TABLE IF NOT EXISTS sensor_facts (
    equipment_type text, failure_mode text, sensor text, source text NOT NULL,
    PRIMARY KEY (equipment_type, failure_mode, sensor));
CREATE TABLE IF NOT EXISTS failure_actions (
    equipment_type text, failure_mode text, action text NOT NULL,
    PRIMARY KEY (equipment_type, failure_mode));
CREATE TABLE IF NOT EXISTS work_orders (
    id text PRIMARY KEY, reported_on date NOT NULL, equipment_id text NOT NULL REFERENCES equipment,
    failure_mode text NOT NULL, action text NOT NULL, part_no text REFERENCES components,
    outcome text NOT NULL CHECK (outcome IN ('resolved', 'recurred')));
CREATE INDEX IF NOT EXISTS work_orders_equipment_date ON work_orders (equipment_id, reported_on);

-- Written by the application only. The agent's database user gets no access to these.
CREATE TABLE IF NOT EXISTS drafts (
    id uuid PRIMARY KEY, equipment_id text NOT NULL REFERENCES equipment, problem text NOT NULL,
    action text NOT NULL, status text NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'rejected')),
    created_by text NOT NULL, decided_by text, created_at timestamptz NOT NULL DEFAULT now(),
    decided_at timestamptz);
CREATE TABLE IF NOT EXISTS approved_work_orders (
    draft_id uuid PRIMARY KEY REFERENCES drafts, equipment_id text NOT NULL REFERENCES equipment,
    problem text NOT NULL, action text NOT NULL, approved_by text NOT NULL,
    approved_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS audit_log (
    id bigserial PRIMARY KEY, at timestamptz NOT NULL DEFAULT now(), actor text NOT NULL,
    event text NOT NULL, detail jsonb NOT NULL);
