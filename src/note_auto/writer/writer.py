"""prompt_builder と importer を束ねるコーディネーター。"""

import typer

from ..db import get_connection
from ..models import Topic
from .image_prompt import build_image_prompt
from .importer import import_draft, read_title
from .note_reference import fetch_note_titles
from .prompt_builder import build_prompt


class Writer:
    def __init__(self, persona: str) -> None:
        self.persona = persona

    def generate_prompt(self, topic_id: int) -> str:
        """topic_id に対応する記事生成プロンプトを返す。"""
        topic = self._fetch_topic(topic_id)

        typer.echo("🔍 noteの参考記事タイトルを取得中...", err=True)
        note_titles = fetch_note_titles(topic.genre)

        return build_prompt(topic, self.persona, note_titles=note_titles)

    def generate_image_prompt(self, title: str, topic_id: int, draft_id: int | None = None) -> str:
        """記事タイトルとトピックから画像生成プロンプトを返す。"""
        topic = self._fetch_topic(topic_id)
        return build_image_prompt(title=title, keyword=topic.keyword, draft_id=draft_id)

    def import_file(self, filepath: str, topic_id: int) -> int:
        """Markdown ファイルを DB に登録し、draft_id を返す。"""
        return import_draft(filepath, topic_id)

    def read_title_from_file(self, filepath: str) -> str:
        """Markdown ファイルからタイトルだけを読み取る。"""
        return read_title(filepath)

    def _fetch_topic(self, topic_id: int) -> Topic:
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM topics WHERE id = ?", (topic_id,)
            ).fetchone()
        finally:
            conn.close()

        if row is None:
            raise ValueError(f"topic_id={topic_id} が見つかりません")

        return Topic(
            id=row["id"],
            genre=row["genre"],
            keyword=row["keyword"],
            source=row["source"],
            score=row["score"],
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
