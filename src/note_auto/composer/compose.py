"""背景画像に記事タイトルを合成してヘッダー画像を生成する。"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

_OUTPUT_W = 1280
_OUTPUT_H = 670
_MAX_TEXT_W_RATIO = 0.84
_GRADIENT_START_RATIO = 0.38  # グラデーション開始位置（画像高さ比）
_TEXT_CENTER_Y_RATIO = 0.80   # テキストブロック中心 Y（画像高さ比）
_FONT_SIZES = [76, 68, 60, 52, 44, 38, 32]

# macOS ヒラギノ → 存在しない場合の順にフォールバック
_FONT_CANDIDATES = [
    "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴ ProN W6.otf",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
]


def _find_font() -> str:
    for path in _FONT_CANDIDATES:
        if Path(path).exists():
            return path
    raise FileNotFoundError(
        "日本語フォントが見つかりません。macOS のヒラギノフォントを確認してください。"
    )


def _split_lines(title: str, draw: ImageDraw.ImageDraw, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    """タイトルを max_w に収まるよう最大2行に分割する。"""

    def text_width(s: str) -> int:
        bbox = draw.textbbox((0, 0), s, font=font)
        return bbox[2] - bbox[0]

    if text_width(title) <= max_w:
        return [title]

    # 自然な区切り（句点・読点・括弧閉じ）を優先して 2 行に分割
    mid = len(title) // 2
    best_split = mid
    for offset in range(0, min(8, len(title) - mid)):
        for direction in (1, -1):
            idx = mid + offset * direction
            if 1 <= idx < len(title) and title[idx - 1] in "。、・）」）】":
                best_split = idx
                break
        else:
            continue
        break

    line1, line2 = title[:best_split], title[best_split:]
    # 2行目が幅超過するなら均等に分割し直す
    if text_width(line2) > max_w or text_width(line1) > max_w:
        line1, line2 = title[: len(title) // 2], title[len(title) // 2 :]
    return [line1, line2]


def _choose_layout(
    title: str, draw: ImageDraw.ImageDraw, font_path: str, max_w: int
) -> tuple[ImageFont.FreeTypeFont, list[str]]:
    """最適なフォントサイズとテキスト行リストを返す。"""
    for size in _FONT_SIZES:
        font = ImageFont.truetype(font_path, size)
        lines = _split_lines(title, draw, font, max_w)

        def text_width(s: str) -> int:
            bbox = draw.textbbox((0, 0), s, font=font)
            return bbox[2] - bbox[0]

        if all(text_width(line) <= max_w for line in lines):
            return font, lines

    # 最小サイズで強制折り返し（タイトルが極端に長い場合）
    font = ImageFont.truetype(font_path, _FONT_SIZES[-1])
    return font, _split_lines(title, draw, font, max_w)


def _draw_gradient(img: Image.Image) -> Image.Image:
    """下部に黒グラデーションオーバーレイを合成する。"""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    start_y = int(_OUTPUT_H * _GRADIENT_START_RATIO)
    for y in range(start_y, _OUTPUT_H):
        progress = (y - start_y) / (_OUTPUT_H - start_y)
        # easeOut カーブで自然なフェード
        alpha = int(210 * (progress**0.65))
        d.line([(0, y), (_OUTPUT_W - 1, y)], fill=(0, 0, 0, alpha))
    return Image.alpha_composite(img, overlay)


def compose(bg_path: str, title: str, output_path: str) -> str:
    """
    背景画像にタイトルテキストを合成して出力する。

    Args:
        bg_path: 入力背景画像パス
        title: 記事タイトル
        output_path: 出力画像パス（PNG）

    Returns:
        保存したファイルパス
    """
    img = Image.open(bg_path).convert("RGBA")
    img = img.resize((_OUTPUT_W, _OUTPUT_H), Image.LANCZOS)
    img = _draw_gradient(img)

    draw = ImageDraw.Draw(img)
    font_path = _find_font()
    max_w = int(_OUTPUT_W * _MAX_TEXT_W_RATIO)
    font, lines = _choose_layout(title, draw, font_path, max_w)

    # 各行の高さを計測
    line_h_list = [draw.textbbox((0, 0), ln, font=font)[3] - draw.textbbox((0, 0), ln, font=font)[1] for ln in lines]
    line_spacing = int(font.size * 0.22)
    total_h = sum(line_h_list) + line_spacing * (len(lines) - 1)

    # テキストブロック上端 Y
    center_y = int(_OUTPUT_H * _TEXT_CENTER_Y_RATIO)
    block_top = center_y - total_h // 2
    cx = _OUTPUT_W // 2

    y = block_top
    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        text_w = bbox[2] - bbox[0]
        x = cx - text_w // 2

        # ドロップシャドウ
        draw.text((x + 2, y + 2), line, font=font, fill=(0, 0, 0, 180))
        # 本文テキスト（白）
        draw.text((x, y), line, font=font, fill=(255, 255, 255, 255))

        y += line_h_list[i] + line_spacing

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(output_path, "PNG")
    return output_path
