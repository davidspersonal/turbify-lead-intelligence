import unittest

from database.lead_storage import create_lead_record
from detection.lead_scoring import score_lead

MX = {"matching_hosts": ["mx-biz.mail.am0.yahoodns.net"]}
HOSTING = {
    "hosting_classification": "Strong Turbify hosting indicator detected",
    "turbify_hosting_cname_matches": [
        {"hostname": "www.example.com", "target": "x.turbify.biz"}
    ]
}


class TestLeadScoring(unittest.TestCase):

    def test_no_signals(self):
        self.assertEqual(score_lead({}, {}), (0, "None", []))

    def test_hosting_alone_is_high(self):
        score, priority, signals = score_lead(HOSTING, {})
        self.assertEqual((score, priority), (60, "High"))
        self.assertEqual(signals, ["hosting_evidence"])

    def test_turbify_mail_alone_is_medium(self):
        score, priority, _ = score_lead({}, MX)
        self.assertEqual((score, priority), (30, "Medium"))

    def test_nameserver_alone_is_low(self):
        score, priority, _ = score_lead(
            {"turbify_nameserver_matches": ["ns1.turbify.com"]}, {}
        )
        self.assertEqual((score, priority), (20, "Low"))

    def test_signals_combine(self):
        score, priority, signals = score_lead(HOSTING, MX)
        self.assertEqual(score, 90)
        self.assertEqual(priority, "High")
        self.assertEqual(set(signals), {"hosting_evidence", "email_mx"})

    def test_each_kind_counts_once(self):
        website = dict(HOSTING, store_ip_matches=["52.4.160.184"],
                       store_cname_matches=[{"a": 1}])
        self.assertEqual(score_lead(website, {})[0], 60)


class TestQualificationUsesEmail(unittest.TestCase):

    def test_turbify_mail_makes_a_possible_lead(self):
        # Regression: email hosting was ignored, so these were
        # labelled "Not verified".
        lead = create_lead_record("example.com", {
            "website_results": {"hosting_classification": "Not verified"},
            "email_results": MX
        })
        self.assertEqual(
            lead["lead_qualification"],
            "Possible Turbify connection - hosting unconfirmed"
        )
        self.assertEqual(lead["lead_priority"], "Medium")
        self.assertEqual(lead["turbify_signals"], "email_mx")

    def test_historical_reference_alone_stays_unverified(self):
        lead = create_lead_record("example.com", {
            "website_results": {"historical_matches": [{"x": 1}]},
            "email_results": {}
        })
        self.assertEqual(lead["lead_qualification"], "Not verified")
        self.assertEqual(lead["lead_priority"], "Low")

    def test_email_counts_are_recorded(self):
        lead = create_lead_record("example.com", {
            "website_results": {}, "email_results": {},
            "discovered_emails": {
                "info@example.com": {"category": "Generic business email"},
                "jane@example.com": {
                    "category": "Named or other professional email"}
            }
        })
        self.assertEqual(lead["public_emails_found"], 2)
        self.assertEqual(lead["generic_emails_found"], 1)
        self.assertEqual(lead["named_emails_found"], 1)


if __name__ == "__main__":
    unittest.main()
