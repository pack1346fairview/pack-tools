import csv
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from scripts import brevo_announcements as brevo


class SynchronizationTests(unittest.TestCase):
    def setUp(self):
        self.list_id = 12
        self.key = "test-key"
        self.contacts = {
            "existing@placeholder.test": self.contact(2),
            "remove@placeholder.test": self.contact(3, [12, 99]),
            "retain@placeholder.test": self.contact(4, [12]),
            "blocked@placeholder.test": self.contact(5, blocked=True),
            "unsubscribed@placeholder.test": self.contact(6, unsubscribed=[12]),
        }
        self.roster = {
            "dummy@placeholder.test": "Test Recipient",
            "existing@placeholder.test": "Existing Recipient",
            "retain@placeholder.test": "Retained Recipient",
            "blocked@placeholder.test": "Blocked Recipient",
            "unsubscribed@placeholder.test": "Unsubscribed Recipient",
        }
        self.writes = []

    @staticmethod
    def contact(contact_id, lists=None, blocked=False, unsubscribed=None):
        return {"id": contact_id, "listIds": lists or [], "emailBlacklisted": blocked,
                "listUnsubscribed": unsubscribed or [], "attributes": {}}

    def request(self, path, key, payload=None):
        if payload is not None:
            self.writes.append((path, payload))
            if path == "/contacts":
                self.contacts[payload["email"]] = self.contact(20, payload["listIds"])
                self.contacts[payload["email"]]["attributes"] = payload["attributes"]
                return {"id": 20}
            email = payload["emails"][0]
            contact = self.contacts[email]
            if path.endswith("/add"):
                contact["listIds"].append(self.list_id)
            else:
                contact["listIds"].remove(self.list_id)
            return {"contacts": {"success": [email], "failure": []}}
        if path == f"/contacts/lists/{self.list_id}":
            return {"id": self.list_id, "name": "Test Announcements"}
        if path.startswith(f"/contacts/lists/{self.list_id}/contacts?"):
            contacts = [{"email": email, **record} for email, record in self.contacts.items() if self.list_id in record["listIds"]]
            return {"contacts": contacts, "count": len(contacts)}
        if path == "/contacts/attributes":
            return {"attributes": [{"name": "FIRSTNAME", "type": "text"}, {"name": "LASTNAME", "type": "text"}]}
        email = path.removeprefix("/contacts/").replace("%40", "@")
        if email not in self.contacts:
            raise brevo.BrevoError("not_found", "Not found")
        return self.contacts[email]

    def test_preview_and_apply_preserve_preferences_and_other_lists(self):
        with patch.object(brevo, "request_json", side_effect=self.request):
            plan = brevo.build_plan(self.list_id, self.key, self.roster)
            self.assertEqual(brevo.plan_summary(plan), {"create": 1, "add": 1, "remove": 1, "retain": 1, "skip": 2})
            self.assertEqual(self.writes, [])
            brevo.apply_plan(plan, self.key)
            self.assertEqual(len(self.writes), 3)
            self.assertEqual(self.contacts["remove@placeholder.test"]["listIds"], [99])
            self.assertEqual(self.contacts["unsubscribed@placeholder.test"]["listUnsubscribed"], [12])
            self.assertTrue(self.contacts["blocked@placeholder.test"]["emailBlacklisted"])
            self.assertEqual(self.contacts["dummy@placeholder.test"]["attributes"], {"FIRSTNAME": "Test", "LASTNAME": "Recipient"})
            self.assertEqual(brevo.plan_summary(brevo.build_plan(self.list_id, self.key, self.roster)),
                             {"create": 0, "add": 0, "remove": 0, "retain": 3, "skip": 2})

    def test_stale_approval_changes_nothing(self):
        args = Namespace(roster=Path("unused.csv"), approve="stale", report=None)
        with patch.object(brevo, "configured_list_id", return_value=self.list_id), \
                patch.object(brevo, "load_api_key", return_value=self.key), \
                patch.object(brevo, "read_roster", return_value=self.roster), \
                patch.object(brevo, "request_json", side_effect=self.request):
            with self.assertRaisesRegex(brevo.BrevoError, "no longer matches"):
                brevo.synchronize(args)
        self.assertEqual(self.writes, [])

    def test_report_has_categories_recipient_details_and_approval_id(self):
        with patch.object(brevo, "request_json", side_effect=self.request), tempfile.TemporaryDirectory() as directory:
            plan = brevo.build_plan(self.list_id, self.key, self.roster)
            report = Path(directory) / "preview.md"
            brevo.write_preview_report(report, plan)
            output = report.read_text(encoding="utf-8")
            self.assertIn("| Create new contacts and add to list | 1 |", output)
            self.assertIn("| Skip contacts | 2 |", output)
            self.assertIn("Test Recipient | dummy@placeholder.test", output)
            self.assertIn(plan["planId"], output)

    def test_csv_reader_deduplicates_case_insensitively(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "roster.csv"
            with path.open("w", encoding="utf-8", newline="") as file:
                csv.writer(file).writerows([
                    ["Name", "Email"], ["Test Recipient", "dummy@placeholder.test"],
                    ["Other Recipient", "DUMMY@PLACEHOLDER.TEST"],
                ])
            self.assertEqual(brevo.read_roster(path), {"dummy@placeholder.test": "Other Recipient / Test Recipient"})


if __name__ == "__main__":
    unittest.main()
