-- note-auto データベース初期スキーマ

CREATE TABLE IF NOT EXISTS topics (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    genre       TEXT    NOT NULL,
    keyword     TEXT    NOT NULL,
    source      TEXT    NOT NULL CHECK (source IN ('google_trends', 'note_search')),
    score       INTEGER CHECK (score BETWEEN 1 AND 15),
    status      TEXT    NOT NULL DEFAULT 'pending'
                        CHECK (status IN ('pending', 'selected', 'archived')),
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS drafts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id    INTEGER NOT NULL REFERENCES topics(id),
    title       TEXT    NOT NULL,
    body        TEXT    NOT NULL DEFAULT '',
    tags        TEXT    NOT NULL DEFAULT '',   -- カンマ区切り
    price       INTEGER NOT NULL DEFAULT 0,    -- 0 = 無料
    status      TEXT    NOT NULL DEFAULT 'drafting'
                        CHECK (status IN ('drafting', 'ready', 'imported')),
    file_path   TEXT,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS posts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    draft_id     INTEGER NOT NULL REFERENCES drafts(id),
    note_url     TEXT,
    status       TEXT    NOT NULL DEFAULT 'draft_saved'
                         CHECK (status IN ('draft_saved', 'published', 'measured')),
    published_at TEXT,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS metrics (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id     INTEGER NOT NULL REFERENCES posts(id),
    likes       INTEGER NOT NULL DEFAULT 0,
    views       INTEGER NOT NULL DEFAULT 0,
    revenue     INTEGER NOT NULL DEFAULT 0,   -- 円
    measured_at TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- updated_at 自動更新トリガー（SQLiteのDEFAULTはINSERT時のみ機能するため）
CREATE TRIGGER IF NOT EXISTS topics_updated_at
AFTER UPDATE ON topics
BEGIN
    UPDATE topics SET updated_at = datetime('now', 'localtime') WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS drafts_updated_at
AFTER UPDATE ON drafts
BEGIN
    UPDATE drafts SET updated_at = datetime('now', 'localtime') WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS posts_updated_at
AFTER UPDATE ON posts
BEGIN
    UPDATE posts SET updated_at = datetime('now', 'localtime') WHERE id = NEW.id;
END;
