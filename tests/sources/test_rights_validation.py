import unittest

from atlas.sources.rights import normalize_license


class RightsTests(unittest.TestCase):
    def test_consistent_cc_by_sa_remains_needs_review_without_human_signoff(self):
        record = {
            "title": "File:sample.ogg",
            "canonical_url": "https://commons.wikimedia.org/wiki/File:sample.ogg",
            "creator_or_artist": "Creator",
            "license_identifier": "cc-by-sa-4.0",
            "license_name": "CC BY-SA 4.0",
            "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
            "usage_terms": "Creative Commons Attribution-Share Alike 4.0",
            "attribution_required": "true",
        }
        audit = normalize_license(record)
        self.assertEqual(audit["normalized_license_category"], "cc_by_sa_4_0_metadata")
        self.assertTrue(audit["license_metadata_consistent"])
        self.assertEqual(audit["rights_review_status"], "needs_review")
        self.assertTrue(audit["quarantined"])
        self.assertFalse(audit["approved"])

    def test_missing_license_fields_are_never_approved(self):
        audit = normalize_license({"title": "File:unknown.jpg"})
        self.assertEqual(audit["normalized_license_category"], "unknown_needs_review")
        self.assertEqual(audit["rights_review_status"], "needs_review")
        self.assertFalse(audit["approved"])


if __name__ == "__main__":
    unittest.main()
