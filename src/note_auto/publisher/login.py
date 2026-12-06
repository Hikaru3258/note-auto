"""note.com へのログインとセッション管理。"""

import asyncio
import json
import sys
from pathlib import Path

from playwright.async_api import BrowserContext, Page


async def ensure_login(
    context: BrowserContext,
    page: Page,
    email: str,
    password: str,
    state_path: Path,
) -> None:
    """
    保存済みセッションで試みる。無効なら新規ログインしてセッションを保存する。
    2FA が要求された場合は stdin でコード入力を待つ。
    """
    if state_path.exists() and await _is_session_valid(page):
        return

    await _login_fresh(page, email, password)
    await _save_session(context, state_path)


async def _is_session_valid(page: Page) -> bool:
    """ホームにアクセスしてログイン済みかチェックする。"""
    try:
        await page.goto("https://note.com/", wait_until="domcontentloaded", timeout=15_000)
        await asyncio.sleep(1)
        # ログインしていれば URL が /login にリダイレクトされない
        return "login" not in page.url
    except Exception:
        return False


_EMAIL_SEL = (
    'input[type="email"], input[name="email"], '
    'input[autocomplete="email"], input[autocomplete="username"], '
    'input[placeholder*="メール"], input[placeholder*="mail"]'
)
_SUBMIT_SEL = (
    'button[type="submit"], button:has-text("ログイン"), '
    'button:has-text("続ける"), button:has-text("次へ"), '
    'input[type="submit"]'
)


async def _login_fresh(page: Page, email: str, password: str) -> None:
    """メアド/パスでログインする。2FA があれば stdin で待機。"""
    try:
        await _do_login(page, email, password)
    except Exception as e:
        await page.screenshot(path="data/debug_login.png")
        raise RuntimeError(
            f"{e}\n→ data/debug_login.png にスクリーンショットを保存しました。"
        ) from e


async def _do_login(page: Page, email: str, password: str) -> None:
    await page.goto("https://note.com/login", wait_until="networkidle", timeout=30_000)
    await asyncio.sleep(2)

    # メールアドレス入力
    email_input = page.locator(_EMAIL_SEL).first
    await email_input.wait_for(timeout=15_000)
    await email_input.fill(email)
    await asyncio.sleep(0.5)

    # パスワード欄が同じ画面にあれば先に入力してからログインボタンを押す
    # （note.com は1画面にメール+パスワードが並ぶ形式）
    pass_input = page.locator('input[type="password"]').first
    if await pass_input.count() > 0:
        await pass_input.fill(password)
        await asyncio.sleep(0.5)
        submit = page.locator(_SUBMIT_SEL).first
        await submit.wait_for(timeout=10_000)
        await submit.click()
        await asyncio.sleep(3)
    else:
        # メールのみ入力して次へ進む2ステップフォームの場合
        submit = page.locator(_SUBMIT_SEL).first
        await submit.wait_for(timeout=10_000)
        await submit.click()
        await asyncio.sleep(2)
        pass_input2 = page.locator('input[type="password"]').first
        await pass_input2.wait_for(timeout=10_000)
        await pass_input2.fill(password)
        await asyncio.sleep(0.5)
        submit2 = page.locator(_SUBMIT_SEL).first
        await submit2.wait_for(timeout=10_000)
        await submit2.click()
        await asyncio.sleep(3)

    # 2FA チェック
    if await _needs_2fa(page):
        code = _prompt_2fa()
        code_input = page.locator(
            'input[type="text"][autocomplete="one-time-code"], '
            'input[placeholder*="コード"], input[placeholder*="認証"]'
        ).first
        await code_input.fill(code)
        submit3 = page.locator(_SUBMIT_SEL).first
        await submit3.wait_for(timeout=10_000)
        await submit3.click()
        await asyncio.sleep(3)

    if "login" in page.url:
        raise RuntimeError("ログインに失敗しました。メアドとパスワードを確認してください。")


async def _needs_2fa(page: Page) -> bool:
    try:
        await page.locator(
            'input[autocomplete="one-time-code"], input[placeholder*="コード"]'
        ).first.wait_for(timeout=3_000)
        return True
    except Exception:
        return False


def _prompt_2fa() -> str:
    print("\n[note-auto] 2段階認証コードを入力してください: ", end="", flush=True)
    return input().strip()


async def _save_session(context: BrowserContext, state_path: Path) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    await context.storage_state(path=str(state_path))
