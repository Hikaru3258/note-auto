# note-auto

noteの記事作成・投稿を効率化する半自動ツール

## 特徴

- **トピック収集**: Google Trends + note内検索で今読まれやすいネタを自動収集
- **ドラフト生成**: Claude Code向けプロンプトを自動組み立て。記事生成は定額プランの範囲内
- **投稿補助**: Playwright でnote下書き画面にタイトル・本文・タグを自動入力
- **半自動設計**: 公開ボタンは人間が押す。アカウント凍結リスクを最小化
- **SQLite管理**: topics / drafts / posts / metrics の4テーブルで進捗を一元管理

## プロジェクト構成

```
note-auto/
├── src/note_auto/
│   ├── cli.py              # CLIエントリーポイント
│   ├── models.py           # データモデル
│   ├── research/           # トピック収集（プロンプト2で実装）
│   ├── writer/             # ドラフト生成（プロンプト3で実装）
│   ├── publisher/          # note投稿補助（プロンプト4で実装）
│   └── analytics/          # 効果測定（将来拡張）
├── data/                   # SQLiteデータベース
├── drafts/                 # 生成した記事ドラフト（Markdown）
├── migrations/             # DBスキーマ
├── prompts/                # Claude Code向けプロンプトテンプレート
├── docs/                   # ドキュメント
└── .env.example
```

## クイックスタート

→ [docs/QUICKSTART.md](./docs/QUICKSTART.md)

## 日々の運用フロー

→ [docs/WORKFLOW.md](./docs/WORKFLOW.md)

## アーキテクチャ

→ [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)

## 機能追加の手順（プロンプト集）

→ [docs/PROMPTS.md](./docs/PROMPTS.md)

## トラブルシューティング

→ [docs/TROUBLESHOOTING.md](./docs/TROUBLESHOOTING.md)

## コスト見積もり

→ [docs/COST_ESTIMATE.md](./docs/COST_ESTIMATE.md)

## 実装進捗

→ [docs/PROGRESS.md](./docs/PROGRESS.md)

## ライセンス

MIT
