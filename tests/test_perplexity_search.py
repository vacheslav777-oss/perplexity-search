import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from perplexity_search import SearchConfigurationError, search_web


class SearchWebTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.client.search.create.return_value = SimpleNamespace(
            id="request-123",
            results=[
                SimpleNamespace(title="First", url="https://example.com/a", snippet="A", date=None, last_updated="2026-12-01"),
                SimpleNamespace(title="Duplicate", url="https://example.com/a", snippet="duplicate", date=None, last_updated=None),
                SimpleNamespace(title="Second", url="https://example.com/b", snippet="B", date="2026-12-02", last_updated=None),
            ],
        )

    def test_returns_ranked_results_and_deduplicates_urls(self):
        result = search_web("example search", client=self.client)
        self.assertEqual(result["id"], "request-123")
        self.assertEqual([r["url"] for r in result["results"]], ["https://example.com/a", "https://example.com/b"])

    def test_passes_supported_filters(self):
        search_web(
            ["first query", "second query"],
            country="us",
            search_domain_filter=["example.com", "-spam.example"],
            search_language_filter=["en"],
            max_tokens_per_page=1200,
            search_recency_filter="week",
            client=self.client,
        )
        kwargs = self.client.search.create.call_args.kwargs
        self.assertEqual(kwargs["country"], "US")
        self.assertEqual(kwargs["search_domain_filter"], ["example.com", "-spam.example"])
        self.assertEqual(kwargs["search_language_filter"], ["en"])

    def test_passes_publication_and_update_date_filters(self):
        search_web(
            "date filtered query",
            search_after_date_filter="03/01/2025",
            search_before_date_filter="03/31/2025",
            last_updated_after_filter="04/01/2025",
            last_updated_before_filter="04/30/2025",
            client=self.client,
        )
        kwargs = self.client.search.create.call_args.kwargs
        self.assertEqual(kwargs["search_after_date_filter"], "03/01/2025")
        self.assertEqual(kwargs["last_updated_before_filter"], "04/30/2025")

    def test_recency_cannot_be_combined_with_publication_date_bounds(self):
        with self.assertRaises(SearchConfigurationError):
            search_web(
                "query",
                search_recency_filter="week",
                search_after_date_filter="03/01/2025",
                client=self.client,
            )

    def test_rejects_invalid_date_format(self):
        with self.assertRaises(SearchConfigurationError):
            search_web("query", search_after_date_filter="2025-03-01", client=self.client)

    def test_rejects_more_than_five_queries(self):
        with self.assertRaises(SearchConfigurationError):
            search_web(["a", "b", "c", "d", "e", "f"], client=self.client)

    def test_rejects_invalid_result_limit(self):
        with self.assertRaises(SearchConfigurationError):
            search_web("query", max_results=21, client=self.client)

    @patch.dict(os.environ, {}, clear=True)
    def test_requires_api_key_without_injected_client(self):
        with self.assertRaisesRegex(SearchConfigurationError, "PERPLEXITY_API_KEY"):
            search_web("query")


if __name__ == "__main__":
    unittest.main()
