# Perplexity Search API

A Python integration for Perplexity's **Search API**. It returns ranked web results as structured data (title, URL, snippet, optional dates); it does not generate a synthesized answer. If the application needs a generated answer with citations, use the Agent API instead.

## Requirements and setup

- Python 3.10+
- Perplexity API key

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Create an API key in the [Perplexity API Console](https://console.perplexity.ai), then set it in your own terminal. Never commit the key.

macOS/Linux:
```bash
export PERPLEXITY_API_KEY="your_key"
test -n "$PERPLEXITY_API_KEY" && echo "PERPLEXITY_API_KEY is set"
```

Windows PowerShell:
```powershell
$env:PERPLEXITY_API_KEY = "your_key"
if ($env:PERPLEXITY_API_KEY) { "PERPLEXITY_API_KEY is set" }
```

## CLI examples

```bash
python perplexity_search.py "BMW X5 F15 3.0d used prices Russia" --country RU --max-results 8
python perplexity_search.py "EVA stable mats horse stalls" "EVA cattle flooring suppliers" --country RU --recency month
```

The API accepts one query or an array of up to five queries. Results are merged into one ranked list and deduplicated by URL.

## Python usage

```python
from perplexity_search import search_web

data = search_web(
    ["BMW X5 F15 3.0d used prices Russia", "BMW X5 F15 common problems"],
    max_results=10,
    country="RU",
    search_language_filter=["ru"],
)
for result in data["results"]:
    print(result["title"], result["url"])
```

Supported options: `country`, `search_domain_filter`, `search_language_filter`, `max_tokens_per_page` (snippet depth), `search_recency_filter`, and publication/last-updated date bounds (`search_after_date_filter`, `search_before_date_filter`, `last_updated_after_filter`, `last_updated_before_filter`). Perplexity's current Search API reference documents `max_tokens_per_page`, not `search_context_size`; the client uses the documented parameter.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Smoke test

After setting `PERPLEXITY_API_KEY`:
```bash
python perplexity_search.py "Perplexity Search API quickstart" --max-results 1
```

A successful response contains an ID and a `results` array. HTTP 401 indicates an API-key/authentication problem. HTTP 429 indicates rate limiting; the client exposes the response's `Retry-After` value and tells the caller to wait before retrying.

## Pricing and docs

Standard Search API pricing is $5 per 1,000 successful requests; a request with up to five queries is still one billing unit. Check [pricing](https://docs.perplexity.ai/docs/getting-started/pricing) and [rate limits](https://docs.perplexity.ai/docs/admin/rate-limits-usage-tiers).

- [Search API quickstart](https://docs.perplexity.ai/docs/search/quickstart)
- [Search API reference](https://docs.perplexity.ai/api-reference/search-post)
- [Search best practices](https://docs.perplexity.ai/docs/search/best-practices)
- [Domain filter](https://docs.perplexity.ai/docs/search/filters/domain-filter)
- [Python SDK overview](https://docs.perplexity.ai/docs/sdk/overview)
