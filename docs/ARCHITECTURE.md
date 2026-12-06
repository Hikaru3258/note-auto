# アーキテクチャ

## システム図

```
[Google Trends API]  ──┐
                        ├──→ [SQLite: topics] ──→ [Claude Code向けプロンプト生成]
[note内検索(Playwright)]─┘                                    │
                                                              │ (人間がClaude Codeに貼り付け)
                                                              ↓
                                                    [drafts/ にMarkdown保存]
                                                              │
                                                              │ note-auto write --import
                                                              ↓
                                                    [SQLite: drafts]
                                                              │
                                                              │ note-auto publish
                                                              ↓
                                              [Playwright → note下書き画面に入力]
                                                              │
                                                              │ (人間が公開ボタンをクリック)
                                                              ↓
                                                    [SQLite: posts + metrics]
```

## モジュール構成

```
src/note_auto/
├── cli.py              # typer CLIエントリーポイント
├── models.py           # データクラス定義（Topic, Draft, Post, Metric）
├── research/           # トピック収集
│   └── researcher.py   # pytrends + Playwright でnote内検索
├── writer/             # ドラフト生成
│   └── writer.py       # Claude Code向けプロンプト組み立て
├── publisher/          # note投稿補助
│   └── publisher.py    # Playwright でログイン・下書き保存
└── analytics/          # 将来拡張用
    └── analytics.py    # スキ数・ビュー・収益の記録
```

## データフロー

### topics テーブル

```
[research コマンド実行]
        ↓
    status = 'pending'     ← 収集直後
        ↓ (Claude Codeがスコア評価)
    status = 'selected'    ← 記事化確定
        ↓ (使い終わったら)
    status = 'archived'    ← アーカイブ
```

前の状態に戻す：
```sql
UPDATE topics SET status = 'pending' WHERE id = 5;
```

### drafts テーブル

```
[write コマンドで生成プロンプト取得]
        ↓
    status = 'drafting'    ← プロンプト発行済み
        ↓ (--import でMarkdown取り込み)
    status = 'ready'       ← 人間確認済み
        ↓ (publish コマンド実行後)
    status = 'imported'    ← note下書きに送信済み
```

前の状態に戻す：
```sql
UPDATE drafts SET status = 'ready' WHERE id = 3;
```

### posts テーブル

```
[publish コマンド実行]
        ↓
    status = 'draft_saved'  ← note下書き保存済み
        ↓ (人間が公開ボタンを押す)
    status = 'published'    ← 公開済み
        ↓ (metrics 取得後)
    status = 'measured'     ← 効果測定済み
```

前の状態に戻す：
```sql
UPDATE posts SET status = 'draft_saved' WHERE id = 1;
```

## なぜ「完全自動」ではなく「半自動」なのか

### 理由1: note利用規約

note は自動投稿ツールによる大量投稿をスパムと見なし、アカウント凍結の対象とします。
人間が公開ボタンを押すことで、最終的な意思決定を人間が担う設計にしています。

### 理由2: Claude Code Proのコスト

Claude Code Pro（$20/月）はAPIではなくUIベースの定額プランです。
記事生成を自動化してAPIを叩くと別途費用が発生するため、
**Claude Codeのセッションに人間がプロンプトを貼り付ける** 形で定額内に収めます。

### 理由3: 品質担保

公開前に人間がドラフトを確認することで、誤情報や質の低い記事の流出を防ぎます。
