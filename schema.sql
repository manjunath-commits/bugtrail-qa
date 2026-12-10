CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('tester', 'developer'))
);

CREATE TABLE IF NOT EXISTS bugs (
    id          INTEGER PRIMARY KEY,
    title       TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 1 AND 100),
    steps       TEXT NOT NULL,
    severity    TEXT NOT NULL CHECK (severity IN ('Low', 'Medium', 'High', 'Critical')),
    status      TEXT NOT NULL DEFAULT 'New'
                CHECK (status IN ('New', 'In Progress', 'Fixed', 'Verified', 'Closed', 'Reopened')),
    reported_by INTEGER NOT NULL REFERENCES users (id),
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- One row per status change, so every bug has a full audit trail.
CREATE TABLE IF NOT EXISTS history (
    id         INTEGER PRIMARY KEY,
    bug_id     INTEGER NOT NULL REFERENCES bugs (id),
    old_status TEXT,
    new_status TEXT NOT NULL,
    changed_by INTEGER NOT NULL REFERENCES users (id),
    changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
