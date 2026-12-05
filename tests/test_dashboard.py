import http.client
import json
import os
import tempfile
import threading
import unittest

import dashboard
from database.email_storage import save_discovered_emails
from database.lead_storage import create_lead_record, save_lead_to_csv


class DashboardTestCase(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.getcwd()
        os.chdir(self.tmp.name)
        save_lead_to_csv(create_lead_record("one.com", {
            "website_results": {}, "email_results": {
                "matching_hosts": ["mx-biz.mail.am0.yahoodns.net"]}}))
        save_discovered_emails({"a@one.com": {
            "lead_domain": "one.com", "category": "Generic business email",
            "source": "https://one.com/"}})

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()


class TestData(DashboardTestCase):

    def test_leads_carry_emails_and_default_status(self):
        lead = dashboard.load_data()["leads"][0]
        self.assertEqual(lead["status"], "new")
        self.assertEqual(lead["emails"][0]["email"], "a@one.com")

    def test_status_is_saved_and_replaced(self):
        dashboard.save_status("https://www.One.com/", "contacted", "called")
        dashboard.save_status("one.com", "replied", "wants quote")
        lead = dashboard.load_data()["leads"][0]
        self.assertEqual((lead["status"], lead["note"]),
                         ("replied", "wants quote"))

    def test_invalid_status_is_rejected(self):
        with self.assertRaises(ValueError):
            dashboard.save_status("one.com", "hacked", "")

    def test_start_run_rejects_empty_and_recent(self):
        self.assertFalse(dashboard.start_run([])[0])
        self.assertFalse(dashboard.start_run(["one.com"])[0])  # just done


class TestServer(DashboardTestCase):

    def setUp(self):
        super().setUp()
        self.server = dashboard.make_server(0)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever,
                         daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        super().tearDown()

    def call(self, method, path, body=None, headers=None, host=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        h = {"Host": host or f"127.0.0.1:{self.port}", **(headers or {})}
        conn.request(method, path, json.dumps(body) if body else None, h)
        response = conn.getresponse()
        return response.status, response.read()

    def test_page_and_data_are_served(self):
        self.assertEqual(self.call("GET", "/")[0], 200)
        status, raw = self.call("GET", "/api/data")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["leads"][0]["domain"], "one.com")

    def test_post_needs_the_dashboard_header(self):
        body = {"domain": "one.com", "status": "won"}
        self.assertEqual(self.call("POST", "/api/status", body)[0], 403)
        ok = self.call("POST", "/api/status", body, {"X-Dashboard": "1"})
        self.assertEqual(ok[0], 200)

    def test_foreign_host_header_is_refused(self):
        self.assertEqual(
            self.call("GET", "/api/data", host="evil.example")[0], 403)

    def test_bad_json_and_unknown_paths(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        conn.request("POST", "/api/status", "{nope",
                     {"X-Dashboard": "1"})
        self.assertEqual(conn.getresponse().status, 400)
        self.assertEqual(self.call("GET", "/nothing")[0], 404)


if __name__ == "__main__":
    unittest.main()
