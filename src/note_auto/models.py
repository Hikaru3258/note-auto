"""データモデル定義。SQLiteテーブルに対応する dataclass。"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Topic:
    id: Optional[int]
    genre: str
    keyword: str
    source: str          # "google_trends" | "note_search"
    score: Optional[int] # 評価スコア（1〜15）
    status: str          # "pending" | "selected" | "archived"
    created_at: datetime
    updated_at: datetime


@dataclass
class Draft:
    id: Optional[int]
    topic_id: int
    title: str
    body: str
    tags: str            # カンマ区切り
    price: int           # 0 = 無料
    x_post: str          # X投稿文（280字以内）
    status: str          # "drafting" | "ready" | "imported"
    file_path: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass
class Post:
    id: Optional[int]
    draft_id: int
    note_url: Optional[str]
    status: str          # "draft_saved" | "published" | "measured"
    published_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


@dataclass
class Metric:
    id: Optional[int]
    post_id: int
    likes: int
    views: int
    revenue: int         # 円
    measured_at: datetime
