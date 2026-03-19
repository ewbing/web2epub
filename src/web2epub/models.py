from dataclasses import dataclass


@dataclass(frozen=True)
class Chapter:
    volume: str
    title: str
    url: str


@dataclass(frozen=True)
class ChapterContent:
    chapter: Chapter
    html: str
