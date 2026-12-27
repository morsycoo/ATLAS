import unittest

from atlas.sources.wikipedia import article_record


class WikipediaTests(unittest.TestCase):
    def test_normalizes_article_metadata_without_copying_extract(self):
        page = {
            "pageid": 123,
            "title": "Earth",
            "canonicalurl": "https://en.wikipedia.org/wiki/Earth",
            "revisions": [{"revid": 456, "timestamp": "2026-12-01T00:00:00Z"}],
            "extract": "Earth is a planet.",
        }
        row = article_record(page, language="en", topic_id="earth", topic_family="astronomy_space", qid="Q2")
        self.assertEqual(row["source_id"], "page:123")
        self.assertEqual(row["revision_id"], 456)
        self.assertEqual(row["extract_character_count"], 18)
        self.assertNotIn("extract", row)

    def test_missing_page_is_recorded_as_failed(self):
        row = article_record({}, language="ar", topic_id="missing", topic_family="geography_places", qid="Q0")
        self.assertEqual(row["collection_status"], "failed")
        self.assertIsNone(row["page_id"])
        self.assertTrue(row["reason"])


if __name__ == "__main__":
    unittest.main()
