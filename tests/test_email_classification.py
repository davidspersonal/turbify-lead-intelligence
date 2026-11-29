import unittest

from email_finder.email_finder import classify_email


class TestEmailClassification(unittest.TestCase):

    def test_info_is_generic(self):
        self.assertEqual(
            classify_email("info@company.com"),
            "Generic business email"
        )

    def test_sales_is_generic(self):
        self.assertEqual(
            classify_email("sales@company.com"),
            "Generic business email"
        )

    def test_support_is_generic(self):
        self.assertEqual(
            classify_email("support@company.com"),
            "Generic business email"
        )

    def test_named_email_is_professional(self):
        self.assertEqual(
            classify_email("jane@company.com"),
            "Named or other professional email"
        )

    def test_generic_classification_is_case_insensitive(self):
        self.assertEqual(
            classify_email("INFO@company.com"),
            "Generic business email"
        )


if __name__ == "__main__":
    unittest.main()
