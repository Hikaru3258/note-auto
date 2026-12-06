"""記事タイトルからChatGPT Image 2.0用の画像生成プロンプトを生成する。"""


def build_image_prompt(title: str, keyword: str = "", draft_id: int | None = None) -> str:
    """
    記事のヘッダー画像用プロンプトを生成する。
    ChatGPT で生成した画像をそのまま note のヘッダーとして使用する。

    Args:
        title: 記事タイトル（日本語）
        keyword: トピックキーワード（補足情報として使用）
        draft_id: DBに登録済みの draft ID（ファイル名指示に使用）
    """
    topic_hint = f" related to '{keyword}'" if keyword else ""
    filename = f"draft_{draft_id}_thumbnail" if draft_id is not None else "draft_thumbnail"

    prompt = f"""Create a visually striking horizontal thumbnail image for a Japanese blog article{topic_hint}.

Topic: {title}

Design requirements:
- Modern and atmospheric visual style with a strong color scheme (deep blues, rich greens, warm oranges, or dramatic darks — choose what fits the topic)
- Illustrative or abstract composition that visually represents the article theme
- Professional blog thumbnail aesthetic, suitable for note.com
- Use the widest landscape format available (e.g. 1792×1024 or 1536×1024)
- IMPORTANT: Keep all key visual elements concentrated in the center 60% of the image height. note.com crops the top and bottom when displaying thumbnails, so treat the upper 20% and lower 20% as non-essential bleed areas — place only background or atmosphere there
- The composition should feel editorial and intentional, not generic stock photo

After generating, please save the image as: {filename}"""

    return prompt
