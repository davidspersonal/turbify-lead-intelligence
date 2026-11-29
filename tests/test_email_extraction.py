import unittest

from email_finder.email_finder import extract_emails_from_text


class TestEmailExtraction(unittest.TestCase):

    def test_rejects_image_filename_as_email(self):
        result = extract_emails_from_text("badge_41_8@2x.png")
        self.assertEqual(result, set())

    def test_finds_genuine_business_email(self):
        result = extract_emails_from_text("contact@example.com")
        self.assertIn("contact@example.com", result)

    def test_finds_uk_email_domain(self):
        result = extract_emails_from_text("sales@company.co.uk")
        self.assertIn("sales@company.co.uk", result)

    def test_finds_obfuscated_email(self):
        result = extract_emails_from_text("info [at] example [dot] com")
        self.assertIn("info@example.com", result)

    def test_rejects_common_image_extensions(self):
        samples = [
            "person@company.jpg",
            "person@company.jpeg",
            "person@company.gif",
            "person@company.webp",
            "person@company.svg",
        ]

        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(
                    extract_emails_from_text(sample),
                    set()
                )


if __name__ == "__main__":
    unittest.main()
