from pathlib import Path

import typer

from .config import RunSettings, SiteConfig
from .pipeline import build, build_page

app = typer.Typer(add_completion=False, no_args_is_help=True)

_DEFAULT_OUTDIR = Path("output/epubs")
_DEFAULT_CACHE_DIR = Path("cache")


def _run_settings(
    site: SiteConfig,
    rate_limit: float | None,
    timeout: float | None,
    outdir: Path,
    cache_dir: Path,
) -> RunSettings:
    # --rate-limit overrides the site config; site config overrides the global default.
    effective_rate_limit = rate_limit if rate_limit is not None else site.rate_limit_seconds
    effective_timeout = timeout if timeout is not None else site.timeout_seconds
    return RunSettings(
        rate_limit_seconds=effective_rate_limit,
        timeout_seconds=effective_timeout,
        output_dir=outdir,
        cache_dir=cache_dir,
    )


def _load_site(config: Path | None) -> SiteConfig:
    if config is None:
        return SiteConfig(toc_url="")
    return SiteConfig.from_toml(config)


@app.command("build-all")
def build_all(
    config: Path = typer.Option(..., "--config", help="Path to site TOML config file."),
    rate_limit: float | None = typer.Option(
        None, "--rate-limit", min=0.0,
        help="Seconds between requests. Overrides site config (default: 1.0).",
    ),
    timeout: float | None = typer.Option(
        None, "--timeout", min=1.0,
        help="HTTP timeout in seconds. Overrides site config (default: 30.0).",
    ),
    outdir: Path = typer.Option(_DEFAULT_OUTDIR, help="EPUB output directory."),
    cache_dir: Path = typer.Option(_DEFAULT_CACHE_DIR, help="HTML cache directory."),
    cache: bool = typer.Option(False, "--cache", help="Enable HTTP response caching."),
) -> None:
    site = SiteConfig.from_toml(config)
    run = _run_settings(site, rate_limit, timeout, outdir, cache_dir)
    outputs = build(site=site, run=run, use_cache=cache)
    typer.echo(f"Built {len(outputs)} EPUB(s):")
    for path in outputs:
        typer.echo(f"  {path}")


@app.command("build-volume")
def build_volume(
    config: Path = typer.Option(..., "--config", help="Path to site TOML config file."),
    volume: str = typer.Option(..., "--volume", help="Volume label, e.g. 'Volume 1'."),
    rate_limit: float | None = typer.Option(
        None, "--rate-limit", min=0.0,
        help="Seconds between requests. Overrides site config (default: 1.0).",
    ),
    timeout: float | None = typer.Option(
        None, "--timeout", min=1.0,
        help="HTTP timeout in seconds. Overrides site config (default: 30.0).",
    ),
    outdir: Path = typer.Option(_DEFAULT_OUTDIR, help="EPUB output directory."),
    cache_dir: Path = typer.Option(_DEFAULT_CACHE_DIR, help="HTML cache directory."),
    cache: bool = typer.Option(False, "--cache", help="Enable HTTP response caching."),
) -> None:
    site = SiteConfig.from_toml(config)
    run = _run_settings(site, rate_limit, timeout, outdir, cache_dir)
    outputs = build(site=site, run=run, only_volume=volume, use_cache=cache)
    typer.echo(f"Built {len(outputs)} EPUB(s):")
    for path in outputs:
        typer.echo(f"  {path}")


@app.command("build-page")
def build_single_page(
    url: str = typer.Option(..., "--url", help="Single chapter page URL to build."),
    config: Path | None = typer.Option(
        None, "--config", help="Path to site TOML config file (optional)."
    ),
    rate_limit: float | None = typer.Option(
        None, "--rate-limit", min=0.0,
        help="Seconds between requests. Overrides site config (default: 1.0).",
    ),
    timeout: float | None = typer.Option(
        None, "--timeout", min=1.0,
        help="HTTP timeout in seconds. Overrides site config (default: 30.0).",
    ),
    outdir: Path = typer.Option(_DEFAULT_OUTDIR, help="EPUB output directory."),
    cache_dir: Path = typer.Option(_DEFAULT_CACHE_DIR, help="HTML cache directory."),
    cache: bool = typer.Option(False, "--cache", help="Enable HTTP response caching."),
) -> None:
    site = _load_site(config)
    run = _run_settings(site, rate_limit, timeout, outdir, cache_dir)
    output = build_page(site=site, run=run, page_url=url, use_cache=cache)
    typer.echo("Built 1 EPUB:")
    typer.echo(f"  {output}")


if __name__ == "__main__":
    app()
