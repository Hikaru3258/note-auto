# 日々の運用フロー

## 1日のフロー（全体で30〜60分）

| 時間帯 | 作業 | コマンド | 目安時間 |
|---|---|---|---|
| 朝 | トピック収集 | `note-auto research --genre "生成AI" --limit 20` | 5分 |
| 昼 | ドラフト生成 | `note-auto write --topic-id <id>` → Claude Codeに貼り付け → `--import` | 20〜30分/本 |
| 夜 | 下書き送信 + 公開確認 | `note-auto publish --draft-id <id>` → ブラウザで確認 → 公開ボタン | 10分/本 |

### 朝：トピックリサーチ

```bash
# ジャンルを指定してトピックを収集
note-auto research --genre "生成AI" --limit 20

# 収集したトピックを確認
note-auto topics list --status pending
```

出力例：
```
ID  KEYWORD              SOURCE          SCORE  STATUS
5   Claude 使い方 2024   google_trends   12/15  pending
6   Cursor vs Copilot    note_search     10/15  pending
```

### 昼：記事ドラフト生成

```bash
# トピックID 5 のドラフト生成プロンプトをクリップボードにコピー
note-auto write --topic-id 5
```

→ ターミナルにプロンプトが表示され、クリップボードにもコピーされます  
→ Claude Code（別セッション）に貼り付けて記事を生成してもらう  
→ 出力を `drafts/` フォルダに保存（例: `drafts/claude-2024.md`）  

```bash
# 生成した記事をDBに取り込む
note-auto write --import drafts/claude-2024.md --topic-id 5
```

### 夜：note下書きへ送信 → 公開

```bash
# 下書き一覧を確認
note-auto posts list

# ドラフトID 3 をnote下書き画面に流し込む
note-auto publish --draft-id 3
```

→ Playwright がブラウザを開いてタイトル・本文・タグを自動入力  
→ 下書き保存まで自動  
→ ブラウザを確認し、問題なければ「公開する」ボタンをクリック（手動）  

---

## 1週間ペースの目安

| 曜日 | 作業内容 |
|---|---|
| 月 | リサーチ（週のネタ収集） + 無料記事1本生成 |
| 水 | 無料記事1本生成 + 月曜分を公開 |
| 金 | 有料記事1本生成 + 水曜分を公開 |
| 日 | 金曜分を公開 + 翌週分リサーチ |

- **無料記事**：週2〜3本（フォロワー獲得・SEO目的）
- **有料記事**：週1〜2本（100〜300円、マガジン購読誘導）

---

## 月間目標と実績追跡

| 指標 | 目標 | 実績（手動で記入）|
|---|---|---|
| 投稿本数 | 10〜15本 | |
| 有料記事購入者 | 月5〜10人 | |
| フォロワー増加数 | +30〜50人 | |
| 収益 | 10,000〜15,000円 | |

---

## よく使うコマンドチートシート

```bash
# 環境起動
cd ~/note-auto
source .venv/bin/activate

# リサーチ
note-auto research --genre "生成AI" --limit 20

# トピック一覧
note-auto topics list --status pending

# ドラフト生成用プロンプト取得
note-auto write --topic-id 5

# 書いたドラフトをDBに取り込み
note-auto write --import drafts/ai-tools.md --topic-id 5

# note下書き画面に反映
note-auto publish --draft-id 3

# 投稿履歴確認
note-auto posts list
```

---

## 撤退・方向転換の基準

### 2ヶ月目末の判断

| 指標 | 基準値 | アクション |
|---|---|---|
| フォロワー数 | 50人未満 | ジャンル変更を検討 |
| 記事のスキ数平均 | 5未満 | 文体・テーマを見直す |

### 3ヶ月目末の判断

| 指標 | 基準値 | アクション |
|---|---|---|
| 累計収益 | 3,000円未満 | 戦略変更 or 撤退 |
| 実稼働時間の時給換算 | 想定収益を下回る | 自動化部分を見直す |

### ジャンル変更の目安

- 3本連続でスキ数が5未満
- 競合が強すぎて検索上位に入れない（2ヶ月試して無効）
- Googleトレンドでジャンル自体の検索量が明らかに低下

### 完全撤退の目安

- 6ヶ月継続して月5,000円に届かない
- noteアカウントが凍結された
- 本業（学業・他の収益活動）に支障が出始めた
- 継続するモチベーションが完全に失われた
