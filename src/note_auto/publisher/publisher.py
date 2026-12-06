"""login と note_writer を束ねて posts テーブルに記録するコーディネーター。"""

import asyncio
import os
import re
from pathlib import Path

from playwright.async_api import async_playwright

from ..db import get_connection
from ..models import Draft
from .login import ensure_login
from .note_writer import apply_publish_settings, create_draft, upload_header_image
from .x_poster import post_to_x


class Publisher:
    def __init__(
        self,
        email: str,
        password: str,
        state_path: Path,
        x_api_key: str = "",
        x_api_secret: str = "",
        x_access_token: str = "",
        x_access_token_secret: str = "",
        note_username: str = "",
    ) -> None:
        self.email = email
        self.password = password
        self.state_path = state_path
        self.x_api_key = x_api_key
        self.x_api_secret = x_api_secret
        self.x_access_token = x_access_token
        self.x_access_token_secret = x_access_token_secret
        self.note_username = note_username

    def publish(self, draft_id: int) -> int:
        """下書きを note に流し込み、post_id を返す。"""
        draft = self._fetch_draft(draft_id)
        url = asyncio.run(self._run(draft))
        # _run が公開URLを取得できなかった場合は NOTE_USERNAME で補完
        if not self._is_public_url(url):
            url = self._to_public_url(url) or url
        post_id = self._record_post(draft_id, url)
        self._maybe_post_to_x(draft, url)
        return post_id

    @staticmethod
    def _is_public_url(url: str) -> bool:
        """note.com の公開記事 URL かどうかを判定する。"""
        return bool(re.search(r'note\.com/[^/]+/n/[a-zA-Z0-9]+', url))

    @staticmethod
    def _extract_article_url(current_url: str, fallback_url: str) -> str:
        """公開後のページURLから記事URLを取り出す。
        公開に成功してリダイレクトされていれば current_url を返す。
        まだ編集画面にいる場合は fallback_url を返す。
        """
        if Publisher._is_public_url(current_url):
            return current_url
        return fallback_url

    @staticmethod
    def _find_thumbnail(draft_id: int) -> str:
        """drafts/image/draft_{id}_thumbnail.* を探してパスを返す。見つからなければ空文字。"""
        base = Path(f"drafts/image/draft_{draft_id}_thumbnail")
        for ext in ('.png', '.jpg', '.jpeg', '.webp', '.PNG', '.JPG', '.JPEG', '.WEBP'):
            path = base.with_suffix(ext)
            if path.exists():
                return str(path)
        return ""

    def _to_public_url(self, editor_url: str) -> str:
        """エディターURL（/notes/nXXX/edit）を公開URL（/{username}/n/nXXX）に変換する。
        NOTE_USERNAME 未設定の場合は空文字を返す。
        """
        if not self.note_username or not editor_url:
            return ""
        # editor_url: https://editor.note.com/notes/nrc59471921a6/edit
        # public_url: https://note.com/{username}/n/nrc59471921a6
        match = re.search(r'/notes/(n[a-zA-Z0-9]+)', editor_url)
        if not match:
            return ""
        note_id = match.group(1)
        return f"https://note.com/{self.note_username}/n/{note_id}"

    async def _run(self, draft: Draft) -> str:
        storage = str(self.state_path) if self.state_path.exists() else None

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)  # 確認しやすいよう headful
            context = await browser.new_context(
                storage_state=storage,
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
            )
            page = await context.new_page()

            await ensure_login(context, page, self.email, self.password, self.state_path)
            draft_url = await create_draft(page, draft)

            print(f"\n[note-auto] 記事を貼り付けました。")
            print(f"  編集URL: {draft_url or 'ブラウザを確認してください'}")

            # ヘッダー画像の自動アップロード
            image_path = self._find_thumbnail(draft.id)
            if not image_path:
                print(f"  サムネイル画像が見つかりません (drafts/image/draft_{draft.id}_thumbnail.*)")

            while True:
                if not image_path:
                    image_path = input("  画像ファイルのパスを入力 (Enterでスキップ): ").strip()
                    if not image_path:
                        print("  画像アップロードをスキップします。")
                        break

                print(f"  画像をアップロード中: {image_path}")
                success = await upload_header_image(page, image_path)
                if success:
                    print(f"  ✓ ヘッダー画像をアップロードしました。")
                    break
                else:
                    print(f"  ✗ アップロードに失敗しました: {image_path}")
                    image_path = input("  別のパスを入力 (Enterでスキップ): ").strip()
                    if not image_path:
                        print("  画像アップロードをスキップします。")
                        break

            await apply_publish_settings(page, draft)

            print("\n[note-auto] タグ・価格を設定しました。")
            print("  ブラウザで公開ボタンを押してください。")
            print("  公開後、Enter キーを押すとブラウザを閉じます...")
            input()

            # 公開後のページURLを取得。公開に成功していれば記事URLに遷移している
            note_url = self._extract_article_url(page.url, draft_url)
            if note_url != draft_url:
                print(f"  記事URL: {note_url}")

            await context.storage_state(path=str(self.state_path))
            await browser.close()

        return note_url

    def _maybe_post_to_x(self, draft: Draft, note_url: str) -> None:
        """X投稿文があればXに投稿する。APIキー未設定の場合はスキップ。"""
        if not all([self.x_api_key, self.x_api_secret, self.x_access_token, self.x_access_token_secret]):
            return
        if not draft.x_post:
            return

        print("\n[note-auto] Xに投稿しますか？ [Y/n]: ", end="", flush=True)
        answer = input().strip().lower()
        if answer in ("n", "no"):
            print("  Xへの投稿をスキップしました。")
            return

        post_text = self._with_hashtags(draft.x_post, draft.tags)

        try:
            x_url = post_to_x(
                text=post_text,
                note_url=note_url,
                api_key=self.x_api_key,
                api_secret=self.x_api_secret,
                access_token=self.x_access_token,
                access_token_secret=self.x_access_token_secret,
            )
            print(f"  ✓ Xに投稿しました: {x_url}")
        except Exception as e:
            print(f"  ✗ X投稿に失敗しました: {e}")

    @staticmethod
    def _with_hashtags(x_post: str, tags_csv: str) -> str:
        """X投稿文の先頭に記事タグからハッシュタグを付与する。"""
        if not tags_csv:
            return x_post
        tags = [t.strip() for t in tags_csv.split(',') if t.strip()][:3]
        hashtags = ' '.join(f'#{t}' for t in tags)
        return f"{hashtags}\n{x_post}"

    def _fetch_draft(self, draft_id: int) -> Draft:
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM drafts WHERE id = ? AND status = 'ready'",
                (draft_id,),
            ).fetchone()
        finally:
            conn.close()

        if row is None:
            raise ValueError(
                f"draft_id={draft_id} が見つかりません（status='ready' のドラフトのみ投稿可能）"
            )

        return Draft(
            id=row["id"],
            topic_id=row["topic_id"],
            title=row["title"],
            body=row["body"],
            tags=row["tags"],
            price=row["price"],
            x_post=row["x_post"] or "",
            status=row["status"],
            file_path=row["file_path"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _record_post(self, draft_id: int, note_url: str) -> int:
        conn = get_connection()
        try:
            cursor = conn.execute(
                """
                INSERT INTO posts (draft_id, note_url, status)
                VALUES (?, ?, 'draft_saved')
                """,
                (draft_id, note_url or None),
            )
            post_id = cursor.lastrowid

            conn.execute(
                "UPDATE drafts SET status = 'imported' WHERE id = ?",
                (draft_id,),
            )
            conn.commit()
        finally:
            conn.close()

        return post_id
