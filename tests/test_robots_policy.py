import unittest

import requests

from email_finder.email_finder import (
    can_crawl_page,
    load_robots_rules
)
from helpers import FakeResponse, FakeSession

UA = "TestAgent"
SITE = "https://example.com/"
ROBOTS = "https://example.com/robots.txt"


def policy_for(response):
    return load_robots_rules(SITE, UA, FakeSession({ROBOTS: response}))


class TestRobotsPolicy(unittest.TestCase):

    def test_missing_robots_txt_allows_crawling(self):
        # Regression: a 404 used to block every page, so sites without
        # a robots.txt returned zero emails.
        policy = policy_for(FakeResponse(404))
        self.assertEqual(policy.mode, "allow_all")
        self.assertTrue(can_crawl_page(policy, SITE, UA))
        self.assertTrue(can_crawl_page(policy, SITE + "contact", UA))

    def test_gone_robots_txt_allows_crawling(self):
        self.assertEqual(policy_for(FakeResponse(410)).mode, "allow_all")

    def test_forbidden_robots_txt_blocks_crawling(self):
        for status in (401, 403):
            with self.subTest(status=status):
                policy = policy_for(FakeResponse(status))
                self.assertEqual(policy.mode, "deny_all")
                self.assertFalse(can_crawl_page(policy, SITE, UA))

    def test_server_error_blocks_crawling(self):
        for status in (429, 500, 503):
            with self.subTest(status=status):
                self.assertEqual(policy_for(FakeResponse(status)).mode,
                                 "deny_all")

    def test_unreachable_robots_txt_blocks_crawling(self):
        policy = policy_for(requests.ConnectionError("down"))
        self.assertEqual(policy.mode, "deny_all")
        self.assertFalse(can_crawl_page(policy, SITE, UA))

    def test_rules_are_followed(self):
        policy = policy_for(FakeResponse(
            200, "User-agent: *\nDisallow: /private\n", "text/plain"
        ))
        self.assertEqual(policy.mode, "rules")
        self.assertTrue(can_crawl_page(policy, SITE + "contact", UA))
        self.assertFalse(can_crawl_page(policy, SITE + "private/x", UA))

    def test_crawl_delay_is_read_and_capped(self):
        policy = policy_for(FakeResponse(
            200, "User-agent: *\nCrawl-delay: 120\n", "text/plain"
        ))
        self.assertEqual(policy.crawl_delay(UA), 10.0)

    def test_no_policy_means_no_crawl(self):
        self.assertFalse(can_crawl_page(None, SITE, UA))


if __name__ == "__main__":
    unittest.main()
