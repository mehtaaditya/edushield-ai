import unittest

import main


class BrandingTests(unittest.TestCase):
    def test_api_metadata_uses_edushield_name(self):
        self.assertEqual(main.app.openapi()["info"]["title"], "EduShield AI RAG API")


if __name__ == "__main__":
    unittest.main()
