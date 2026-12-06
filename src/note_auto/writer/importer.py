"""Claude が生成した Markdown ドラフトを drafts テーブルへ登録する。"""

import re
import sqlite3
from pathlib import Path

from ..db import get_connection
from ..models import Draft


def read_title(filepath: str) -> str:
    """Markdown ファイルからタイトルだけを取り出す。"""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"ファイルが見つかりません: {filepath}")
    raw = path.read_text(encoding="utf-8")
    title, *_ = _parse(raw)
    if not title:
        raise ValueError("タイトル行（# ）が見つかりません")
    return title


def import_draft(filepath: str, topic_id: int) -> int:
    """
    Markdown ファイルをパースして drafts テーブルに INSERT し、draft_id を返す。
    あわせて topics.status を 'selected' に更新する。

    期待するファイルフォーマット:
        # タイトル
        **タグ:** tag1,tag2,...
        **価格:** 0
        ---
        本文...
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"ファイルが見つかりません: {filepath}")

    raw = path.read_text(encoding="utf-8")
    title, tags, price, body, x_post = _parse(raw)

    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO drafts (topic_id, title, body, tags, price, x_post, status, file_path)
            VALUES (?, ?, ?, ?, ?, ?, 'ready', ?)
            """,
            (topic_id, title, body, tags, price, x_post, str(path.resolve())),
        )
        draft_id = cursor.lastrowid

        conn.execute(
            "UPDATE topics SET status = 'selected' WHERE id = ?",
            (topic_id,),
        )
        conn.commit()
    finally:
        conn.close()

    return draft_id


def _parse(raw: str) -> tuple[str, str, int, str, str]:
    """Markdown テキストから (title, tags, price, body, x_post) を抽出する。"""
    lines = raw.splitlines()

    title = ""
    tags = ""
    price = 0
    body_start = 0

    for i, line in enumerate(lines):
        if not title and line.startswith("# "):
            title = line[2:].strip()
            continue

        tag_match = re.match(r"\*\*タグ:\*\*\s*(.+)", line)
        if tag_match:
            tags = tag_match.group(1).strip()
            continue

        price_match = re.match(r"\*\*価格:\*\*\s*(\d+)", line)
        if price_match:
            price = int(price_match.group(1))
            continue

        if line.strip() == "---" and title:
            body_start = i + 1
            break

    full_body = "\n".join(lines[body_start:])

    # ---x-post--- でbodyとX投稿文を分割する
    if "---x-post---" in full_body:
        body_part, x_post_part = full_body.split("---x-post---", 1)
        body = body_part.strip()
        x_post = x_post_part.strip()
    else:
        body = full_body.strip()
        x_post = ""

    if not title:
        raise ValueError("タイトル行（# ）が見つかりません")
    if not body:
        raise ValueError("本文（--- 以降）が見つかりません")

    return title, tags, price, body, x_post
