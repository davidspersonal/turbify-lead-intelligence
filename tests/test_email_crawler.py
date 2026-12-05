import unittest
from unittest.mock import patch

from email_finder.email_finder import (
    clear_provider_cache,
    investigate_emails,
    is_noise_email
)
from helpers import FakeResponse, FakeSession, html

SITE = "https://acme-plumbing.com/"
ROBOTS = "https://acme-plumbing.com/robots.txt"
PROVIDER = {"provider": "Other", "status": "x", "mx_records": [],
            "confidence": "x", "mailbox_verified": False}


def crawl(pages, **kwargs):
    """Run the crawler against fake pages with no sleeping or saving."""
    session = FakeSession(pages)

    with patch("email_finder.email_finder.time.sleep"), patch(
        "email_finder.email_finder.get_provider_details",
        return_value=PROVIDER
    ):
        result = investigate_emails(
            SITE, session=session, save=False, **kwargs
        )

    return result, session


class TestEmailCrawler(unittest.TestCase):

    def setUp(self):
        clear_provider_cache()

    def test_site_without_robots_txt_still_yields_emails(self):
        pages = {
            SITE: FakeResponse(200, html(
                '<a href="/contact">Contact us</a>'
            )),
            "https://acme-plumbing.com/contact": FakeResponse(
                200, html('<a href="mailto:owner@acme-plumbing.com">Email</a>')
            )
        }
        result, _ = crawl(pages)
        self.assertIn("owner@acme-plumbing.com", result)

    def test_robots_forbidden_means_no_pages_requested(self):
        pages = {
            ROBOTS: FakeResponse(403),
            SITE: FakeResponse(200, html("info@acme-plumbing.com"))
        }
        result, session = crawl(pages)
        self.assertEqual(result, {})
        self.assertEqual(session.calls, [ROBOTS])

    def test_disallowed_pages_are_skipped(self):
        pages = {
            ROBOTS: FakeResponse(
                200, "User-agent: *\nDisallow: /contact\n", "text/plain"
            ),
            SITE: FakeResponse(200, html(
                '<a href="/contact">Contact</a> info@acme-plumbing.com'
            )),
            "https://acme-plumbing.com/contact": FakeResponse(
                200, html("secret@acme-plumbing.com")
            )
        }
        result, session = crawl(pages)
        self.assertIn("info@acme-plumbing.com", result)
        self.assertNotIn("secret@acme-plumbing.com", result)
        self.assertNotIn("https://acme-plumbing.com/contact", session.calls)

    def test_prefetched_homepage_is_not_requested_again(self):
        home = html("sales@acme-plumbing.com")
        result, session = crawl({}, prefetched={SITE: home})
        self.assertIn("sales@acme-plumbing.com", result)
        self.assertNotIn(SITE, session.calls)

    def test_lead_domain_is_recorded_on_every_email(self):
        pages = {SITE: FakeResponse(200, html("info@other-company.com"))}
        result, _ = crawl(pages, lead_domain="acme-plumbing.com")
        self.assertEqual(
            result["info@other-company.com"]["lead_domain"], "acme-plumbing.com"
        )

    def test_noise_addresses_are_dropped(self):
        body = (
            "real@acme-plumbing.com "
            "abcdef0123456789abcdef0123456789@sentry.io "
            "noreply@acme-plumbing.com "
            "user@domain.com"
        )
        result, _ = crawl({SITE: FakeResponse(200, html(body))})
        self.assertEqual(set(result), {"real@acme-plumbing.com"})

    def test_stops_early_when_pages_find_nothing_new(self):
        links = "".join(
            f'<a href="/contact-{n}">Contact {n}</a>' for n in range(40)
        )
        pages = {SITE: FakeResponse(200, html(links))}

        for n in range(40):
            pages[f"https://acme-plumbing.com/contact-{n}"] = FakeResponse(
                200, html("nothing here")
            )

        _, session = crawl(pages)
        page_requests = [c for c in session.calls if c != ROBOTS]
        self.assertLessEqual(len(page_requests), 10)

    def test_historical_matches_collected_from_inner_pages(self):
        pages = {
            SITE: FakeResponse(200, html('<a href="/about">About</a>')),
            "https://acme-plumbing.com/about": FakeResponse(
                200, html("Built with Yahoo SiteBuilder")
            )
        }
        collector = []
        crawl(pages, historical_collector=collector)
        self.assertTrue(collector)
        self.assertEqual(collector[0]["source_url"],
                         "https://acme-plumbing.com/about")

    def test_noise_helper(self):
        self.assertTrue(is_noise_email("a@sentry.io"))
        self.assertTrue(is_noise_email("x@o1.ingest.sentry.io"))
        self.assertTrue(is_noise_email("no-reply@company.com"))
        self.assertFalse(is_noise_email("jane@company.com"))


if __name__ == "__main__":
    unittest.main()
