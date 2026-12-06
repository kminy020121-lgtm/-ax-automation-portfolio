-- PostgreSQL schema behind the shared consistency-check app (names generalized).
-- The production app stores, for the whole team:
--   * the matching rule for each (item, field) pair, with a change history (who changed what, when)
--   * which rows a reviewer has marked as done
-- so every reviewer sees the same rules and the same progress.

CREATE TABLE IF NOT EXISTS match_rule (
    item        text        NOT NULL,
    field       text        NOT NULL,
    cfg         jsonb       NOT NULL,          -- e.g. {"method": "fiber"} or {"method": "prefix", "sep": "_"}
    updated_by  text,
    updated_at  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (item, field)
);

CREATE TABLE IF NOT EXISTS match_rule_history (
    id          bigserial   PRIMARY KEY,
    item        text        NOT NULL,
    field       text        NOT NULL,
    old_cfg     jsonb,
    new_cfg     jsonb,
    updated_by  text,
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS match_rule_history_idx ON match_rule_history (item, field, id DESC);

CREATE TABLE IF NOT EXISTS review_done (
    key         text        PRIMARY KEY,       -- product + field
    item        text        NOT NULL,
    updated_by  text,
    updated_at  timestamptz NOT NULL DEFAULT now()
);

-- Saving a rule = one transaction: lock the row, upsert, write history.
-- BEGIN;
-- SELECT cfg FROM match_rule WHERE item = $1 AND field = $2 FOR UPDATE;
-- INSERT INTO match_rule (item, field, cfg, updated_by, updated_at) VALUES ($1, $2, $3, $4, now())
--   ON CONFLICT (item, field) DO UPDATE
--   SET cfg = EXCLUDED.cfg, updated_by = EXCLUDED.updated_by, updated_at = now();
-- INSERT INTO match_rule_history (item, field, old_cfg, new_cfg, updated_by) VALUES ($1, $2, $5, $3, $4);
-- COMMIT;
