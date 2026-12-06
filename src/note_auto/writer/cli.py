"""note-auto write サブコマンド。"""

import os
from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv

from .writer import Writer

load_dotenv()

write_app = typer.Typer(help="記事ドラフトの生成・インポート")


@write_app.callback(invoke_without_command=True)
def write(
    ctx: typer.Context,
    topic_id: Optional[int] = typer.Option(
        None, "--topic-id", "-t", help="対象の topic ID"
    ),
    import_file: Optional[str] = typer.Option(
        None, "--import", "-i", help="インポートする Markdown ファイルパス"
    ),
) -> None:
    """
    トピックから記事生成プロンプトを作成してクリップボードにコピーする。
    --import を指定するとドラフトを DB に登録する。
    """
    if ctx.invoked_subcommand is not None:
        return

    if topic_id is None:
        typer.echo("エラー: --topic-id を指定してください", err=True)
        raise typer.Exit(1)

    persona = os.getenv("AUTHOR_PERSONA", "")
    if not persona:
        typer.echo("エラー: .env に AUTHOR_PERSONA を設定してください", err=True)
        raise typer.Exit(1)

    writer = Writer(persona=persona)

    # --- インポートモード ---
    if import_file:
        try:
            draft_id = writer.import_file(import_file, topic_id)
            typer.echo(f"✓ ドラフトを登録しました（draft_id={draft_id}）")
            typer.echo(f"  次のステップ: note-auto publish --draft-id {draft_id}")
        except (FileNotFoundError, ValueError) as e:
            typer.echo(f"エラー: {e}", err=True)
            raise typer.Exit(1)
        return

    # --- プロンプト生成モード ---
    try:
        prompt = writer.generate_prompt(topic_id)
    except ValueError as e:
        typer.echo(f"エラー: {e}", err=True)
        raise typer.Exit(1)

    typer.echo(prompt)
    typer.echo("\n" + "─" * 60)

    # 記事プロンプトをクリップボードへコピー
    try:
        import pyperclip
        pyperclip.copy(prompt)
        typer.echo("✓ 記事生成プロンプトをクリップボードにコピーしました")
    except Exception:
        typer.echo("⚠ クリップボードへのコピーに失敗しました（手動でコピーしてください）")

    typer.echo("\nClaude に貼り付けて記事を生成し、drafts/ に保存してください。")
    typer.echo("完了したら Enter を押してください...")
    input()

    # ファイルパス入力（存在しない場合は聞き直し）
    while True:
        article_path = typer.prompt("記事ファイルのパスを入力してください (例: drafts/article.md)").strip()
        if Path(article_path).exists():
            break
        typer.echo(f"✗ ファイルが見つかりません: {article_path}")
        typer.echo("  もう一度入力してください。")

    try:
        title = writer.read_title_from_file(article_path)
    except (FileNotFoundError, ValueError) as e:
        typer.echo(f"エラー: {e}", err=True)
        raise typer.Exit(1)

    typer.echo(f"\n📝 タイトル: {title}")

    # 先に drafts に登録して draft_id を確定させる
    typer.echo("📥 記事を drafts に登録中...")
    try:
        draft_id = writer.import_file(article_path, topic_id)
        typer.echo(f"✓ 登録完了（draft_id={draft_id}）")
    except (FileNotFoundError, ValueError) as e:
        typer.echo(f"エラー: {e}", err=True)
        raise typer.Exit(1)

    # draft_id 確定後に画像プロンプトを生成
    typer.echo("🖼  画像生成プロンプトを作成中...")
    image_prompt = writer.generate_image_prompt(title=title, topic_id=topic_id, draft_id=draft_id)
    typer.echo("\n" + image_prompt)
    typer.echo("\n" + "─" * 60)

    try:
        import pyperclip
        pyperclip.copy(image_prompt)
        typer.echo("✓ 画像生成プロンプトをクリップボードにコピーしました")
        typer.echo(f"  ChatGPT Image 2.0 に貼り付けてサムネイル画像を生成し、draft_{draft_id}_thumbnail という名前で保存してください。")
        typer.echo("  生成した画像は note のヘッダー画像に直接アップロードしてください。")
    except Exception:
        typer.echo("⚠ クリップボードへのコピーに失敗しました（手動でコピーしてください）")

    typer.echo(f"\n  次のステップ: note-auto publish --draft-id {draft_id}")
