import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from .models import Chapter

_VOLUME_RE = re.compile(r"^volume\s+\d+", re.IGNORECASE)
# Matches any domain's YYYY/MM/DD/slug blog-post URL pattern.
_CHAPTER_POST_URL_RE = re.compile(
    r"^https?://[^/]+/\d{4}/\d{2}/\d{2}/[^/]+/?$",
    re.IGNORECASE,
)


def _normalize_volume(raw: str) -> str:
    label = " ".join(raw.split()).strip(" :")
    if label.lower().startswith("volume"):
        return label
    return f"Volume {label}" if label else "Volume Unknown"


def _looks_like_volume_heading(text: str) -> bool:
    return bool(_VOLUME_RE.match(text.strip()))


def _unwrap_archive_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.netloc != "web.archive.org":
        return url.strip()

    marker = "/web/"
    if marker not in parsed.path:
        return url.strip()

    _, _, remainder = parsed.path.partition(marker)
    if "/" not in remainder:
        return url.strip()

    _, _, original = remainder.partition("/")
    if original.startswith(("http://", "https://")):
        return original
    return url.strip()


def _is_chapter_url(url: str) -> bool:
    return bool(_CHAPTER_POST_URL_RE.match(_unwrap_archive_url(url)))


def _dedupe_chapters(chapters: list[Chapter]) -> list[Chapter]:
    # De-duplicate preserving order by URL.
    seen: set[str] = set()
    deduped: list[Chapter] = []
    for ch in chapters:
        if ch.url in seen:
            continue
        seen.add(ch.url)
        deduped.append(ch)
    return deduped


def _parse_structured_toc(content: BeautifulSoup) -> list[Chapter]:
    chapters: list[Chapter] = []

    for volume_node in content.select("#table-of-contents .volume-wrapper"):
        title_node = volume_node.select_one(".volume-title")
        if title_node is None:
            continue

        volume_name = _normalize_volume(title_node.get_text(" ", strip=True))
        for link in volume_node.select(".chapter-entry a[href]"):
            href = link.get("href")
            title = link.get_text(" ", strip=True)
            if not href or not title:
                continue
            if not _is_chapter_url(href):
                continue
            chapters.append(Chapter(volume=volume_name, title=title, url=href))

    return _dedupe_chapters(chapters)


def parse_toc(html: str) -> list[Chapter]:
    soup = BeautifulSoup(html, "lxml")
    content = soup.select_one(".entry-content") or soup

    structured = _parse_structured_toc(content)
    if structured:
        return structured

    chapters: list[Chapter] = []
    current_volume = "Volume Unknown"

    for node in content.find_all(["h1", "h2", "h3", "h4", "strong", "a"]):
        if node.name in {"h1", "h2", "h3", "h4", "strong"}:
            text = node.get_text(" ", strip=True)
            if _looks_like_volume_heading(text):
                current_volume = _normalize_volume(text)
            continue

        if node.name == "a":
            href = node.get("href")
            title = node.get_text(" ", strip=True)
            if not href or not title:
                continue
            if current_volume == "Volume Unknown":
                continue
            if not _is_chapter_url(href):
                continue
            chapters.append(Chapter(volume=current_volume, title=title, url=href))

    return _dedupe_chapters(chapters)


def group_by_volume(chapters: list[Chapter]) -> dict[str, list[Chapter]]:
    grouped: dict[str, list[Chapter]] = {}
    for chapter in chapters:
        grouped.setdefault(chapter.volume, []).append(chapter)
    return grouped
