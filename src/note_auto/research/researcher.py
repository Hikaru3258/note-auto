"""Google Trends と note検索を束ねて topics テーブルに保存する。"""

import sqlite3

import typer

from ..db import get_connection
from .note_search import search_note
from .trends import get_trending_keywords


class Researcher:
    def __init__(self, interval: int = 3) -> None:
        self.interval = interval

    def run(self, genres: list[str], limit: int = 20) -> int:
        """全ジャンルを処理し、保存した件数を返す。"""
        total = 0
        conn = get_connection()
        try:
            for genre in genres:
                typer.echo(f"  → {genre} ...")
                total += self._process_genre(conn, genre, limit)
            conn.commit()
            deleted = self._cleanup_old_topics(conn)
            if deleted:
                typer.echo(f"  🗑  古いネタ {deleted} 件を削除しました（直近3回分を保持）")
        finally:
            conn.close()
        return total

    def _process_genre(self, conn: sqlite3.Connection, genre: str, limit: int) -> int:
        saved = 0
        half = max(limit // 2, 5)

        typer.echo(f"     Google Trends 取得中 ...", nl=False)
        trend_kws = get_trending_keywords(genre, half)
        typer.echo(f" {len(trend_kws)} 件")
        for kw in trend_kws:
            if self._insert_topic(conn, genre, kw, "google_trends"):
                saved += 1

        typer.echo(f"     note検索 取得中 ...", nl=False)
        note_titles = search_note(genre, half, self.interval)
        typer.echo(f" {len(note_titles)} 件")
        for title in note_titles:
            if self._insert_topic(conn, genre, title, "note_search"):
                saved += 1

        return saved

    def _cleanup_old_topics(self, conn: sqlite3.Connection, keep_runs: int = 3) -> int:
        """直近 keep_runs 日分を残し、それより古い pending トピックを削除する。"""
        rows = conn.execute(
            """SELECT DISTINCT date(created_at) AS day FROM topics
               ORDER BY day DESC LIMIT ?""",
            (keep_runs,),
        ).fetchall()

        if len(rows) < keep_runs:
            return 0

        cutoff = rows[-1]["day"]
        result = conn.execute(
            "DELETE FROM topics WHERE status = 'pending' AND date(created_at) < ?",
            (cutoff,),
        )
        conn.commit()
        return result.rowcount

    def _insert_topic(
        self, conn: sqlite3.Connection, genre: str, keyword: str, source: str
    ) -> bool:
        """重複がなければ INSERT して True を返す。"""
        exists = conn.execute(
            "SELECT 1 FROM topics WHERE genre = ? AND keyword = ?",
            (genre, keyword),
        ).fetchone()
        if exists:
            return False
        conn.execute(
            "INSERT INTO topics (genre, keyword, source, status) VALUES (?, ?, ?, 'pending')",
            (genre, keyword, source),
        )
        return True
