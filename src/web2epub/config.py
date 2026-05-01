from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomllib  # type: ignore[no-redef]  # backport via dependency


@dataclass(frozen=True)
class SiteConfig:
    """Site-specific settings loaded from a TOML config file."""

    toc_url: str
    author: str = ""
    title_prefix: str = ""
    grayscale_safe: bool = True
    trim_authors_note: bool = False
    rate_limit_seconds: float = 1.0  # minimum delay between live requests to this site
    timeout_seconds: float = 30.0

    @classmethod
    def from_toml(cls, path: Path) -> "SiteConfig":
        with open(path, "rb") as f:
            data = tomllib.load(f)
        site = data.get("site", {})
        return cls(
            toc_url=site["toc_url"],
            author=site.get("author", ""),
            title_prefix=site.get("title_prefix", ""),
            grayscale_safe=site.get("grayscale_safe", True),
            trim_authors_note=site.get("trim_authors_note", False),
            rate_limit_seconds=float(site.get("rate_limit_seconds", 1.0)),
            timeout_seconds=float(site.get("timeout_seconds", 30.0)),
        )


@dataclass(frozen=True)
class RunSettings:
    """Runtime settings provided via CLI flags."""

    rate_limit_seconds: float = 1.0
    timeout_seconds: float = 30.0
    output_dir: Path = field(default_factory=lambda: Path("output/epubs"))
    cache_dir: Path = field(default_factory=lambda: Path("cache"))
    user_agent: str = "web2epub/0.1 (+personal-use)"
