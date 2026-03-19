# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
pip install -e ".[dev]"   # for pytest
```

## Common Commands

```bash
# Build all volumes
web2epub build-all --config sites/wanderinginn.toml --rate-limit 1.0 --cache

# Build a single volume
web2epub build-volume --config sites/wanderinginn.toml --volume "Volume 1" --cache

# Build a single page (fastest way to test parsing changes — no config required)
web2epub build-page --url "<chapter-url>" --rate-limit 0.0 --cache

# Run tests
pytest
```

## Architecture

```
cli.py → pipeline.py → toc.py        (parse TOC page)
                     → fetch.py      (download pages)
                     → parse.py      (extract chapter HTML)
                     → build_epub.py (assemble EPUB)
```

Settings are split into two dataclasses threaded through the pipeline:
- **`SiteConfig`** (from TOML): `toc_url`, `author`, `title_prefix`, `grayscale_safe`, `trim_authors_note`
- **`RunSettings`** (from CLI flags): rate limit, timeout, output dir, cache dir, user agent

Site configs live in `sites/*.toml`. `sites/wanderinginn.toml` is the reference example.

- **`fetch.py`**: `RateLimitedFetcher` wraps `httpx.Client` with inter-request sleep and optional SHA-256-keyed file cache. Used as a context manager.
- **`toc.py`**: Identifies volume headings via regex against `<h1>`–`<h4>` and `<strong>` tags; collects chapter links matching any domain's `YYYY/MM/DD/slug` URL pattern. De-duplicates by URL.
- **`parse.py`**: `extract_chapter_html()` extracts `.entry-content`, strips images/figures/sharing widgets/nav blocks, optionally truncates at "Author's Note:" paragraphs. Returns `(title, html_string)`.
- **`build_epub.py`**: Creates an ebooklib `EpubBook`, optionally strips `color:` from inline styles, rewrites internal chapter-to-chapter hrefs to `chapter-NNNN.xhtml` filenames, writes `.epub` to `output_dir`.

## Key Behaviors to Preserve

- **Rate limiting**: Always respect `--rate-limit` when adding new fetch calls. Cached responses skip the delay.
- **Grayscale safety**: Default stylesheet sets links to `#000000`. `_remove_inline_color_styles()` strips only the `color` CSS property, leaving other inline styles intact.
- **Internal link rewriting**: `_chapter_key_from_url()` normalizes URLs to `host/path` keys; `_rewrite_internal_links()` rewrites matching hrefs to `chapter-NNNN.xhtml` filenames.
- **Content selectors**: Primary selector is `.entry-content`. Fallbacks (`article .post-content`, `main article`, `article`) exist for template variations — preserve all of them.
