"""CLIエントリーポイント。typerで note-auto コマンドを定義する。"""

import typer

from .publisher.cli import publish_app
from .research.cli import research_app
from .writer.cli import write_app

app = typer.Typer(
    name="note-auto",
    help="noteの記事作成・投稿を半自動化するツール",
    no_args_is_help=True,
)

app.add_typer(research_app, name="research")
app.add_typer(write_app, name="write")
app.add_typer(publish_app, name="publish")


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())


if __name__ == "__main__":
    app()
