CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE chunks (
    id         bigserial PRIMARY KEY,
    ticker     text NOT NULL,
    filing     text NOT NULL,
    period_end date NOT NULL,
    section    text NOT NULL,
    position   integer NOT NULL,
    text       text NOT NULL,
    embedding  vector(768),
    UNIQUE (filing, section, position)
);