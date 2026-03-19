import re
from pathlib import Path
from urllib.parse import urlsplit

from ebooklib import epub

from .models import ChapterContent

_STYLE_ATTR_RE = re.compile(r'\sstyle="([^"]*)"', re.IGNORECASE)
_HREF_RE = re.compile(r"""href\s*=\s*(['"])(.*?)\1""", re.IGNORECASE)


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return slug or "volume"


def _remove_inline_color_styles(html: str) -> str:
    def repl(match: re.Match[str]) -> str:
        style_value = match.group(1)
        declarations = [decl.strip() for decl in style_value.split(";") if decl.strip()]
        kept: list[str] = []
        for decl in declarations:
            prop, _, value = decl.partition(":")
            if not value:
                continue
            if prop.strip().lower() == "color":
                continue
            kept.append(f"{prop.strip()}: {value.strip()}")

        if not kept:
            return ""
        return f' style="{"; ".join(kept)}"'

    return _STYLE_ATTR_RE.sub(repl, html)


def _stylesheet_content(*, grayscale_safe: bool) -> str:
    link_color = "#000000" if grayscale_safe else "#1a5fb4"
    return (
        "body { line-height: 1.4; }\n"
        f"a {{ color: {link_color}; text-decoration: underline; }}\n"
        "span[style*='color'] { font-weight: inherit; }\n"
    )


def _chapter_key_from_url(url: str) -> str | None:
    split = urlsplit(url.strip())
    host = split.netloc.lower()
    if host.startswith("www."):
        host = host[4:]

    path = split.path.rstrip("/")
    if not path:
        return None

    if host:
        return f"{host}{path}"

    return None


def _rewrite_internal_links(html: str, url_to_file: dict[str, str]) -> str:
    def repl(match: re.Match[str]) -> str:
        quote = match.group(1)
        href = match.group(2).strip()
        if not href or href.startswith("#"):
            return match.group(0)

        split = urlsplit(href)
        fragment = f"#{split.fragment}" if split.fragment else ""
        key = _chapter_key_from_url(href)
        if key is None:
            return match.group(0)

        target = url_to_file.get(key)
        if target is None:
            return match.group(0)

        return f"href={quote}{target}{fragment}{quote}"

    return _HREF_RE.sub(repl, html)


def build_volume_epub(
    *,
    title: str,
    author: str,
    chapters: list[ChapterContent],
    output_dir: Path,
    grayscale_safe: bool = True,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    book = epub.EpubBook()
    book.set_identifier(f"web2epub-{slugify(title)}")
    book.set_title(title)
    book.set_language("en")
    if author:
        book.add_author(author)

    stylesheet = epub.EpubItem(
        uid="style_book",
        file_name="style/book.css",
        media_type="text/css",
        content=_stylesheet_content(grayscale_safe=grayscale_safe),
    )
    book.add_item(stylesheet)

    url_to_file: dict[str, str] = {}
    for idx, chapter in enumerate(chapters, start=1):
        key = _chapter_key_from_url(chapter.chapter.url)
        if key is not None:
            url_to_file[key] = f"chapter-{idx:04d}.xhtml"

    items = []
    for idx, chapter in enumerate(chapters, start=1):
        chapter_item = epub.EpubHtml(
            title=chapter.chapter.title,
            file_name=f"chapter-{idx:04d}.xhtml",
            lang="en",
        )
        chapter_html = chapter.html
        if grayscale_safe:
            chapter_html = _remove_inline_color_styles(chapter_html)
        chapter_html = _rewrite_internal_links(chapter_html, url_to_file)

        chapter_item.content = f"<h1>{chapter.chapter.title}</h1>\n{chapter_html}"
        chapter_item.add_item(stylesheet)
        book.add_item(chapter_item)
        items.append(chapter_item)

    book.toc = tuple(items)
    book.spine = ["nav", *items]
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    filename = f"{slugify(title)}.epub"
    output_path = output_dir / filename
    epub.write_epub(str(output_path), book)
    return output_path
