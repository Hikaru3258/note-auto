# トラブルシューティング

## 1. Playwright が note のログイン画面で失敗する

**症状**: `note-auto publish` を実行するとログイン時にタイムアウトまたはエラーが出る

**原因**:
- noteのログインUIが変更された（セレクタのズレ）
- 2FAのコード入力待ちがタイムアウトしている
- 保存されたセッション（`playwright_state.json`）が期限切れ

**対処**:
```bash
# セッションファイルを削除して再ログイン
rm -f data/playwright_state.json
note-auto publish --draft-id <id>
```
2FA コードの入力プロンプトが出たら、素早く入力してください（有効期限：30秒）。
それでも失敗する場合は `publisher/publisher.py` のセレクタを最新のnote UIに合わせて更新してください。

---

## 2. pytrends が Google Trends に接続できない

**症状**: `note-auto research` 実行時に `TooManyRequestsError` または `ConnectionError`

**原因**:
- Google 側のレートリミット（短時間に多くリクエストを送った）
- VPN や Proxy 経由でブロックされている

**対処**:
```bash
# 30分〜1時間待ってから再実行
note-auto research --genre "生成AI" --limit 10  # --limit を減らす
```
毎日同じ時間に実行しないようにランダムな時間帯に分散させてください。
VPN を使っている場合は一旦オフにしてお試しください。

---

## 3. SQLite が「locked」エラーを出す

**症状**: `database is locked` エラーが出てコマンドが失敗する

**原因**:
- 別のターミナルで `sqlite3 data/note_auto.db` を開いたままになっている
- 前回のコマンドが異常終了してロックが残っている

**対処**:
```bash
# ロックしているプロセスを探す
lsof data/note_auto.db

# 該当プロセスを終了する（PIDは上記で確認）
kill <PID>
```
`sqlite3` の対話シェルを開いたままにしている場合は `.quit` で終了してください。

---

## 4. Claude Code Pro の5時間上限に当たった

**症状**: Claude Code が「Usage limit reached」と表示してプロンプトを受け付けない

**原因**:
- Claude Code Pro は5時間ごとに使用量がリセットされる仕様

**対処**:
リセット時刻（最後に使い始めてから5時間後）まで待ちます。
上限が近づいたと感じたら、長いプロンプトの投入は次のウィンドウに回してください。

目安：
- 1記事生成：5,000〜8,000トークン
- 1セッションで3〜5本生成すると上限に近づく
- 詳細は [docs/COST_ESTIMATE.md](./COST_ESTIMATE.md) を参照

---

## 5. note が下書きを自動削除した

**症状**: Playwright で下書き保存したはずなのに note 上に下書きが見当たらない

**原因**:
- noteは長期間放置した下書きを自動削除することがある（非公式情報）
- 下書き保存時にブラウザが途中でクラッシュしてセッションが切れた

**対処**:
```bash
# postsテーブルを確認してステータスを戻す
sqlite3 data/note_auto.db "UPDATE posts SET status = 'draft_saved' WHERE id = <id>;"

# drafts のステータスを ready に戻して再度 publish
sqlite3 data/note_auto.db "UPDATE drafts SET status = 'ready' WHERE id = <id>;"
note-auto publish --draft-id <id>
```
下書き送信後は1〜2日以内に公開することを習慣にしてください。

---

## 6. `note-auto` コマンドが見つからない

**症状**: `command not found: note-auto`

**原因**: 仮想環境が有効化されていない

**対処**:
```bash
source .venv/bin/activate
note-auto --help
```

---

## 7. Playwright のブラウザが起動しない

**症状**: `playwright install` 済みなのに `BrowserNotFound` エラー

**対処**:
```bash
playwright install chromium
playwright install-deps  # Linux のみ
```
