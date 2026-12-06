"""note-auto publish サブコマンド。"""

import os
from pathlib import Path

import typer
from dotenv import load_dotenv

from .publisher import Publisher

load_dotenv()

publish_app = typer.Typer(help="承認済みドラフトを note の下書き画面に流し込む")

_STATE_PATH = Path("data/playwright_state.json")


@publish_app.callback(invoke_without_command=True)
def publish(
    ctx: typer.Context,
    draft_id: int = typer.Option(..., "--draft-id", "-d", help="投稿する draft ID"),
) -> None:
    """
    drafts テーブルの ready ドラフトを note 下書き画面に自動入力する。
    公開ボタンは押さない。ブラウザで確認してから人間が押す。
    """
    if ctx.invoked_subcommand is not None:
        return

    email = os.getenv("NOTE_EMAIL", "")
    password = os.getenv("NOTE_PASSWORD", "")

    if not email or not password:
        typer.echo("エラー: .env に NOTE_EMAIL と NOTE_PASSWORD を設定してください", err=True)
        raise typer.Exit(1)

    if not _check_daily_limit():
        raise typer.Exit(1)

    publisher = Publisher(
        email=email,
        password=password,
        state_path=_STATE_PATH,
        x_api_key=os.getenv("X_API_KEY", ""),
        x_api_secret=os.getenv("X_API_SECRET", ""),
        x_access_token=os.getenv("X_ACCESS_TOKEN", ""),
        x_access_token_secret=os.getenv("X_ACCESS_TOKEN_SECRET", ""),
        note_username=os.getenv("NOTE_USERNAME", ""),
    )

    try:
        post_id = publisher.publish(draft_id)
        typer.echo(f"✓ 下書き保存を記録しました（post_id={post_id}）")
        typer.echo("  note でブラウザを開いて公開ボタンを押してください。")
    except ValueError as e:
        typer.echo(f"エラー: {e}", err=True)
        raise typer.Exit(1)
    except Exception as e:
        typer.echo(f"予期しないエラー: {e}", err=True)
        raise typer.Exit(1)


def _check_daily_limit() -> bool:
    """今日の投稿数が MAX_DAILY_POSTS を超えていないか確認する。"""
    max_posts = int(os.getenv("MAX_DAILY_POSTS", "3"))

    from ..db import get_connection
    conn = get_connection()
    try:
        count = conn.execute(
            """
            SELECT COUNT(*) FROM posts
            WHERE date(created_at) = date('now', 'localtime')
            """
        ).fetchone()[0]
    finally:
        conn.close()

    if count >= max_posts:
        typer.echo(
            f"エラー: 本日の投稿上限（{max_posts}件）に達しています。"
            " スパム判定回避のため明日以降に投稿してください。",
            err=True,
        )
        return False
    return True
