import re

from bs4 import BeautifulSoup
from bs4.element import NavigableString, PageElement

_NAV_TEXT_RE = re.compile(
    r"\b(previous chapter|next chapter|before going to next chapter)\b",
    re.IGNORECASE,
)
_AUTHORS_NOTE_RE = re.compile(r"^author['\u2019]s note\s*:", re.IGNORECASE)


def _is_nav_marker(node: PageElement) -> bool:
    if not hasattr(node, "get_text"):
        return False

    text = node.get_text(" ", strip=True)
    if _NAV_TEXT_RE.search(text):
        return True

    if hasattr(node, "find_all"):
        for link in node.find_all("a"):
            link_text = link.get_text(" ", strip=True)
            if _NAV_TEXT_RE.search(link_text):
                return True
            rel = link.get("rel") or []
            if isinstance(rel, str):
                rel_values = {rel.lower()}
            else:
                rel_values = {str(value).lower() for value in rel}
            if "prev" in rel_values or "next" in rel_values:
                return True

    return False


def _truncate_at_chapter_navigation(content: PageElement) -> None:
    children = list(content.children)
    cutoff_index = None

    for idx, child in enumerate(children):
        if _is_nav_marker(child):
            cutoff_index = idx
            break

    if cutoff_index is None:
        return

    for child in children[cutoff_index:]:
        if isinstance(child, NavigableString):
            child.extract()
        elif hasattr(child, "decompose"):
            child.decompose()


def _truncate_at_authors_note(content: PageElement) -> None:
    children = list(content.children)
    cutoff_index = None

    for idx, child in enumerate(children):
        if not hasattr(child, "get_text"):
            continue
        text = child.get_text(" ", strip=True)
        if _AUTHORS_NOTE_RE.match(text):
            cutoff_index = idx
            break

    if cutoff_index is None:
        return

    for child in children[cutoff_index:]:
        if isinstance(child, NavigableString):
            child.extract()
        elif hasattr(child, "decompose"):
            child.decompose()


def extract_chapter_html(
    page_html: str, *, trim_authors_note: bool = False
) -> tuple[str, str]:
    soup = BeautifulSoup(page_html, "lxml")

    title = ""
    title_node = soup.select_one("h1.entry-title") or soup.find("title")
    if title_node:
        title = title_node.get_text(" ", strip=True)

    # Primary container plus fallbacks for template variations.
    content = (
        soup.select_one(".entry-content")
        or soup.select_one("article .post-content")
        or soup.select_one("main article")
        or soup.select_one("article")
    )
    if content is None:
        raise ValueError("Could not locate chapter content container")

    # Remove graphics and obvious non-story blocks.
    for selector in [
        "img",
        "figure",
        "svg",
        "picture",
        ".wp-caption",
        ".sharedaddy",
        ".sd-sharing-enabled",
        ".jp-relatedposts",
        ".post-navigation",
        ".elementor-post-navigation",
        ".comments-area",
        "#comments",
    ]:
        for node in content.select(selector):
            node.decompose()

    _truncate_at_chapter_navigation(content)
    if trim_authors_note:
        _truncate_at_authors_note(content)

    return title, str(content)
