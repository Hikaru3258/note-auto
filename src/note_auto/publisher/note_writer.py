"""note.com の記事作成画面にドラフトを入力して下書き保存する。"""

import asyncio
import sys

import pyperclip
from playwright.async_api import Page

from ..models import Draft

_SEL_TITLE = '[data-placeholder*="タイトル"], [placeholder*="タイトル"], .title-input'
_SEL_DRAFT_SAVE = 'button:has-text("下書き保存"), button:has-text("下書きに保存")'
_SEL_PUBLISH_SETTINGS = 'button:has-text("公開に進む"), button:has-text("公開設定"), button:has-text("公開準備")'
_SEL_TAG_INPUT = 'input[placeholder*="タグ"], input[placeholder*="ハッシュタグ"], [data-testid="tag-input"] input'
_SEL_PAID_TOGGLE = 'label:has-text("有料"), button:has-text("有料"), input[value="paid"]'
_SEL_HEADER_IMAGE_BTN = (
    'button:has-text("ヘッダー画像"), '
    'button:has-text("カバー画像"), '
    'button:has-text("画像を追加"), '
    '[data-testid*="header-image"], '
    '[class*="addCoverImage"], '
    '[class*="add-cover"]'
)

_PASTE = 'Meta+v' if sys.platform == 'darwin' else 'Control+v'


async def create_draft(page: Page, draft: Draft) -> str:
    """新規記事ページにドラフトを入力して下書き保存する（タグ・価格設定は行わない）。"""
    await page.goto("https://note.com/notes/new", wait_until="domcontentloaded", timeout=20_000)
    await asyncio.sleep(2)

    await _fill_title(page, draft.title)
    await _fill_body_markdown(page, draft.body)
    await _save_draft(page)

    return await _get_article_url(page)


async def apply_publish_settings(page: Page, draft: Draft) -> None:
    """公開設定モーダルを開いてタグ・価格を設定する（公開ボタンは押さない）。"""
    await _open_publish_settings(page)

    if draft.tags:
        await _fill_tags(page, draft.tags)

    if draft.price > 0:
        await _set_price(page, draft.price)


async def _fill_title(page: Page, title: str) -> None:
    el = page.locator(_SEL_TITLE).first
    await el.wait_for(timeout=10_000)
    await el.click()
    await el.fill(title)
    await asyncio.sleep(0.5)


def _parse_blocks(body: str) -> list[tuple[str, str]]:
    """Markdown本文を (タイプ, テキスト) のブロックリストに変換する。

    タイプ: 'h1' | 'h2' | 'h3' | 'p'
    空行はブロック区切りとして扱い、リストには含めない。
    """
    blocks: list[tuple[str, str]] = []
    para_lines: list[str] = []

    def flush_para() -> None:
        if para_lines:
            blocks.append(('p', '\n'.join(para_lines)))
            para_lines.clear()

    for line in body.split('\n'):
        if line.startswith('### '):
            flush_para()
            blocks.append(('h3', line[4:].strip()))
        elif line.startswith('## '):
            flush_para()
            blocks.append(('h2', line[3:].strip()))
        elif line.startswith('# '):
            flush_para()
            blocks.append(('h1', line[2:].strip()))
        elif line.strip() == '':
            flush_para()
        else:
            para_lines.append(line)

    flush_para()
    return blocks


async def _paste(page: Page, text: str) -> None:
    """テキストをクリップボード経由で貼り付ける。"""
    pyperclip.copy(text)
    await asyncio.sleep(0.15)
    await page.keyboard.press(_PASTE)
    await asyncio.sleep(0.2)


async def _fill_body_markdown(page: Page, body: str) -> None:
    """Markdownを解析して見出し・段落を note エディタに正しく入力する。

    note のエディタは '## ' をタイプすることで H2 見出しモードになる。
    そのためキーボードで '## ' を送信してから本文をクリップボード貼り付けする。
    """
    el = page.locator('[contenteditable="true"]').nth(1)
    try:
        await el.wait_for(timeout=8_000)
    except Exception:
        el = page.locator('[contenteditable="true"]').last

    await el.click()
    await asyncio.sleep(0.5)

    _prefix = {'h1': '# ', 'h2': '## ', 'h3': '### '}

    for block_type, text in _parse_blocks(body):
        if block_type in _prefix:
            # 見出しは '## テキスト' をそのままタイプする。
            # クリップボード貼り付けでは markdown 変換が起きないため、
            # keyboard.type() で1文字ずつ入力して note に変換させる。
            await page.keyboard.type(_prefix[block_type] + text)
        else:
            # 段落はクリップボード貼り付けで高速入力
            await _paste(page, text)

        await page.keyboard.press('Enter')

        if block_type == 'p':
            await page.keyboard.press('Enter')  # 段落間に空行

        await asyncio.sleep(0.1)


async def _open_publish_settings(page: Page) -> None:
    """公開設定モーダルを開く。"""
    try:
        btn = page.locator(_SEL_PUBLISH_SETTINGS).first
        await btn.wait_for(timeout=8_000)
        await btn.click()
        await asyncio.sleep(1.5)
    except Exception:
        pass


async def _fill_tags(page: Page, tags_csv: str) -> None:
    try:
        tag_input = page.locator(_SEL_TAG_INPUT).first
        await tag_input.wait_for(timeout=5_000)
        for tag in [t.strip() for t in tags_csv.split(',') if t.strip()]:
            await tag_input.fill(tag)
            await asyncio.sleep(0.3)
            await page.keyboard.press('Enter')
            await asyncio.sleep(0.3)
    except Exception:
        pass


async def _set_price(page: Page, price: int) -> None:
    try:
        toggle = page.locator(_SEL_PAID_TOGGLE).first
        await toggle.wait_for(timeout=5_000)
        await toggle.click()
        await asyncio.sleep(1)
        price_input = page.locator('input[type="number"], input[placeholder*="価格"]').first
        await price_input.wait_for(timeout=5_000)
        await price_input.fill(str(price))
    except Exception:
        pass


async def _save_draft(page: Page) -> None:
    save_btn = page.locator(_SEL_DRAFT_SAVE).first
    await save_btn.wait_for(timeout=10_000)
    await save_btn.click()
    await asyncio.sleep(2)


async def upload_header_image(page: Page, image_path: str) -> bool:
    """ヘッダー画像をアップロードする。成功したら True を返す。"""
    try:
        await page.evaluate("window.scrollTo(0, 0)")
        await asyncio.sleep(0.5)

        async with page.expect_file_chooser(timeout=8_000) as fc_info:
            btn = page.locator(_SEL_HEADER_IMAGE_BTN).first
            await btn.click(timeout=5_000)

        file_chooser = await fc_info.value
        await file_chooser.set_files(image_path)
        await asyncio.sleep(2)

        # クロップダイアログの「保存」ボタンがあれば押す
        try:
            save_btn = page.locator('button:has-text("保存")').first
            await save_btn.wait_for(timeout=4_000)
            await save_btn.click()
            await asyncio.sleep(1.5)
        except Exception:
            pass

        return True
    except Exception:
        return False


async def _get_article_url(page: Page) -> str:
    url = page.url
    if '/notes/' in url:
        return url
    return ''
