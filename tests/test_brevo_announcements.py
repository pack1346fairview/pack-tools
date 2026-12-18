import csv
import tempfile
import unittest
import subprocess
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


class CampaignTests(unittest.TestCase):
    def test_approved_recipient_check_respects_suppression(self):
        with tempfile.TemporaryDirectory() as directory:
            roster_path = Path(directory) / "roster.csv"
            roster_path.write_text("Name,Email\nTest Recipient,dummy@placeholder.test\nBlocked,blocked@placeholder.test\n", encoding="utf-8")
            contacts = [{"email": "dummy@placeholder.test", "emailBlacklisted": False},
                        {"email": "blocked@placeholder.test", "emailBlacklisted": True},
                        {"email": "unsubscribed@placeholder.test", "emailBlacklisted": False, "listUnsubscribed": [12]}]
            with patch.object(brevo, "list_contacts", return_value=contacts):
                self.assertEqual(brevo.verified_recipients(12, "test-key", roster_path), {"dummy@placeholder.test"})
                contacts.append({"email": "unexpected@placeholder.test", "emailBlacklisted": False})
                with self.assertRaises(brevo.BrevoError):
                    brevo.verified_recipients(12, "test-key", roster_path)

    def test_documents_convert_to_formatted_email_html(self):
        try:
            _, pandoc = brevo.document_tools()
        except brevo.BrevoError as error:
            self.skipTest(str(error))
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            markdown = folder / "message.md"
            markdown.write_text("# Announcement\n\n**Bold text** and [a link](https://example.test).\n\n- Item\n", encoding="utf-8")
            documents = [markdown]
            for extension in ("docx", "rtf", "html"):
                target = folder / f"message.{extension}"
                subprocess.run([pandoc, str(markdown), "-o", str(target)], check=True, capture_output=True)
                documents.append(target)
            for document in documents:
                with self.subTest(format=document.suffix):
                    html = brevo.announcement_html(None, document)
                    self.assertIn("Announcement", html)
                    self.assertIn("<strong>Bold text</strong>", html)
                    self.assertIn("https://example.test", html)
                    if document.suffix == ".rtf":
                        self.assertIn("\u2022 Item", html)
                    else:
                        self.assertIn("<li>Item</li>", html)

    def test_draft_uses_template_variable_and_requires_matching_approval_to_send(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            roster_path = folder / "roster.csv"
            roster_path.write_text("Name,Email\nTest Recipient,dummy@placeholder.test\n", encoding="utf-8")
            draft = {"id": 42, "status": "draft", "subject": "Announcement", "htmlContent": "<p>{{ params.announcement_body | safe }}</p>",
                     "recipients": {"lists": [12]}, "modifiedAt": "date"}
            template = {"id": 2, "htmlContent": "<header>Header</header>{{ params.announcement_body | safe }}<footer>Footer</footer>"}
            send_requests = []

            def request(path, key, payload=None):
                if path == "/senders":
                    return {"senders": [{"id": 5, "active": True}]}
                if path == "/emailCampaigns":
                    self.assertEqual(payload["templateId"], 2)
                    self.assertEqual(payload["params"], {"announcement_body": "<p>Message</p>"})
                    return {"id": 42}
                if path == "/emailCampaigns/42":
                    return draft
                if path == "/emailCampaigns/42/sendNow":
                    send_requests.append(payload)
                    return {}
                self.fail(f"Unexpected request: {path}")

            with patch.object(brevo, "load_api_key", return_value="test-key"), \
                    patch.object(brevo, "configured_list_id", return_value=12), \
                    patch.object(brevo, "get_list", return_value={"name": "Test List"}), \
                    patch.object(brevo, "get_template", return_value=template), \
                    patch.object(brevo, "verified_recipients", return_value={"dummy@placeholder.test"}), \
                    patch.object(brevo, "request_json", side_effect=request):
                result = brevo.campaign(Namespace(campaign_command="draft", roster=roster_path, sender_id=None,
                                                  subject="Announcement", text="Message", file=None, preview=folder / "preview.html"))
                self.assertEqual(result["status"], "drafted")
                self.assertEqual((folder / "preview.html").read_text(encoding="utf-8"), "<header>Header</header><p>Message</p><footer>Footer</footer>")
                self.assertEqual(send_requests, [])
                sent = brevo.campaign(Namespace(campaign_command="send", roster=roster_path, campaign_id=42, approve=result["approvalId"]))
                self.assertEqual(sent["status"], "send_requested")
                self.assertEqual(len(send_requests), 1)
                draft["subject"] = "Changed announcement"
                with self.assertRaisesRegex(brevo.BrevoError, "no longer matches"):
                    brevo.campaign(Namespace(campaign_command="send", roster=roster_path, campaign_id=42, approve=result["approvalId"]))
                self.assertEqual(len(send_requests), 1)


if __name__ == "__main__":
    unittest.main()
