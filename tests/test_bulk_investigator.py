import json
import os
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from database.lead_storage import create_lead_record, save_lead_to_csv
from discovery.bulk_investigator import (
    investigate_multiple_businesses,
    prepare_domains,
    recently_investigated
)


def fake_result(domain, qualification="Not verified", emails=0,
                priority="None"):
    return {
        "website_reachable": True,
        "lead_record": {
            "lead_qualification": qualification,
            "lead_priority": priority,
            "lead_score": 0
        },
        "discovered_emails": {f"a{i}@{domain}": {} for i in range(emails)}
    }


class TestPrepareDomains(unittest.TestCase):

    def test_normalizes_and_deduplicates_keeping_order(self):
        domains, invalid = prepare_domains([
            "https://Example.com/", "example.com", "www.other.org",
            "", "  ", "not a domain", "third.net"
        ])
        self.assertEqual(domains, ["example.com", "other.org", "third.net"])
        self.assertEqual(invalid, ["not a domain"])


class TestResume(unittest.TestCase):

    def save_lead(self, path, domain, days_ago):
        lead = create_lead_record(domain, {})
        lead["date_investigated"] = (
            datetime.now(timezone.utc) - timedelta(days=days_ago)
        ).isoformat()
        save_lead_to_csv(lead, path)

    def test_only_recent_leads_are_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "leads.csv")
            self.save_lead(path, "fresh.com", 1)
            self.save_lead(path, "stale.com", 30)

            self.assertEqual(recently_investigated(7, path), {"fresh.com"})

    def test_zero_days_disables_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "leads.csv")
            self.save_lead(path, "fresh.com", 0)
            self.assertEqual(recently_investigated(0, path), set())

    def test_missing_file_is_fine(self):
        self.assertEqual(recently_investigated(7, "/nonexistent/x.csv"),
                         set())


class TestBulkRun(unittest.TestCase):

    def run_bulk(self, domains, investigator, tmp, **kwargs):
        return investigate_multiple_businesses(
            domains,
            leads_file=str(Path(tmp) / "leads.csv"),
            runs_dir=str(Path(tmp) / "runs"),
            investigator=investigator,
            **kwargs
        )

    def test_one_failure_does_not_stop_the_run(self):
        def investigator(domain, max_pages):
            if domain == "bad.com":
                raise RuntimeError("boom")
            return fake_result(domain, emails=2)

        with tempfile.TemporaryDirectory() as tmp:
            summary = self.run_bulk(
                ["good.com", "bad.com", "fine.com"], investigator, tmp
            )

        self.assertEqual(summary["completed"], 2)
        self.assertEqual(summary["failed"], 1)
        self.assertEqual(summary["failures"][0]["domain"], "bad.com")
        self.assertEqual(summary["total_emails"], 4)
        self.assertEqual(summary["websites_with_emails"], 2)

    def test_candidates_are_sorted_into_the_summary(self):
        def investigator(domain, max_pages):
            return {
                "strong.com": fake_result(
                    domain, "Strong Turbify hosting candidate",
                    priority="High"),
                "maybe.com": fake_result(
                    domain,
                    "Possible Turbify connection - hosting unconfirmed",
                    priority="Medium"),
            }.get(domain, fake_result(domain))

        with tempfile.TemporaryDirectory() as tmp:
            summary = self.run_bulk(
                ["strong.com", "maybe.com", "none.com"], investigator, tmp
            )

        self.assertEqual(summary["strong_candidates"], ["strong.com"])
        self.assertEqual(summary["possible_connections"], ["maybe.com"])
        self.assertEqual(summary["high_priority"], ["strong.com"])

    def test_recent_domains_are_skipped_unless_forced(self):
        seen = []
        lock = threading.Lock()

        def investigator(domain, max_pages):
            with lock:
                seen.append(domain)
            return fake_result(domain)

        with tempfile.TemporaryDirectory() as tmp:
            save_lead_to_csv(create_lead_record("done.com", {}),
                             str(Path(tmp) / "leads.csv"))

            summary = self.run_bulk(["done.com", "new.com"],
                                    investigator, tmp)
            self.assertEqual(seen, ["new.com"])
            self.assertEqual(summary["skipped_recent"], ["done.com"])

            seen.clear()
            self.run_bulk(["done.com", "new.com"], investigator, tmp,
                          force=True)
            self.assertEqual(sorted(seen), ["done.com", "new.com"])

    def test_runs_in_parallel_and_handles_every_domain(self):
        domains = [f"site{n}.com" for n in range(30)]

        def investigator(domain, max_pages):
            return fake_result(domain, emails=1)

        with tempfile.TemporaryDirectory() as tmp:
            summary = self.run_bulk(domains, investigator, tmp, workers=8)

        self.assertEqual(summary["completed"], 30)
        self.assertEqual(summary["total_emails"], 30)

    def test_summary_file_is_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            summary = self.run_bulk(
                ["a.com"], lambda d, m: fake_result(d), tmp
            )
            self.assertTrue(os.path.isfile(summary["summary_file"]))

            with open(summary["summary_file"], encoding="utf-8") as file:
                self.assertEqual(json.load(file)["completed"], 1)

    def test_empty_list_is_safe(self):
        with tempfile.TemporaryDirectory() as tmp:
            summary = self.run_bulk([], lambda d, m: fake_result(d), tmp)
        self.assertEqual(summary["completed"], 0)


if __name__ == "__main__":
    unittest.main()
