# note記事投稿 半自動化プロジェクト 作業メモ

> このファイルは Claude との議論をまとめたもの。
> 後から見返して作業を進めるための手引き。

---

## 1. このプロジェクトの目的と現実感

### ゴール
Claude Code Proプラン（$20/月）の範囲内で、noteへの記事投稿を半自動化して **月10,000〜15,000円** の収益を目指す。

### 先に知っておくべき現実
- note APIは公式にないので「完全自動投稿」は不可能（Playwrightでブラウザ操作、2FAあり）
- noteはAI生成の大量投稿に対しスパム判定を強める傾向。規約上も価値の低い大量投稿は凍結対象
- Claude Code Proには5時間ごとの使用量上限があるため、記事生成は1日3〜5本が現実的上限

### 最終的な運用イメージ
**完全放置 ✕ / 1日30〜60分稼働で月1.5万円 ◯**

- 朝：トピック調査を自動実行
- 昼：3〜5本のドラフト生成
- 夜：下書き保存 → 人間が最終確認して公開ボタン

3ヶ月継続前提で、無料記事でフォロワー獲得しつつ、有料記事（100〜300円）やマガジン（月額500円）で収益化する設計。

---

## 2. システム設計の概要

### なぜ「半自動」なのか
1. **note規約対策**：完全自動投稿はアカウント凍結リスク
2. **コスト対策**：Claude Code Pro定額の範囲に収めるため、記事生成は都度Claude Codeに手動で投げる
3. **品質対策**：公開前に人間がチェックすることで質を担保

### アーキテクチャ

```
[Google Trends API] ──┐
                      ├──→ [SQLite topics] ──→ [Claude Codeに投げるプロンプト生成]
[note内検索(Playwright)]─┘                          ↓
                                              (手動で記事生成)
                                                    ↓
                                          [drafts/ にMarkdown保存]
                                                    ↓
                                          [Playwrightでnote下書き画面に入力]
                                                    ↓
                                          (人間が公開ボタンをクリック)
                                                    ↓
                                          [posts + metrics に記録]
```

### データフロー（ステータス遷移）
- `topics`: pending → selected → archived
- `drafts`: drafting → ready → imported
- `posts`: draft_saved → published → measured

---

## 3. 作業の進め方（全体フロー）

```
Step 0. 環境準備
  ↓
Step 1. プロンプト1（拡張版）を投げて基盤 + ドキュメント一式を作る
  ↓
  （動作確認、数日空けてもOK）
  ↓
Step 2. プロンプト2を投げてトピックリサーチ機能実装
  ↓
Step 3. プロンプト3を投げて記事ドラフト生成機能実装
  ↓
Step 4. プロンプト4を投げてnote投稿補助機能実装
  ↓
Step 5. 運用開始（docs/WORKFLOW.mdを見ながら）
```

**重要**：一度に全部投げない。1日1プロンプトくらいのペースで進める。理由は ① 使用量上限対策 ② 壊れた時のデバッグしやすさ。

---

## 4. 事前準備

### 環境
- Mac mini M4（常時稼働向き、推奨）または Windowsラップトップ
- Python 3.11+
- Claude Code（ターミナルで `claude` コマンド）

### アカウント
- noteアカウント（**自動投稿ツール用の別アカウント推奨**。メインアカウントでやらない）
- note側で2段階認証設定

### 作業フォルダ作成
```bash
mkdir ~/note-auto
cd ~/note-auto
claude
```

---

## 5. Claude Codeに投げるプロンプト集

### プロンプト1：基盤 + ドキュメント一式（最初に投げる）

```
note記事作成・投稿の半自動化ツールを作りたい。
まずプロジェクトの骨格とドキュメント一式を作って。

【フェーズA】プロジェクト構成

言語: Python 3.11+、uvで依存管理
構成: src/note_auto/ 配下にモジュール化
  - research/   : トピック・キーワード調査
  - writer/     : 記事ドラフト生成
  - publisher/  : note投稿補助(Playwright)
  - analytics/  : 投稿履歴と反応の記録
- データ保存: SQLite (data/note_auto.db)
  - topics, drafts, posts, metrics の4テーブル
- 設定: .env で管理(ジャンル、ペルソナ、投稿頻度など)
- CLI: typerで `note-auto research` `note-auto write` `note-auto publish` のサブコマンド

作成内容：
- ディレクトリ構成
- pyproject.toml（依存パッケージリスト：pytrends, playwright, sqlite3, typer, python-dotenv）
- 空のモジュールファイル（__init__.py, cli.py, models.py等）
- SQLiteスキーマ定義（migrations/001_init.sql）
- .env.example
- コードは骨だけ、実装はしない

【フェーズB】ドキュメント一式

以下のMarkdownファイルも同時に作成して：

1. docs/QUICKSTART.md
   - このプロジェクトが何か（1段落）
   - 前提条件（Python 3.11+、noteアカウント、最低ネット環境）
   - 初期セットアップ（仮想環境作成、依存インストール、.env設定）
   - 最初のコマンド（`uv pip install -e .` 程度）

2. docs/PROMPTS.md
   - 「このプロジェクトは4つの段階で機能を追加していく」という説明
   - 以下の4つのプロンプトをそのまま記載：
     * プロンプト2（トピックリサーチ機能）
     * プロンプト3（記事ドラフト生成機能）
     * プロンプト4（note投稿補助機能）
     * 各プロンプト間の依存関係と推奨タイミング
   - 「各プロンプトを送る前に確認すること」セクション

3. docs/WORKFLOW.md
   - 実際の日々の流れ（朝・昼・夜で何をするか）
   - 各コマンドの実行例
     * `note-auto research --genre "生成AI" --limit 20`
     * `note-auto write --topic-id 5`
     * `note-auto publish --draft-id 3`
   - 1週間ペースの例（月1〜3本投稿目標）
   - 月ベースの実績追跡（投稿本数、収入見込み、フォロワー数）

4. docs/TROUBLESHOOTING.md
   - よくある失敗と対処法（最低5個）
     例：
     * Playwrightがnoteのログイン画面で失敗する
     * pytrendsがGoogle Trendsに接続できない
     * SQLiteが「locked」エラー
     * Claude Code Proの5時間上限に当たった
     * noteが下書きを自動削除した
   - 各問題の原因と解決ステップ

5. docs/COST_ESTIMATE.md
   - Claude Code Pro $20/月で何ができるか
   - 1記事生成に必要なトークン数（実測値5000〜8000tokens）
   - Claude Code Proの制限は「5時間ごとの使用量」であることを明記
   - 1日3〜5本が現実的上限
   - 月間最大投稿数の目安（60〜100本）
   - 理想的な投資対効果（目安：月5時間稼働で月10000〜15000円収入）

6. docs/ARCHITECTURE.md
   - システム図（テキストベース、ASCIIアート）
     Google Trends API → SQLite topics
     ↓
     Claude Code (手動プロンプト) → ドラフト
     ↓
     Playwright → note画面 → (手動公開)
   - 各モジュール間のデータフロー
   - ステータス遷移表：
     * topics: pending → selected → archived
     * drafts: drafting → ready → imported
     * posts: draft_saved → published → measured
   - 各ステータスから前の段階に戻す方法
   - なぜ「完全自動」ではなく「半自動」設計なのか（note規約、トークン節約の理由）

7. README.md
   - 1行説明：「noteの記事作成・投稿を効率化する半自動ツール」
   - 特徴（箇条書き）
   - プロジェクト構成の図
   - クイックスタートへのリンク
   - ライセンス（MIT推奨）

【フェーズC】docs/PROMPTS.md の各プロンプト冒頭に含める前提ブロック

docs/PROMPTS.md の各プロンプト（2・3・4）の冒頭に、
以下の「前提コンテキスト」ブロックを必ず含めて：

---
## 前提コンテキスト（Claude Codeが毎回読む用）
このプロジェクトは note記事の作成・投稿を半自動化するツール。
- 構成: src/note_auto/ 配下にresearch, writer, publisher, analytics の4モジュール
- DB: SQLite (data/note_auto.db) でtopics, drafts, posts, metrics テーブル
- CLI: typer
- 設計思想: 完全自動化ではなく半自動（note規約・Proプラン上限回避のため）
- 既に docs/ 配下にQUICKSTART, WORKFLOW, ARCHITECTURE 等のドキュメントがある
---

【フェーズD】docs/WORKFLOW.md の末尾に撤退基準セクション追加

- 2ヶ月目末の判断基準（フォロワー数、記事のスキ数平均）
- 3ヶ月目末の判断基準（累計収益、継続の損益分岐）
- ジャンル変更の目安
- 完全撤退の目安

【その他の要件】
- docs/ フォルダ以下にドキュメントを全て入れて
- マークダウンは GitHub Flavored Markdown で記述
- コード例は全てコードブロック（```python 等）で
- 内部リンクは相対パス（./WORKFLOW.md など）で張る
- docs/images/ フォルダも作っておく（将来的なASCIIアート図や参考画像用）

コードは一切書かない。
フォルダ、ファイル、テンプレート、スキーマだけで。
```

**このプロンプトの役割**：
家で言う基礎工事。フォルダ・ファイル・DB設計・ドキュメントの箱を全部作る。
これが終われば、docs/PROMPTS.md の中に次に投げるプロンプト2〜4が全部入っているので、記憶や履歴に頼らず作業を進められる。

---

### プロンプト2：トピックリサーチ機能

```
research/ モジュールを実装して。

## 前提コンテキスト
このプロジェクトは note記事の作成・投稿を半自動化するツール。
- 構成: src/note_auto/ 配下にresearch, writer, publisher, analytics の4モジュール
- DB: SQLite (data/note_auto.db) でtopics, drafts, posts, metrics テーブル
- CLI: typer
- 設計思想: 完全自動化ではなく半自動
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

**役割**：ネタ帳を作る機能。noteで今読まれてるテーマを自動収集してDBに溜める。

---

### プロンプト3：記事ドラフト生成

```
writer/ モジュールを実装して。

## 前提コンテキスト
このプロジェクトは note記事の作成・投稿を半自動化するツール。
- 構成: src/note_auto/ 配下にresearch, writer, publisher, analytics の4モジュール
- DB: SQLite (data/note_auto.db) でtopics, drafts, posts, metrics テーブル
- CLI: typer
- 設計思想: 完全自動化ではなく半自動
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

**役割**：記事を書く機能。ただし本文生成そのものはClaude Code（人間が別セッションに貼る）に任せて、$20プランを有効活用。

---

### プロンプト4：note投稿補助

```
publisher/ モジュールを実装して。

## 前提コンテキスト
このプロジェクトは note記事の作成・投稿を半自動化するツール。
- 構成: src/note_auto/ 配下にresearch, writer, publisher, analytics の4モジュール
- DB: SQLite (data/note_auto.db) でtopics, drafts, posts, metrics テーブル
- CLI: typer
- 設計思想: 完全自動化ではなく半自動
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

**役割**：書いた記事をnote下書き画面に流し込む機能。公開ボタンだけ手動。

---

## 6. 各プロンプトを投げる前のチェックリスト

### プロンプト1を投げる前
- [ ] `~/note-auto` フォルダ作成済み
- [ ] そのフォルダで `claude` コマンド起動済み
- [ ] 他の重たい処理が動いていない（Proプランの使用量節約）

### プロンプト2を投げる前
- [ ] プロンプト1が完走してディレクトリ構成ができている
- [ ] `uv pip install -e .` で依存インストール済み
- [ ] `.env` にジャンル記入済み

### プロンプト3を投げる前
- [ ] プロンプト2が完走して `note-auto research` が動く
- [ ] topicsテーブルに最低10件データが入っている
- [ ] `.env` に `AUTHOR_PERSONA` を書いた（例：「情報系大学生、翻訳もやってる、実体験ベースで書く」）

### プロンプト4を投げる前
- [ ] プロンプト3が完走して `note-auto write` が動く
- [ ] note専用アカウント作成済み + 2FA設定済み
- [ ] `.env` にnoteログイン情報記入済み

---

## 7. 実装完了後の日々の運用

### 1日のフロー
| 時間帯 | コマンド | 所要時間 |
|---|---|---|
| 朝 | `note-auto research --genre "生成AI" --limit 20` | 5分 |
| 昼 | `note-auto write --topic-id <id>` → Claude Codeに貼り付け → `--import` | 20〜30分/本 |
| 夜 | `note-auto publish --draft-id <id>` → ブラウザ最終確認 → 公開 | 10分/本 |

### 1週間ペースの目安
- 無料記事：週2〜3本（フォロワー獲得目的）
- 有料記事：週1〜2本（100〜300円、マガジン購読誘導）

### 月間目標
- 投稿本数：10〜15本
- 有料記事購入者：月5〜10人
- 収益：10,000〜15,000円

---

## 8. 撤退・方向転換の基準

### 2ヶ月目末
- フォロワー50人未満 → **ジャンル変更検討**
- 記事のスキ平均5未満 → **文体・テーマ見直し**

### 3ヶ月目末
- 累計収益3,000円未満 → **戦略変更 or 撤退**
- 稼働時間 > 想定収益の時給換算 → **自動化部分を見直し**

### 完全撤退の目安
- 6ヶ月継続して月5,000円に届かない
- noteアカウントが凍結された
- 本業（学業・他の収益活動）に支障が出始めた

---

## 9. 将来の拡張アイデア（優先度低）

実装が一通り終わって安定運用できてから考える。

- `analytics/` モジュール：note記事のスキ数・ビュー数を定期取得して収益パターン分析
- X（旧Twitter）連携：公開した記事を自動でXに告知（これもAPI or Playwright）
- マガジン自動構成：溜まった記事をテーマ別にマガジン化
- 複数ジャンル並行運用：サブアカウントでテストマーケ

---

## 10. よく使うコマンドチートシート（実装後用）

```bash
# 環境起動
cd ~/note-auto
source .venv/bin/activate

# リサーチ
note-auto research --genre "生成AI" --limit 20

# トピック一覧確認
note-auto topics list --status pending

# ドラフト生成用プロンプト取得
note-auto write --topic-id 5

# 書いたドラフトを取り込み
note-auto write --import drafts/ai-tools.md --topic-id 5

# note下書き画面に反映
note-auto publish --draft-id 3

# 投稿履歴確認
note-auto posts list
```

---

## メモ

- 一気に進めず、1ステップ終わるたびに `git commit` しておくと事故った時に戻せる
- Claude Code Proの5時間上限が近づいたら、翌ウィンドウまで待つ
- note側の仕様変更でPlaywrightが壊れるのは前提。半年に1回はメンテする覚悟
- 「稼ぐ」より先に「続ける仕組み」を作る。続かないと結局ゼロ円
