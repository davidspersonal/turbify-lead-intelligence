import csv
import os
import tempfile
import threading
import unittest
from pathlib import Path

from database.csv_io import atomic_write_csv
from database.email_storage import (
    EMAIL_FIELDS,
    save_discovered_emails
)
from database.lead_storage import create_lead_record, save_lead_to_csv
from database.provider_reports import save_provider_reports


def read(path):
    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def email_details(lead_domain, provider="Other"):
    return {
        "lead_domain": lead_domain, "category": "Generic business email",
        "provider": provider, "source": f"https://{lead_domain}/",
        "source_type": "visible_text", "source_history": {}
    }


class TestAtomicWrites(unittest.TestCase):

    def test_no_temp_files_are_left_behind(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.csv")
            atomic_write_csv(path, ["a"], [{"a": "1"}])
            self.assertEqual(os.listdir(tmp), ["out.csv"])

    def test_failed_write_keeps_the_old_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.csv")
            atomic_write_csv(path, ["a"], [{"a": "original"}])

            class Boom:
                def keys(self):
                    raise RuntimeError("boom")

            with self.assertRaises(Exception):
                atomic_write_csv(path, ["a"], [Boom()])

            self.assertEqual(read(path)[0]["a"], "original")
            self.assertEqual(os.listdir(tmp), ["out.csv"])


class TestConcurrentLeadSaves(unittest.TestCase):

    def test_many_threads_lose_no_leads(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "leads.csv")

            def save(n):
                save_lead_to_csv(
                    create_lead_record(f"site{n}.com", {}), path
                )

            threads = [threading.Thread(target=save, args=(n,))
                       for n in range(40)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()

            rows = read(path)
            self.assertEqual(len(rows), 40)
            self.assertEqual(len({r["domain"] for r in rows}), 40)

    def test_same_site_written_differently_is_one_lead(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "leads.csv")
            for form in ("example.com", "https://www.Example.com/"):
                save_lead_to_csv(create_lead_record(form, {}), path)
            self.assertEqual(len(read(path)), 1)


class TestEmailStorage(unittest.TestCase):

    def test_same_email_on_two_leads_keeps_both_associations(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "emails.csv")
            save_discovered_emails(
                {"shared@agency.com": email_details("one.com")}, path)
            save_discovered_emails(
                {"shared@agency.com": email_details("two.com")}, path)

            rows = read(path)
            self.assertEqual({r["lead_domain"] for r in rows},
                             {"one.com", "two.com"})

    def test_rerunning_a_lead_does_not_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "emails.csv")
            for _ in range(3):
                save_discovered_emails(
                    {"a@one.com": email_details("one.com")}, path)
            self.assertEqual(len(read(path)), 1)

    def test_old_rows_without_lead_domain_are_adopted(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "emails.csv")
            old_fields = [f for f in EMAIL_FIELDS if f != "lead_domain"]
            atomic_write_csv(path, old_fields, [{
                "domain": "one.com", "email": "a@one.com",
                "category": "Generic business email"
            }])

            save_discovered_emails(
                {"a@one.com": email_details("one.com")}, path)

            rows = read(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["lead_domain"], "one.com")

    def test_provider_reports_carry_lead_domain(self):
        original = os.getcwd()

        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                save_provider_reports(
                    {"a@one.com": email_details("one.com", "Gmail")})
                rows = read("data/providers/gmail.csv")
                self.assertEqual(rows[0]["lead_domain"], "one.com")
            finally:
                os.chdir(original)


if __name__ == "__main__":
    unittest.main()
