"""DBに蓄積した note 記事タイトルを参考情報として取得する。"""

from ..db import get_connection


def fetch_note_titles(genre: str, limit: int = 8) -> list[str]:
    """同ジャンルの note_search タイトルをDBから取得し、クリーンアップして返す。"""
    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT keyword FROM topics
               WHERE genre = ? AND source = 'note_search'
               ORDER BY id DESC LIMIT ?""",
            (genre, limit),
        ).fetchall()
    finally:
        conn.close()

    titles = []
    for row in rows:
        title = row["keyword"].split("#")[0].strip()
        if 5 <= len(title) <= 80:
            titles.append(title)

    return titles
