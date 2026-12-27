import unittest

from atlas.sources.commons import duration_seconds, media_modality, plain_extmetadata


class CommonsTests(unittest.TestCase):
    def test_classifies_mime_types(self):
        self.assertEqual(media_modality("image/jpeg", "a.jpg"), "image")
        self.assertEqual(media_modality("audio/ogg", "a.ogg"), "audio")
        self.assertEqual(media_modality("video/webm", "a.webm"), "video")

    def test_reads_nested_audio_duration(self):
        metadata = [{"name": "streams", "value": [{"name": "length", "value": 0.998458}]}]
        self.assertAlmostEqual(duration_seconds(metadata), 0.998458)

    def test_strips_artist_html(self):
        fields = plain_extmetadata({"extmetadata": {"Artist": {"value": '<a href="x">Joel Bashandy</a>'}}})
        self.assertEqual(fields["Artist"], "Joel Bashandy")
        self.assertIsNone(fields["LicenseUrl"])


if __name__ == "__main__":
    unittest.main()
