import os
import tempfile
import unittest

from detection.indicator_learning import (
    record_candidate_indicators,
    report_candidates
)

WEBSITE = {
    "nameservers": ["ns1.turbify.com", "ns1.somedns.net"],
    "ip_addresses": ["52.4.160.184", "203.0.113.9"],
    "cname_records": [
        {"hostname": "www.x.com", "target": "cpanel1.turbify.biz"},
        {"hostname": "shop.x.com", "target": "cdn.unknownhost.com"}
    ]
}
EMAIL = {"mx_records": ["mx-biz.mail.am0.yahoodns.net", "mx2.newmail.net"]}


class TestIndicatorLearning(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "candidates.csv")

    def tearDown(self):
        self.tmp.cleanup()

    def values(self, minimum=1):
        return {(r["indicator_type"], r["value"])
                for r in report_candidates(minimum, self.path)}

    def test_only_unknown_values_are_recorded(self):
        record_candidate_indicators("x.com", WEBSITE, EMAIL, 60, self.path)
        self.assertEqual(self.values(), {
            ("nameserver", "ns1.somedns.net"),
            ("ip_address", "203.0.113.9"),
            ("cname_target", "cdn.unknownhost.com"),
            ("mx_host", "mx2.newmail.net"),
        })

    def test_low_score_leads_are_ignored(self):
        self.assertEqual(
            record_candidate_indicators("x.com", WEBSITE, EMAIL, 10,
                                        self.path), 0)
        self.assertFalse(os.path.exists(self.path))

    def test_same_domain_is_counted_once(self):
        for _ in range(3):
            record_candidate_indicators("x.com", WEBSITE, EMAIL, 60,
                                        self.path)
        self.assertEqual(self.values(minimum=2), set())

    def test_report_ranks_by_how_many_leads_share_a_value(self):
        for domain in ("a.com", "b.com", "c.com"):
            record_candidate_indicators(domain, WEBSITE, EMAIL, 60,
                                        self.path)
        rows = report_candidates(3, self.path)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r["leads_seen"] == "3" for r in rows))


if __name__ == "__main__":
    unittest.main()
