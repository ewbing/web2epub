import hashlib
import time
from pathlib import Path

import httpx


class RateLimitedFetcher:
    def __init__(
        self,
        *,
        delay_seconds: float,
        timeout_seconds: float,
        user_agent: str,
        cache_dir: Path | None = None,
    ) -> None:
        self.delay_seconds = max(0.0, delay_seconds)
        self.timeout_seconds = timeout_seconds
        self.cache_dir = cache_dir
        self._last_request_at = 0.0
        self._client = httpx.Client(
            timeout=timeout_seconds,
            headers={"User-Agent": user_agent},
            follow_redirects=True,
        )
        if cache_dir:
            cache_dir.mkdir(parents=True, exist_ok=True)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "RateLimitedFetcher":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def get(self, url: str) -> str:
        if self.cache_dir:
            cached = self._read_cache(url)
            if cached is not None:
                return cached

        attempts = 2
        last_error: Exception | None = None
        for attempt in range(1, attempts + 1):
            self._respect_rate_limit()
            try:
                response = self._client.get(url)
                response.raise_for_status()
                body = response.text
                break
            except (httpx.ConnectError, httpx.ReadTimeout) as exc:
                last_error = exc
                if attempt == attempts:
                    raise
                # Add a small extra pause before the one retry so archive fetches
                # are less bursty against transiently unhappy endpoints.
                time.sleep(1.0)
        else:
            assert last_error is not None
            raise last_error

        if self.cache_dir:
            self._write_cache(url, body)

        return body

    def _respect_rate_limit(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_request_at
        remaining = self.delay_seconds - elapsed
        if remaining > 0:
            time.sleep(remaining)
        self._last_request_at = time.monotonic()

    def _cache_path(self, url: str) -> Path:
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{digest}.html"

    def _read_cache(self, url: str) -> str | None:
        path = self._cache_path(url)
        if path.exists():
            return path.read_text(encoding="utf-8")
        return None

    def _write_cache(self, url: str, body: str) -> None:
        path = self._cache_path(url)
        path.write_text(body, encoding="utf-8")
