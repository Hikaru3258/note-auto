"""X（旧Twitter）に投稿する。"""

import tweepy


def post_to_x(
    text: str,
    note_url: str,
    api_key: str,
    api_secret: str,
    access_token: str,
    access_token_secret: str,
) -> str:
    """X に投稿して、投稿URLを返す。"""
    # プレースホルダーをnote URLに置換
    post_text = text.replace("[noteのURL]", note_url).replace("[URL]", note_url)

    client = tweepy.Client(
        consumer_key=api_key,
        consumer_secret=api_secret,
        access_token=access_token,
        access_token_secret=access_token_secret,
    )

    response = client.create_tweet(text=post_text)
    tweet_id = response.data["id"]
    return f"https://x.com/i/web/status/{tweet_id}"
