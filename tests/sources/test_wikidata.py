import unittest

from atlas.sources.wikidata import commons_claims, entity_record


class WikidataTests(unittest.TestCase):
    def test_entity_record_keeps_languages_and_sitelinks(self):
        entity = {
            "id": "Q2",
            "labels": {"en": {"value": "Earth"}, "ar": {"value": "الأرض"}},
            "descriptions": {"en": {"value": "planet"}},
            "aliases": {"en": [{"value": "World"}]},
            "sitelinks": {"enwiki": {"title": "Earth"}, "arwiki": {"title": "الأرض"}},
        }
        row = entity_record(entity, topic_id="earth", topic_family="astronomy_space")
        self.assertEqual(row["qid"], "Q2")
        self.assertEqual(row["labels"]["ar"], "الأرض")
        self.assertEqual(row["wikipedia_sitelinks"]["en"], "Earth")

    def test_extracts_only_explicit_p18_p373_values(self):
        entity = {"id": "Q2", "claims": {
            "P18": [{"rank": "normal", "mainsnak": {"snaktype": "value", "datavalue": {"value": "Earth.jpg"}}}],
            "P373": [{"rank": "normal", "mainsnak": {"snaktype": "value", "datavalue": {"value": "Earth"}}}],
            "P31": [{"rank": "normal", "mainsnak": {"snaktype": "novalue"}}],
        }}
        rows = commons_claims(entity)
        self.assertEqual([row["property_id"] for row in rows], ["P18", "P373"])
        self.assertEqual(rows[0]["target_value"], "Earth.jpg")


if __name__ == "__main__":
    unittest.main()
