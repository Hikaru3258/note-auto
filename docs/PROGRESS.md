# 実装進捗

## プロンプト進行状況

| # | 機能 | 状態 | コミット |
|---|------|------|---------|
| 1 | スキャフォールド・ドキュメント・DBスキーマ | ✅ 完了 | d28f87e, 0dc3e83 |
| 2 | トピックリサーチ（`note-auto research`） | ✅ 完了 | — |
| 3 | 記事ドラフト生成（`note-auto write`） | ✅ 完了 | — |
| 4 | note投稿補助（`note-auto publish`） | ✅ 完了 | — |

## 全プロンプト完了 🎉

すべての機能が実装されました。日々の運用フローは [WORKFLOW.md](./WORKFLOW.md) を参照してください。

```bash
note-auto research                          # ネタ収集
note-auto write --topic-id <id>             # プロンプト生成→Claude Codeに貼る
note-auto write --import drafts/xxx.md --topic-id <id>  # ドラフト登録
note-auto publish --draft-id <id>           # note下書き画面に流し込み
```

## 既知の修正事項

| 日付 | 内容 | 対処 |
|------|------|------|
| 2026-04-25 | SQLite の DEFAULT は INSERT 時のみ動作。UPDATE 時に `updated_at` が更新されない | AFTER UPDATE トリガーを3本追加（0dc3e83） |
| 2026-04-25 | 生成記事が「〜することができます」など AI 臭い文体になる | `prompt_builder.py` に文体ルール（禁止フレーズ表・SNS 口調の指示）を追加（f88103a） |
| 2026-04-25 | タメ語がAIっぽい・記事が短い | 文体を敬語ベースに変更、文字数を3000〜4500字に拡張（見出し5〜7個） |
| 2026-04-25 | note.com エディタで `##` 見出しがプレーンテキストになる | 見出しを `keyboard.type()` で1文字ずつ入力するよう変更（f391816） |
