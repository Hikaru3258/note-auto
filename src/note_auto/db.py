"""SQLite接続ユーティリティ。"""

import os
import sqlite3
from pathlib import Path


def get_db_path() -> Path:
    return Path(os.getenv("DB_PATH", "data/note_auto.db"))


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
