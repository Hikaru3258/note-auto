"""Claude Code に渡す記事生成プロンプトを組み立てる。"""

from ..models import Topic

_TEMPLATE = """\
## 著者
{persona}

## テーマ
ジャンル: {genre} / キーワード: {keyword}

{note_titles_section}

## 事前作業
「{keyword}」でWeb検索し、最新の数字・事例・読者の疑問を把握してから書くこと。

## 出力フォーマット（厳守・変更禁止）

```markdown
# タイトル

**タグ:** タグ1,タグ2,タグ3,タグ4,タグ5
**価格:** 0

---

本文

---x-post---
X投稿文
```

## 記事の要件
- 導入150字→見出し（## ）5〜7個（各400〜600字）→まとめ400字
- 全体3000〜4500字。noteタグは日本語5個
- X投稿文: ハッシュタグ（3個・約40字）とURL（23字）が自動で付くため、本文は1行60字以内に収める。刺さるポイント1行のみ・末尾「続きはnoteで→ [noteのURL]」・絵文字なし
- 有料にする場合は価格欄を100〜500の整数に変更

## ファクトチェック・ハルシネーション防止
- 数字・統計・調査結果・日付・バージョン番号は事前作業のWeb検索で確認できたものだけ使う
- 確認できない数字や出典不明の引用は書かない。確度が低い情報は「〜と言われています」「〜が指摘されています」のように断定を避けたトーンで書く
- 実在しないサービス名・製品名・人物の発言・論文を作らない
- 公式発表や一次情報と異なる可能性がある場合は「公式サイトで最新情報をご確認ください」と一言添える

## 文体
自然な敬語で書く。AI臭い表現は禁止（「〜することができます」→「〜できます」/「〜ではないでしょうか」→「〜だと思います」/「非常に」→「とても・かなり」）。短文と中文を交互に。体言止め積極活用。絵文字なし。専門用語は一言補足。読者層は「AIが自分に関係ないと思っていた20〜30代」。

## 出力手順（厳守）
1. タイトル案3つをリスト形式で提示（```markdownブロックの外に書く）
2. 採用タイトルを「**採用:** 〇〇」形式で明記（同じくブロック外）
3. 採用タイトルを使った記事を```markdownブロックの中に出力する
   - ブロック内には # タイトル行から始まり ---x-post--- のX投稿文で終わる内容だけを書く
   - タイトル案・採用行・その他の説明はブロック内に一切含めない
"""


def _build_note_titles_section(note_titles: list[str]) -> str:
    if not note_titles:
        return ""
    lines = "\n".join(f"- {t}" for t in note_titles)
    return f"## 競合タイトル参考（被りNG・独自角度で差別化）\n{lines}"


def build_prompt(
    topic: Topic,
    persona: str,
    note_titles: list[str] | None = None,
) -> str:
    return _TEMPLATE.format(
        persona=persona,
        genre=topic.genre,
        keyword=topic.keyword,
        source=topic.source,
        note_titles_section=_build_note_titles_section(note_titles or []),
    )
