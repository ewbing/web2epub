import sys
from pathlib import Path

from .build_epub import build_volume_epub
from .config import RunSettings, SiteConfig
from .fetch import RateLimitedFetcher
from .models import Chapter, ChapterContent
from .parse import extract_chapter_html
from .toc import group_by_volume, parse_toc


def _volume_sort_key(volume_name: str) -> tuple[int, str]:
    parts = volume_name.split()
    for part in parts:
        if part.isdigit():
            return int(part), volume_name
    return 10_000, volume_name


def _epub_title(title_prefix: str, volume_name: str) -> str:
    return f"{title_prefix} - {volume_name}" if title_prefix else volume_name


def _progress(message: str) -> None:
    width = 110
    clipped = message if len(message) <= width else f"{message[:width - 3]}..."
    sys.stderr.write(f"\r{clipped:<{width}}")
    sys.stderr.flush()


def _clear_progress() -> None:
    sys.stderr.write("\r" + (" " * 110) + "\r")
    sys.stderr.flush()


def build(
    *,
    site: SiteConfig,
    run: RunSettings,
    only_volume: str | None = None,
    use_cache: bool = False,
) -> list[Path]:
    cache_dir = run.cache_dir if use_cache else None
    output_paths: list[Path] = []

    with RateLimitedFetcher(
        delay_seconds=run.rate_limit_seconds,
        timeout_seconds=run.timeout_seconds,
        user_agent=run.user_agent,
        cache_dir=cache_dir,
    ) as fetcher:
        try:
            _progress(f"Fetching TOC: {site.toc_url}")
            toc_html = fetcher.get(site.toc_url)
            chapters = parse_toc(toc_html)
            grouped = group_by_volume(chapters)

            volumes = sorted(grouped.keys(), key=_volume_sort_key)
            if only_volume is not None:
                volumes = [name for name in volumes if name.lower() == only_volume.lower()]
                if not volumes:
                    raise ValueError(f"Volume not found: {only_volume}")

            for volume_name in volumes:
                chapter_contents: list[ChapterContent] = []
                volume_chapters = grouped[volume_name]
                total = len(volume_chapters)
                for idx, chapter in enumerate(volume_chapters, start=1):
                    _progress(f"[{volume_name}] {idx}/{total}: {chapter.title}")
                    html = fetcher.get(chapter.url)
                    try:
                        parsed_title, parsed_html = extract_chapter_html(
                            html, trim_authors_note=site.trim_authors_note
                        )
                    except ValueError as exc:
                        raise ValueError(
                            f"Failed to parse chapter page: {chapter.url} ({chapter.title})"
                        ) from exc

                    effective_chapter = chapter
                    if parsed_title:
                        effective_chapter = Chapter(
                            volume=chapter.volume,
                            title=parsed_title,
                            url=chapter.url,
                        )
                    chapter_contents.append(
                        ChapterContent(chapter=effective_chapter, html=parsed_html)
                    )

                out = build_volume_epub(
                    title=_epub_title(site.title_prefix, volume_name),
                    author=site.author,
                    chapters=chapter_contents,
                    output_dir=run.output_dir,
                    grayscale_safe=site.grayscale_safe,
                )
                output_paths.append(out)
        finally:
            _clear_progress()

    return output_paths


def build_page(
    *,
    site: SiteConfig,
    run: RunSettings,
    page_url: str,
    use_cache: bool = False,
) -> Path:
    cache_dir = run.cache_dir if use_cache else None

    with RateLimitedFetcher(
        delay_seconds=run.rate_limit_seconds,
        timeout_seconds=run.timeout_seconds,
        user_agent=run.user_agent,
        cache_dir=cache_dir,
    ) as fetcher:
        try:
            _progress(f"Fetching page: {page_url}")
            html = fetcher.get(page_url)
            try:
                parsed_title, parsed_html = extract_chapter_html(
                    html, trim_authors_note=site.trim_authors_note
                )
            except ValueError as exc:
                raise ValueError(f"Failed to parse chapter page: {page_url}") from exc
        finally:
            _clear_progress()

    chapter_title = parsed_title or "Single Page"
    chapter = Chapter(volume="Single Page", title=chapter_title, url=page_url)
    chapter_content = ChapterContent(chapter=chapter, html=parsed_html)

    return build_volume_epub(
        title=_epub_title(site.title_prefix, chapter_title),
        author=site.author,
        chapters=[chapter_content],
        output_dir=run.output_dir,
        grayscale_safe=site.grayscale_safe,
    )
