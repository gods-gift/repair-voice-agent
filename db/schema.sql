-- PostgreSQL holds the facts that must stay consistent: who, when, which technician.
DROP TABLE IF EXISTS schedule, call_responses, waiting_list, visits, technicians, customers CASCADE;

CREATE TABLE customers (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    phone       TEXT NOT NULL,              -- mock numbers only
    do_not_call BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE technicians (
    id   TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

-- The original booking. It never changes, so we can see what the customer first asked for.
CREATE TABLE visits (
    id            TEXT PRIMARY KEY,
    customer_id   TEXT NOT NULL REFERENCES customers(id),
    technician_id TEXT NOT NULL REFERENCES technicians(id),
    visit_date    DATE NOT NULL,
    slot          TEXT NOT NULL CHECK (slot IN ('09-11','11-13','14-16','16-18')),
    appliance     TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'booked'
                  CHECK (status IN ('booked','confirmed','rescheduled','cancelled','on_hold'))
);

CREATE TABLE waiting_list (
    id             TEXT PRIMARY KEY,
    customer_id    TEXT NOT NULL REFERENCES customers(id),
    appliance      TEXT NOT NULL,
    problem        TEXT NOT NULL,
    preferred_slot TEXT CHECK (preferred_slot IN ('09-11','11-13','14-16','16-18')), -- NULL = any
    waiting_since  DATE NOT NULL,
    status         TEXT NOT NULL DEFAULT 'waiting'
                   CHECK (status IN ('waiting','offered','human'))
);

-- One row for every dial attempt, including no answer and wrong key.
CREATE TABLE call_responses (
    id          BIGSERIAL PRIMARY KEY,
    visit_id    TEXT NOT NULL REFERENCES visits(id),
    attempt     INT  NOT NULL,
    key_pressed TEXT,                       -- NULL = no answer
    result      TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE schedule (
    id            BIGSERIAL PRIMARY KEY,
    visit_date    DATE NOT NULL,
    technician_id TEXT NOT NULL REFERENCES technicians(id),
    slot          TEXT NOT NULL CHECK (slot IN ('09-11','11-13','14-16','16-18')),
    customer_id   TEXT NOT NULL REFERENCES customers(id),
    visit_id      TEXT REFERENCES visits(id),        -- NULL for waiting-list customers
    status        TEXT NOT NULL DEFAULT 'reserved'
                  CHECK (status IN ('reserved','confirmed','held','offered')),
    reason        TEXT,
    UNIQUE (visit_date, technician_id, slot),        -- a technician slot cannot be booked twice
    UNIQUE (visit_date, customer_id)                 -- a customer cannot hold two slots
);
