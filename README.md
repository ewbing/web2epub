# web2epub

Convert web pages to Kindle-friendly EPUB files. Designed for WordPress-style blogs that use a volume-grouped table of contents (YYYY/MM/DD/slug URL pattern).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Site config

Create a TOML file describing the site. See `sites/wanderinginn.toml` as an example:

```toml
[site]
toc_url      = "https://wanderinginn.com/table-of-contents/"
author       = "pirateaba"
title_prefix = "The Wandering Inn"

# Optional — defaults shown
# grayscale_safe    = true
# trim_authors_note = false
```

## Usage

```bash
# Build all volumes
web2epub build-all --config sites/wanderinginn.toml --rate-limit 1.0 --cache

# Build a single volume
web2epub build-volume --config sites/wanderinginn.toml --volume "Volume 1" --cache

# Build a single page (no config required; useful for testing)
web2epub build-page --url "https://wanderinginn.com/2020/12/16/solstice-pt-1/" --cache

# Build a single page with site metadata
web2epub build-page --config sites/wanderinginn.toml \
  --url "https://wanderinginn.com/2020/12/16/solstice-pt-1/" --cache
```

EPUBs are written to `output/epubs/` by default (`--outdir` to override).

## Notes

- Keep `--rate-limit` at 1.0 or higher out of respect for the source site.
- `--cache` stores raw HTML in `cache/` (keyed by SHA-256 of URL) so re-runs skip live fetches.
- Grayscale-safe mode (default on) removes inline `color:` styles for e-ink readability.
