import unittest
from unittest.mock import patch

import dns.resolver

from detection.email_provider_detector import detect_email_provider


class TestEmailProviderDetector(unittest.TestCase):

    @patch("detection.email_provider_detector.dns.resolver.resolve")
    def test_detects_turbify_business_mail(self, mock_resolve):
        mock_resolve.return_value = [
            type("MX", (), {
                "exchange": "mx-biz.mail.am0.yahoodns.net."
            })()
        ]

        result = detect_email_provider("company.com")

        self.assertEqual(result["provider"], "Turbify Business Mail")
        self.assertEqual(result["confidence"], "Strong provider evidence")
        self.assertFalse(result["mailbox_verified"])

    @patch("detection.email_provider_detector.dns.resolver.resolve")
    def test_detects_google_workspace(self, mock_resolve):
        mock_resolve.return_value = [
            type("MX", (), {
                "exchange": "aspmx.l.google.com."
            })()
        ]

        result = detect_email_provider("company.com")

        self.assertEqual(result["provider"], "Google Workspace")

    @patch("detection.email_provider_detector.dns.resolver.resolve")
    def test_detects_microsoft_365(self, mock_resolve):
        mock_resolve.return_value = [
            type("MX", (), {
                "exchange": "company-com.mail.protection.outlook.com."
            })()
        ]

        result = detect_email_provider("company.com")

        self.assertEqual(result["provider"], "Microsoft 365")

    @patch("detection.email_provider_detector.dns.resolver.resolve")
    def test_recognises_personal_gmail_domain(self, mock_resolve):
        result = detect_email_provider("gmail.com")

        self.assertEqual(result["provider"], "Gmail")
        mock_resolve.assert_not_called()

    @patch("detection.email_provider_detector.dns.resolver.resolve")
    def test_recognises_personal_yahoo_domain(self, mock_resolve):
        result = detect_email_provider("yahoo.com")

        self.assertEqual(result["provider"], "Yahoo Mail")
        mock_resolve.assert_not_called()


if __name__ == "__main__":
    unittest.main()
