"""note-auto compose サブコマンド。"""

from pathlib import Path

import typer

from ..db import get_connection
from .compose import compose

compose_app = typer.Typer(help="背景画像に記事タイトルを合成してヘッダー画像を生成する")


@compose_app.callback(invoke_without_command=True)
def compose_cmd(
    ctx: typer.Context,
    draft_id: int = typer.Option(..., "--draft-id", "-d", help="対象の draft ID"),
    image: str = typer.Option(..., "--image", "-i", help="背景画像のパス（ChatGPTで生成したもの）"),
    output: str = typer.Option("", "--output", "-o", help="出力パス（省略時: drafts/image/draft_{id}_image.png）"),
) -> None:
    """
    ChatGPT で生成した背景画像に、DB から取得した記事タイトルを合成する。
    出力画像を note のヘッダー画像としてアップロードしてください。
    """
    if ctx.invoked_subcommand is not None:
        return

    title = _fetch_title(draft_id)
    out = output or f"drafts/image/draft_{draft_id}_image.png"

    typer.echo(f"  タイトル : {title}")
    typer.echo(f"  背景画像 : {image}")
    typer.echo(f"  出力先   : {out}")

    try:
        saved = compose(bg_path=image, title=title, output_path=out)
        typer.echo(f"✓ 画像を保存しました: {saved}")
    except FileNotFoundError as e:
        typer.echo(f"エラー: {e}", err=True)
        raise typer.Exit(1)


def _fetch_title(draft_id: int) -> str:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT title FROM drafts WHERE id = ?", (draft_id,)
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        typer.echo(f"エラー: draft_id={draft_id} が見つかりません", err=True)
        raise typer.Exit(1)

    return row["title"]
