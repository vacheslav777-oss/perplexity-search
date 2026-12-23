"""Small, reusable client for Perplexity's ranked Search API."""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Sequence

import perplexity
from perplexity import Perplexity


class SearchConfigurationError(ValueError):
    """Raised when local search configuration is invalid."""


class SearchAPIError(RuntimeError):
    """Safe API error that never includes credentials or response bodies."""

    def __init__(self, message: str, status_code: int | None = None, retry_after: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.retry_after = retry_after


def _validate_query(query: str | Sequence[str]) -> None:
    queries = [query] if isinstance(query, str) else list(query)
    if not 1 <= len(queries) <= 5:
        raise SearchConfigurationError("query must be a string or an array of 1 to 5 strings")
    for item in queries:
        if not isinstance(item, str) or not item.strip():
            raise SearchConfigurationError("every query must be a non-empty string")
        if len(item.encode("utf-8")) > 8192:
            raise SearchConfigurationError("each query must be at most 8192 UTF-8 bytes")


def search_web(
    query: str | Sequence[str],
    *,
    max_results: int = 10,
    country: str | None = None,
    search_domain_filter: Sequence[str] | None = None,
    search_language_filter: Sequence[str] | None = None,
    max_tokens_per_page: int | None = None,
    search_recency_filter: str | None = None,
    client: Any | None = None,
) -> dict[str, Any]:
    """Return deduplicated, ranked Search API results as plain JSON-compatible data."""
    _validate_query(query)
    if not 1 <= max_results <= 20:
        raise SearchConfigurationError("max_results must be between 1 and 20")
    if country is not None and (len(country) != 2 or not country.isalpha()):
        raise SearchConfigurationError("country must be a two-letter ISO 3166-1 alpha-2 code")
    if search_recency_filter not in (None, "hour", "day", "week", "month", "year"):
        raise SearchConfigurationError("search_recency_filter must be hour, day, week, month, or year")
    if max_tokens_per_page is not None and not 1 <= max_tokens_per_page <= 1_000_000:
        raise SearchConfigurationError("max_tokens_per_page must be between 1 and 1000000")
    if not os.environ.get("PERPLEXITY_API_KEY") and client is None:
        raise SearchConfigurationError(
            "PERPLEXITY_API_KEY is not set. Create a key at https://console.perplexity.ai and export it."
        )

    request: dict[str, Any] = {"query": query, "max_results": max_results}
    optional = {
        "country": country.upper() if country else None,
        "search_domain_filter": list(search_domain_filter) if search_domain_filter else None,
        "search_language_filter": list(search_language_filter) if search_language_filter else None,
        "max_tokens_per_page": max_tokens_per_page,
        "search_recency_filter": search_recency_filter,
    }
    request.update({key: value for key, value in optional.items() if value is not None})

    api = client or Perplexity()
    try:
        response = api.search.create(**request)
    except perplexity.RateLimitError as exc:
        retry_after = exc.response.headers.get("retry-after")
        raise SearchAPIError("Perplexity rate limit reached (HTTP 429). Retry after the indicated interval.",
                             429, retry_after) from None
    except perplexity.AuthenticationError:
        raise SearchAPIError("Perplexity authentication failed (HTTP 401). Check PERPLEXITY_API_KEY.", 401) from None
    except perplexity.APIStatusError as exc:
        raise SearchAPIError(f"Perplexity Search API returned HTTP {exc.status_code}.", exc.status_code) from None
    except perplexity.APIConnectionError:
        raise SearchAPIError("Could not connect to the Perplexity API.") from None

    results: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    for item in response.results:
        if item.url in seen_urls:
            continue
        seen_urls.add(item.url)
        results.append({
            "title": item.title,
            "url": item.url,
            "snippet": item.snippet,
            "date": getattr(item, "date", None),
            "last_updated": getattr(item, "last_updated", None),
        })
        if len(results) >= max_results:
            break
    return {"id": response.id, "results": results}


def main() -> int:
    parser = argparse.ArgumentParser(description="Search the web with Perplexity Search API.")
    parser.add_argument("query", nargs="+", help="One to five search queries (quote each query).")
    parser.add_argument("--max-results", type=int, default=10)
    parser.add_argument("--country", help="Two-letter ISO country code, e.g. US or GB.")
    parser.add_argument("--domain", action="append", dest="domains", help="Domain filter; prefix with - to exclude. Repeatable.")
    parser.add_argument("--language", action="append", dest="languages", help="ISO 639-1 language code; repeatable.")
    parser.add_argument("--max-tokens-per-page", type=int)
    parser.add_argument("--recency", choices=("hour", "day", "week", "month", "year"))
    args = parser.parse_args()
    query: str | list[str] = args.query[0] if len(args.query) == 1 else args.query
    try:
        result = search_web(query, max_results=args.max_results, country=args.country,
                            search_domain_filter=args.domains, search_language_filter=args.languages,
                            max_tokens_per_page=args.max_tokens_per_page,
                            search_recency_filter=args.recency)
    except (SearchConfigurationError, SearchAPIError) as exc:
        detail = f" (Retry-After: {exc.retry_after})" if isinstance(exc, SearchAPIError) and exc.retry_after else ""
        print(f"Error: {exc}{detail}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
