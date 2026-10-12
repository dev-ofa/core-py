"""Pagination helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass
class Pager:
    page_size: int = 0
    page_num: int = 0
    page_token: str = ""


@dataclass
class PagedResult(Generic[T]):
    rows: list[T]
    total_count: int


@dataclass
class FeedResult(Generic[T]):
    rows: list[T]
    next_page_token: str = ""
