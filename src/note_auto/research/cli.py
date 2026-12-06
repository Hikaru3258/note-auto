"""note-auto research サブコマンド。"""

import os

import typer
from dotenv import load_dotenv

from .researcher import Researcher

load_dotenv()

research_app = typer.Typer(help="Google Trends + note検索でトピックを収集する")


@research_app.callback(invoke_without_command=True)
def research(
    ctx: typer.Context,
    genre: str = typer.Option(
        None,
        "--genre",
        "-g",
        help="検索ジャンル。省略時は .env の GENRES を使用",
    ),
    limit: int = typer.Option(
        20,
        "--limit",
        "-l",
        help="ジャンルあたりの最大取得件数",
    ),
) -> None:
    """Google Trends + note検索でトピックを収集し、topicsテーブルに保存する。"""
    if ctx.invoked_subcommand is not None:
        return

    genres_raw = genre or os.getenv("GENRES", "")
    genres = [g.strip() for g in genres_raw.split(",") if g.strip()]

    if not genres:
        typer.echo(
            "エラー: --genre を指定するか、.env に GENRES を設定してください", err=True
        )
        raise typer.Exit(1)

    interval = int(os.getenv("REQUEST_INTERVAL", "3"))

    typer.echo(f"リサーチ開始: {genres}")
    count = Researcher(interval=interval).run(genres, limit)
    typer.echo(f"✓ {count} 件のトピックを新規保存しました")
