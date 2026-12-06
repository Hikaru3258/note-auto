# note-auto マニュアル

noteの記事作成・投稿を半自動化するCLIツールです。  
毎朝のネタ収集は自動。記事を書いて投稿するまで、コマンド数本で完結します。

---

## 全体の流れ

```
【毎朝5時・自動】          【あなたが操作】
ネタ収集         ネタ選ぶ → 記事生成 → 画像生成 → 投稿
(research)       (write)            (ChatGPT)   (publish)
    ↓                ↓                               ↓
topicsテーブル   draftsテーブル                  postsテーブル
（候補一覧）     （記事ストック）                （投稿記録）
```

- **`research`** — Google Trends とnote検索でネタを自動収集
- **`write`** — 選んだネタから記事生成プロンプトを作る。プロンプトをClaudeに貼って記事を作成し、完成したらインポートまで一気に行う
- **ChatGPT Image 2.0** — `write` 完了後に表示される画像プロンプトをChatGPTに貼り付けてサムネイルを生成、noteに直接アップロード
- **`publish`** — 完成した記事をnoteの下書き画面に自動入力する（公開ボタンは自分で押す）

---

## コマンドリファレンス

> ターミナルでは常にプロジェクトディレクトリにいる前提です。
> ```bash
> cd ~/ai/claude/note-auto
> ```

---

### `note-auto research` — ネタを収集する

```bash
# .envのGENRESに書いた全ジャンルを一括収集（通常はこれ）
note-auto research

# ジャンルを指定して収集
note-auto research --genre "生成AI"

# 1ジャンルあたりの収集上限を変える（デフォルト20件）
note-auto research --genre "副業" --limit 10
```

Google Trends の急上昇キーワードとnoteの検索結果（スキ数上位）を取得して `topics` テーブルに保存します。重複は自動でスキップ。所要時間は全ジャンルで約1〜2分です。

---

### `note-auto write` — 記事を作る

#### ① プロンプト生成モード

```bash
note-auto write --topic-id 5
```

指定したネタをもとに記事生成プロンプトを作り、クリップボードにコピーします。  
プロンプトをClaudeに貼り付けて記事を生成し、`drafts/` に保存してください。  
保存したら Enter を押し、ファイルパスを入力するとインポートと画像プロンプト生成まで自動で行います。

> パスを間違えた場合は「もう一度入力してください」と表示され、再入力できます。

**生成される記事のスタイル:**
- 敬語ベース。ただしAI臭い敬語（「〜することができます」等）は禁止
- 実体験の語り口（「実際にやってみたところ〜」「筆者の場合は〜」）
- 短文と中文を交互に使ったリズムある文章
- 文字数: 3000〜4500字（見出し5〜7個）

スタイルを変えたい場合は `AUTHOR_PERSONA`（`.env`）か、`src/note_auto/writer/prompt_builder.py` の文体ルールセクションを編集してください。

**サムネイル画像について:**  
インポート後、ChatGPT Image 2.0 用の画像プロンプトが表示・クリップボードにコピーされます。  
ChatGPT でそのまま画像を生成し、`draft_{id}_thumbnail` という名前で保存してください。  
生成した画像は note のヘッダー画像として直接アップロードするだけで完成です。

#### ② インポートモード

```bash
note-auto write --import drafts/ai-article.md --topic-id 5
```

Markdownファイルを `drafts` テーブルに直接登録します（プロンプト生成はスキップ）。

**ファイルの形式:**
```markdown
# 記事タイトル

**タグ:** タグ1,タグ2,タグ3
**価格:** 0

---

本文...
```

> `**価格:** 0` は無料記事。有料にする場合は `100` 〜 `500` の数字に変えてください。

---

### `note-auto publish` — noteに下書きとして送る

```bash
note-auto publish --draft-id 1
```

1. Chromeが起動してnoteにログイン
2. 新規記事作成ページを開いてタイトル・本文・タグを自動入力
3. 「Enter を押してください」→ ブラウザで内容確認・ヘッダー画像のアップロードを行う
4. noteの「公開する」ボタンを自分で押す

> **公開ボタンは自動で押しません。** 誤投稿・アカウント凍結リスクを防ぐため、最終確認は必ず人間が行います。

**1日の上限:** `.env` の `MAX_DAILY_POSTS`（デフォルト3件）を超えるとエラーになります。

---

## 毎日の操作手順

### 朝（5分）— ネタ確認

```bash
sqlite3 data/note_auto.db \
  "SELECT id, genre, keyword FROM topics WHERE status='pending' ORDER BY id DESC LIMIT 50;"
```

### 昼（20〜30分）— 記事作成

```bash
# 1. ネタを指定してプロンプト生成
note-auto write --topic-id <id>

# → プロンプトをClaudeに貼り付けて記事を生成、drafts/ に保存 → Enter

# → ファイルパスを入力（間違えたら再入力できる）→ インポート・画像プロンプトが自動表示

# 2. 画像プロンプトをChatGPT Image 2.0 に貼り付けてサムネイルを生成
#    draft_<id>_thumbnail という名前で保存しておく
```

### 夕方（10分）— 投稿

```bash
# 準備済みドラフトを確認
sqlite3 data/note_auto.db \
  "SELECT id, title, status FROM drafts WHERE status='ready';"

# noteに下書き送信
note-auto publish --draft-id <id>
# → Chrome が開く → 内容確認 → ヘッダー画像をアップロード → 公開ボタンを押す
```

---

## 自動ネタ収集の管理

毎朝5時に自動でネタ収集が走ります。

```bash
# 実行ログを確認（直近10行）
tail -10 data/research.log

# 手動で今すぐ実行
launchctl start com.note-auto.research

# 自動実行を一時停止
launchctl unload ~/Library/LaunchAgents/com.note-auto.research.plist

# 自動実行を再開
launchctl load ~/Library/LaunchAgents/com.note-auto.research.plist
```

> Macがスリープ中の5時は実行されません。その日は `note-auto research` を手動で実行してください。

---

## データの確認方法

```bash
# 収集したネタ一覧（pending = まだ記事にしていない）
sqlite3 data/note_auto.db \
  "SELECT id, genre, keyword, source FROM topics WHERE status='pending' ORDER BY id DESC;"

# 作成済みドラフト一覧
sqlite3 data/note_auto.db \
  "SELECT id, title, price, status FROM drafts ORDER BY id DESC;"

# 投稿履歴
sqlite3 data/note_auto.db \
  "SELECT id, draft_id, status, created_at FROM posts ORDER BY id DESC;"
```

**status の意味:**

| テーブル | status | 意味 |
|---------|--------|------|
| topics | `pending` | 記事にしていない（候補） |
| topics | `selected` | 記事化済み |
| topics | `archived` | 不採用 |
| drafts | `ready` | 投稿待ち |
| drafts | `imported` | noteに送信済み |
| posts | `draft_saved` | note下書き保存済み |
| posts | `published` | 公開済み（手動更新） |

---

## 設定の変更

`.env` ファイルを編集します。

| 設定項目 | 意味 |
|---------|------|
| `GENRES` | 収集するジャンル（カンマ区切り）例: `"生成AI,副業"` |
| `AUTHOR_PERSONA` | 記事を書くキャラクター設定 |
| `NOTE_EMAIL` / `NOTE_PASSWORD` | noteのログイン情報 |
| `NOTE_USERNAME` | noteのユーザー名（@以降）。X投稿の公開URLに使用 |
| `MAX_DAILY_POSTS` | 1日の最大投稿件数（デフォルト3） |
| `REQUEST_INTERVAL` | スクレイピングの待機秒数 |

---

## X（旧Twitter）への自動投稿

note公開後、「Xに投稿しますか？」と聞かれ、Y を押すと自動投稿されます。APIキーが未設定の場合はスキップされます。

**X投稿文:** `write` で生成されるプロンプトにX投稿文（280字以内）の生成指示が含まれており、Claudeが記事と一緒に自動生成します。

**ハッシュタグ:** 記事のタグ（先頭3個）が `#タグ` の形式で**投稿文の先頭に**自動付与されます。

### APIキーの設定

1. [https://developer.x.com](https://developer.x.com) でアプリを作成（権限は「Read and Write」）
2. Keys and Tokens から4つのキーをコピーして `.env` に貼り付け：

```
X_API_KEY=...
X_API_SECRET=...
X_ACCESS_TOKEN=...
X_ACCESS_TOKEN_SECRET=...
NOTE_USERNAME=あなたのnoteユーザー名
```

---

## よくあるトラブル

### ネタが0件しか取れない

Google Trends の制限に引っかかっています。5〜10分待ってから再実行してください。

### noteへのログインに失敗する

セッションが古くなっている可能性があります。

```bash
rm data/playwright_state.json
note-auto publish --draft-id <id>
```

### `note-auto: command not found`

仮想環境が有効になっていません。

```bash
source .venv/bin/activate
```

### 下書き画面にタイトル・本文が入らない

noteのUI変更でセレクターがズレた可能性があります。  
Claude Codeに「`src/note_auto/publisher/note_writer.py` のセレクターを修正して」と伝えてください。

### 「タイトル行が見つかりません」エラー

Markdownの先頭が `# タイトル` になっているか確認してください（`#` の後にスペースが必要）。
