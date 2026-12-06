# 機能追加プロンプト集

このプロジェクトは4段階で機能を追加します。
各プロンプトを **Claude Code のセッションに1つずつ** 投入してください。
一度に全部投げないこと。1日1プロンプトが推奨ペースです。

---

## 各プロンプトを投げる前のチェックリスト

### プロンプト2（リサーチ）を投げる前
- [ ] プロンプト1が完走してディレクトリ構成ができている
- [ ] `uv pip install -e .` で依存インストール済み
- [ ] `playwright install chromium` 済み
- [ ] `sqlite3 data/note_auto.db < migrations/001_init.sql` でDB初期化済み
- [ ] `.env` にジャンルを記入済み

### プロンプト3（ライター）を投げる前
- [ ] プロンプト2が完走して `note-auto research` が動く
- [ ] topicsテーブルに最低10件データが入っている
- [ ] `.env` に `AUTHOR_PERSONA` を書いた

### プロンプト4（パブリッシャー）を投げる前
- [ ] プロンプト3が完走して `note-auto write` が動く
- [ ] note専用アカウント作成済み + 2FA設定済み
- [ ] `.env` に `NOTE_EMAIL` と `NOTE_PASSWORD` を記入済み

---

## プロンプト2：トピックリサーチ機能

```
research/ モジュールを実装して。

## 前提コンテキスト（Claude Codeが毎回読む用）
このプロジェクトは note記事の作成・投稿を半自動化するツール。
- 構成: src/note_auto/ 配下にresearch, writer, publisher, analytics の4モジュール
- DB: SQLite (data/note_auto.db) でtopics, drafts, posts, metrics テーブル
- CLI: typer
- 設計思想: 完全自動化ではなく半自動（note規約・Proプラン上限回避のため）
- 既に docs/ 配下にQUICKSTART, WORKFLOW, ARCHITECTURE 等のドキュメントがある

## 目的
今note内で読まれやすいトピックを見つけ、SQLiteのtopicsテーブルに溜める。

## 機能
1. .envに書いたジャンル(例: "生成AI、プログラミング学習")に対して
   - GoogleトレンドAPI(pytrends)で関連キーワードの急上昇を取得
   - note内検索(https://note.com/search?q=...)をPlaywrightで叩いて
     直近のスキ数上位記事タイトル10件を取得
2. 取得したデータをClaude Codeの自分自身に投げる前提で、
   `prompts/topic_eval.md` にトピック評価用プロンプトテンプレを置く
   (需要・競合の少なさ・収益化しやすさの3軸で各5点満点採点)
3. 結果をtopicsテーブルに保存。status='pending'で。

## CLI
`note-auto research --genre "生成AI" --limit 20`

## 注意
- Playwrightはheadlessで、User-Agent設定してスクレイピング過剰にならないよう
  1リクエスト3秒間隔
- note利用規約のrobots.txt遵守
```

---

## プロンプト3：記事ドラフト生成機能

```
writer/ モジュールを実装して。

## 前提コンテキスト（Claude Codeが毎回読む用）
このプロジェクトは note記事の作成・投稿を半自動化するツール。
- 構成: src/note_auto/ 配下にresearch, writer, publisher, analytics の4モジュール
- DB: SQLite (data/note_auto.db) でtopics, drafts, posts, metrics テーブル
- CLI: typer
- 設計思想: 完全自動化ではなく半自動（note規約・Proプラン上限回避のため）
- 既に docs/ 配下にQUICKSTART, WORKFLOW, ARCHITECTURE 等のドキュメントがある
- research/ モジュールは実装済みで、topicsテーブルにデータが入っている想定

## 目的
topicsテーブルのpendingトピックから、noteに投稿できる
1500〜2500字の記事ドラフトを作る。

## 機能
1. `note-auto write --topic-id 5` で指定トピックのドラフト生成
2. 実処理はClaude Codeに投げるための詳細プロンプトを組み立てて
   クリップボードにコピー + stdoutに表示
3. ペルソナ・文体は .env の AUTHOR_PERSONA から読み込み
4. プロンプト内で以下を指示:
   - タイトル案3つ
   - 導入100字(結論先出し)
   - 見出し3〜5個の本文
   - まとめ
   - noteタグ5個
5. ユーザーが手動でClaude Codeに貼り付け→出力を `drafts/` に保存→
   `note-auto write --import drafts/xxx.md --topic-id 5` でDB登録

## 理由
API課金を避け、Claude Code Proの範囲内で回すため、
人間が仲介する半自動フローにする。
```

---

## プロンプト4：note投稿補助機能

```
publisher/ モジュールを実装して。

## 前提コンテキスト（Claude Codeが毎回読む用）
このプロジェクトは note記事の作成・投稿を半自動化するツール。
- 構成: src/note_auto/ 配下にresearch, writer, publisher, analytics の4モジュール
- DB: SQLite (data/note_auto.db) でtopics, drafts, posts, metrics テーブル
- CLI: typer
- 設計思想: 完全自動化ではなく半自動（note規約・Proプラン上限回避のため）
- 既に docs/ 配下にQUICKSTART, WORKFLOW, ARCHITECTURE 等のドキュメントがある
- research/ と writer/ モジュールは実装済みで、draftsテーブルに ready ステータスのドラフトが入っている想定

## 目的
承認済みドラフトをnoteの下書き画面に流し込む。
「投稿」ボタンは押さず、人間が最終確認してから押す。

## 機能
1. `note-auto publish --draft-id 3`
2. Playwrightでnote.comにログイン
   - メアド/パスは.envから、2FAは手動入力待ち(stdin)
   - ログインセッションは playwright_state.json に保存して使い回し
3. 新規記事作成ページを開き、タイトル・本文・タグを自動入力
4. ハッシュタグ・価格設定(有料記事の場合100円デフォルト)も反映
5. 下書き保存まで自動、公開は人間がブラウザで確認してボタン押下
6. postsテーブルに status='draft_saved' で記録

## 絶対にやらないこと
- 公開ボタンの自動クリック(note規約・アカウント保護のため)
- 1日10記事以上の連続投稿(スパム判定回避)
```

---

## 依存関係と推奨タイミング

```
プロンプト2（research）
    ↓ topicsテーブルにデータが溜まったら
プロンプト3（writer）
    ↓ draftsテーブルに ready ドラフトが溜まったら
プロンプト4（publisher）
```

各プロンプトは前のステップが完走していないと動きません。
必ず順番通りに進めてください。
