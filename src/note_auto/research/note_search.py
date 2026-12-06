"""Playwright で note.com 検索結果から記事タイトルを取得する。"""

import asyncio

from playwright.async_api import async_playwright

_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


async def _fetch_titles(page, url: str, limit: int, interval: int) -> list[str]:
    """指定 URL から記事タイトルを取得する。"""
    titles: list[str] = []
    await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
    await asyncio.sleep(interval)

    elements = await page.query_selector_all("h3")
    for el in elements:
        text = (await el.inner_text()).strip()
        text = text.split("#")[0].strip()
        if 5 <= len(text) <= 80:
            titles.append(text)
        if len(titles) >= limit:
            break
    return titles


async def _scrape(keyword: str, limit: int, interval: int) -> list[str]:
    # 人気順と新着順を半分ずつ取得して毎日新鮮なネタを確保する
    half = max(limit // 2, 3)
    url_like = f"https://note.com/search?q={keyword}&context=note&order=like"
    url_new  = f"https://note.com/search?q={keyword}&context=note&order=new"

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(user_agent=_USER_AGENT)
        page = await context.new_page()

        like_titles = await _fetch_titles(page, url_like, half, interval)
        new_titles  = await _fetch_titles(page, url_new,  half, interval)

        await browser.close()

    # 重複を除きながらマージ（人気順優先）
    seen: set[str] = set()
    merged: list[str] = []
    for t in like_titles + new_titles:
        if t not in seen:
            seen.add(t)
            merged.append(t)
    return merged[:limit]


def search_note(keyword: str, limit: int = 10, interval: int = 3) -> list[str]:
    """note.com でキーワード検索し、人気順＋新着順の記事タイトルを返す。"""
    return asyncio.run(_scrape(keyword, limit, interval))
