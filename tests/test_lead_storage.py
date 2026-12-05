import csv
import tempfile
import unittest
from pathlib import Path

from database.lead_storage import create_lead_record, save_lead_to_csv


class TestLeadStorage(unittest.TestCase):

    def setUp(self):
        self.investigation_results = {
            "website_results": {
                "hosting_classification": "Strong Turbify hosting indicator detected",
                "nameservers": ["ns1.turbify.com", "ns2.turbify.com"],
                "ip_addresses": ["192.0.2.10"],
                "turbify_hosting_cname_matches": [
                    {
                        "hostname": "www.example.com",
                        "target": "cpanel106.turbify.biz"
                    }
                ]
            },
            "email_results": {
                "status": "Turbify email provider detected",
                "matching_hosts": ["mx-biz.mail.am0.yahoodns.net"],
                "confidence": "Strong provider evidence"
            }
        }

    def test_creates_strong_turbify_lead(self):
        lead = create_lead_record(
            "example.com",
            self.investigation_results
        )

        self.assertEqual(
            lead["lead_qualification"],
            "Strong Turbify hosting candidate"
        )

    def test_creates_unverified_lead(self):
        lead = create_lead_record(
            "example.com",
            {
                "website_results": {},
                "email_results": {}
            }
        )

        self.assertEqual(lead["lead_qualification"], "Not verified")

    def test_saves_new_lead(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            filename = Path(temp_dir) / "leads.csv"

            lead = create_lead_record(
                "example.com",
                self.investigation_results
            )

            save_lead_to_csv(lead, str(filename))

            with open(filename, newline="", encoding="utf-8") as file:
                records = list(csv.DictReader(file))

            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["domain"], "example.com")

    def test_updates_existing_domain_instead_of_duplicating(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            filename = Path(temp_dir) / "leads.csv"

            first_lead = create_lead_record(
                "example.com",
                self.investigation_results
            )

            save_lead_to_csv(first_lead, str(filename))

            updated_results = {
                "website_results": {
                    "hosting_classification": "Not verified"
                },
                "email_results": {}
            }

            updated_lead = create_lead_record(
                "EXAMPLE.COM",
                updated_results
            )

            save_lead_to_csv(updated_lead, str(filename))

            with open(filename, newline="", encoding="utf-8") as file:
                records = list(csv.DictReader(file))

            self.assertEqual(len(records), 1)
            # Domains are normalized to lowercase when saved.
            self.assertEqual(records[0]["domain"], "example.com")
            self.assertEqual(
                records[0]["lead_qualification"],
                "Not verified"
            )

    def test_preserves_existing_csv_fields(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            filename = Path(temp_dir) / "leads.csv"

            original_lead = {
                "domain": "example.com",
                "business_name": "Example Business",
                "industry": "Retail"
            }

            save_lead_to_csv(original_lead, str(filename))

            updated_lead = {
                "domain": "example.com",
                "new_field": "New information"
            }

            save_lead_to_csv(updated_lead, str(filename))

            with open(filename, newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                records = list(reader)

            self.assertEqual(len(records), 1)
            self.assertEqual(
                records[0]["business_name"],
                "Example Business"
            )
            self.assertEqual(
                records[0]["industry"],
                "Retail"
            )
            self.assertEqual(
                records[0]["new_field"],
                "New information"
            )
if __name__ == "__main__":
    unittest.main()