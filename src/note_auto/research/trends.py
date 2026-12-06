"""Google Trends RSS と Google Search Suggestions からキーワードを取得する。

pytrends は Google API の変更により全エンドポイントが動作しないため、
認証不要の2つのエンドポイントに切り替えている:
  - Google Trends RSS: 日本の急上昇トレンド（geo=JP）
  - Google Search Suggestions: ジャンルシードへのサジェスト
"""

import time
import xml.etree.ElementTree as ET
from urllib.parse import urlencode

import requests

_TRENDS_RSS_URL = "https://trends.google.co.jp/trending/rss"
_SUGGEST_URL = "https://suggestqueries.google.com/complete/search"
_HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
_MIN_KW_LEN = 4

_GENRE_SEEDS: dict[str, list[str]] = {
    "生成AI":          ["生成AI", "ChatGPT", "Claude AI", "Gemini", "AI画像生成"],
    "プログラミング学習": ["プログラミング 学習", "Python 入門", "プログラミング 独学", "エンジニア 転職"],
    "Claude Code活用": ["Claude Code", "AIコーディング", "Cursor AI", "GitHub Copilot"],
    "AI副業":          ["AI 副業", "ChatGPT 副業", "AIライティング", "副業 在宅"],
    "作業効率化":       ["作業効率化", "仕事 自動化", "Notion AI", "時短 ツール", "業務効率化"],
}

# ジャンルごとのマッチキーワード（RSS トレンドのジャンル判定に使用）
_GENRE_MATCH: dict[str, list[str]] = {
    "生成AI":          ["ai", "人工知能", "chatgpt", "claude", "gemini", "copilot", "gpt", "llm",
                       "画像生成", "midjourney", "stable diffusion", "openai", "perplexity"],
    "プログラミング学習": ["プログラミング", "python", "javascript", "コーディング", "エンジニア",
                       "開発", "プログラマー", "it スキル", "アプリ開発", "web開発"],
    "Claude Code活用": ["claude", "cursor", "copilot", "aiコーディング", "コード補完", "vscode", "ide"],
    "AI副業":          ["副業", "フリーランス", "在宅", "収入", "稼ぐ", "ai", "ライティング", "自動化"],
    "作業効率化":       ["効率化", "自動化", "時短", "notion", "ツール", "生産性", "タスク管理", "slack"],
}


def _fetch_rss_trends(hours: int = 48) -> list[str]:
    """Google Trends JP の RSS から急上昇キーワードを取得する。"""
    try:
        resp = requests.get(
            _TRENDS_RSS_URL,
            params={"geo": "JP", "hours": hours},
            headers=_HEADERS,
            timeout=10,
        )
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        keywords = []
        for item in root.findall(".//item"):
            el = item.find("title")
            if el is not None and el.text:
                keywords.append(el.text.strip())
        return keywords
    except Exception:
        return []


def _fetch_suggestions(seed: str) -> list[str]:
    """Google Search Suggestions からサジェストキーワードを取得する。"""
    try:
        resp = requests.get(
            _SUGGEST_URL,
            params={"client": "firefox", "hl": "ja", "gl": "JP", "q": seed},
            headers=_HEADERS,
            timeout=8,
        )
        resp.raise_for_status()
        data = resp.json()
        if len(data) >= 2 and isinstance(data[1], list):
            return [s for s in data[1] if isinstance(s, str)]
    except Exception:
        pass
    return []


def _matches_genre(keyword: str, genre: str) -> bool:
    kw_lower = keyword.lower()
    return any(w.lower() in kw_lower for w in _GENRE_MATCH.get(genre, []))


def get_trending_keywords(genre: str, limit: int = 10) -> list[str]:
    """指定ジャンルの関連キーワードを JP 向けに取得する。

    1. Google Trends RSS からジャンル関連のトレンドを抽出
    2. ジャンルシードへの Google Search Suggestions を取得
    """
    seeds = _GENRE_SEEDS.get(genre, [genre])
    seen: set[str] = set()
    result: list[str] = []

    # 1. RSS トレンドからジャンル関連キーワードを抽出
    for kw in _fetch_rss_trends():
        if kw not in seen and _matches_genre(kw, genre):
            result.append(kw)
            seen.add(kw)

    # 2. ジャンルシードのサジェストを取得
    for seed in seeds:
        if len(result) >= limit:
            break
        for kw in _fetch_suggestions(seed):
            if kw not in seen and len(kw.replace(" ", "")) >= _MIN_KW_LEN:
                result.append(kw)
                seen.add(kw)
        time.sleep(0.4)

    return result[:limit]
