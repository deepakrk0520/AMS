-- The knowledge base (P9-T05). It can be rebuilt from its sources at any time, so there are no migrations:
-- to change these tables, drop them and restart the service.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    id          text PRIMARY KEY,
    kind        text NOT NULL,
    title       text NOT NULL,
    fingerprint text NOT NULL,
    updated_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS passages (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id text NOT NULL REFERENCES documents ON DELETE CASCADE,
    section     text NOT NULL,
    text        text NOT NULL,
    -- The meaning, as a point in a space with 1536 dimensions.
    embedding   vector(1536) NOT NULL,
    -- The words, for the search by keywords.
    words       tsvector NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_passages_document_id ON passages (document_id);
CREATE INDEX IF NOT EXISTS ix_passages_embedding ON passages USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS ix_passages_words ON passages USING gin (words);

-- What the language model has cost (P15-T09). This cannot be rebuilt, so do not drop it.
CREATE TABLE IF NOT EXISTS model_usage (
    day           date    NOT NULL,  -- UTC
    incident_id   text    NOT NULL,  -- empty: not for an investigation
    agent         text    NOT NULL,
    model         text    NOT NULL,
    questions     integer NOT NULL,
    input_tokens  bigint  NOT NULL,
    output_tokens bigint  NOT NULL,
    cost_usd      numeric NOT NULL,
    PRIMARY KEY (day, incident_id, agent, model)
);
