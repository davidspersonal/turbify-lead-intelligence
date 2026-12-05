import unittest
from unittest.mock import patch

from detection.website_hosting_detector import investigate_website_hosting
from helpers import CONNECTION_ERROR, FakeResponse, FakeSession, html

STORE_IP = "52.4.160.184"


def fake_dns(records):
    """records: {(hostname, type): [values]}"""

    def resolve(name, record_type, tries=2):
        values = records.get((name, record_type), [])
        return (values, None) if values else ([], "no answer")

    return resolve


def run(records, pages):
    session = FakeSession(pages)

    with patch(
        "detection.website_hosting_detector.resolve_records",
        side_effect=fake_dns(records)
    ):
        return investigate_website_hosting("example.com", session), session


class TestHostingDetector(unittest.TestCase):

    def test_store_ip_on_www_is_detected(self):
        # Regression: only the bare domain's A record was checked.
        evidence, _ = run(
            {("www.example.com", "A"): [STORE_IP]},
            {"https://example.com": FakeResponse(200, html("hi"))}
        )
        self.assertEqual(evidence["store_ip_matches"], [STORE_IP])
        self.assertEqual(evidence["hosting_classification"],
                         "Turbify Store indicator detected")

    def test_hosting_cname_is_strong_indicator(self):
        evidence, _ = run(
            {("www.example.com", "CNAME"): ["cpanel1.turbify.biz"]},
            {}
        )
        self.assertEqual(evidence["hosting_classification"],
                         "Strong Turbify hosting indicator detected")

    def test_nameserver_only_is_not_hosting(self):
        evidence, _ = run(
            {("example.com", "NS"): ["ns1.turbify.com"]}, {}
        )
        self.assertIn("hosting not confirmed",
                      evidence["hosting_classification"])

    def test_no_indicators(self):
        evidence, _ = run({}, {})
        self.assertEqual(evidence["hosting_classification"],
                         "Not verified")

    def test_falls_back_to_http_when_https_fails(self):
        pages = {
            "https://example.com": CONNECTION_ERROR,
            "https://www.example.com": CONNECTION_ERROR,
            "http://example.com": FakeResponse(
                200, html("welcome", "<title>Shop</title>")
            )
        }
        evidence, _ = run({}, pages)
        self.assertEqual(evidence["website_status"], "Reachable")
        self.assertEqual(evidence["final_url"], "http://example.com")
        self.assertEqual(evidence["page_title"], "Shop")

    def test_homepage_html_is_kept_for_reuse(self):
        evidence, session = run(
            {}, {"https://example.com": FakeResponse(200, html("hello"))}
        )
        self.assertIn("hello", evidence["_homepage_html"])
        self.assertEqual(session.calls.count("https://example.com"), 1)

    def test_all_connections_failing_is_reported(self):
        pages = {
            url: CONNECTION_ERROR for url in (
                "https://example.com", "https://www.example.com",
                "http://example.com", "http://www.example.com"
            )
        }
        evidence, _ = run({}, pages)
        self.assertEqual(evidence["website_status"], "Connection error")
        self.assertIsNone(evidence["_homepage_html"])

    def test_historical_reference_is_found(self):
        evidence, _ = run(
            {}, {"https://example.com": FakeResponse(
                200, html("Powered by Yahoo SiteBuilder"))}
        )
        self.assertTrue(evidence["historical_matches"])


if __name__ == "__main__":
    unittest.main()
