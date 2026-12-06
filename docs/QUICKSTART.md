# クイックスタート

## このプロジェクトとは

`note-auto` は、note.com への記事投稿を **半自動化** する CLI ツールです。
Google トレンドとnote内検索でネタを収集し、記事ドラフトを生成し、Playwright でnoteの下書き画面に流し込むまでを補助します。
「公開ボタンを押す」最終工程だけは人間が行う設計で、アカウント凍結リスクを抑えながら月10,000〜15,000円の収益を目指します。

## 前提条件

| 項目 | バージョン / 備考 |
|---|---|
| Python | 3.11以上 |
| uv | 任意（推奨）/ pip でも可 |
| noteアカウント | **専用アカウント推奨**。メインアカウントでの利用は非推奨 |
| ネット環境 | Google トレンドAPIとnote.comにアクセスできること |

## 初期セットアップ

### 1. 仮想環境の作成と依存インストール

```bash
cd ~/note-auto
uv venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
uv pip install -e .
playwright install chromium
```

### 2. 設定ファイルの作成

```bash
cp .env.example .env
```

`.env` を編集して最低限以下を記入：

```dotenv
GENRES="生成AI,プログラミング学習"
AUTHOR_PERSONA="情報系大学生。実体験ベースで書く。"
NOTE_EMAIL="your@email.com"
NOTE_PASSWORD="yourpassword"
```

### 3. データベースの初期化

```bash
sqlite3 data/note_auto.db < migrations/001_init.sql
```

### 4. 動作確認

```bash
note-auto --help
```

ヘルプが表示されれば OK です。

## 次のステップ

[docs/WORKFLOW.md](./WORKFLOW.md) で日々の運用フローを確認してください。
機能の追加順序は [docs/PROMPTS.md](./PROMPTS.md) を参照してください。
