import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from scripts import groups_io as groups


class CommitteeSynchronizationTests(unittest.TestCase):
    def setUp(self):
        self.group = {"id": 4, "email_address": "example-committee@groups.io", "additionMode": "direct"}
        self.key = "test-key"
        self.roster = {"dummy@placeholder.test": "Test Recipient", "retained@placeholder.test": "Retained Member",
                       "banned@placeholder.test": "Banned Candidate", "pending@placeholder.test": "Pending Candidate"}
        self.current = [self.member(1, "owner@placeholder.test", "sub_modstatus_owner"),
                        self.member(2, "retained@placeholder.test"), self.member(3, "former@placeholder.test")]
        self.pending = [self.member(5, "pending@placeholder.test")]
        self.banned = [self.member(6, "banned@placeholder.test")]

    @staticmethod
    def member(member_id, email, role="sub_modstatus_none"):
        return {"id": member_id, "user_id": member_id, "group_id": 4, "email": email,
                "mod_status": role, "full_name": f"Member {member_id}"}

    def list_members(self, group_id, key, member_type="members"):
        return {"members": self.current, "pending": self.pending, "banned": self.banned}[member_type]

    def test_direct_plan_protects_owners_and_reports_every_category(self):
        with patch.object(groups, "list_members", side_effect=self.list_members), patch.object(groups, "pending_state", return_value={}):
            plan = groups.build_plan(self.group, self.key, self.roster, 1)
            self.assertEqual(groups.summary(plan), {"add": 1, "invite": 0, "remove": 1, "retain": 1, "pending": 1, "skip": 2})
            self.assertEqual(plan["remove"][0]["email"], "former@placeholder.test")
            self.assertEqual(plan["add"][0]["name"], "Test Recipient")
            self.assertEqual(plan["planId"], groups.build_plan(self.group, self.key, self.roster, 1)["planId"])

    def test_basic_group_does_not_repeat_recorded_invitation(self):
        self.group["additionMode"] = "invite"
        state = {"4": {"dummy@placeholder.test": {"name": "Test Recipient", "status": "Invitation sent; awaiting acceptance"}}}
        with patch.object(groups, "list_members", side_effect=self.list_members), patch.object(groups, "pending_state", return_value=state):
            plan = groups.build_plan(self.group, self.key, self.roster, 1)
            self.assertEqual(plan["invite"], [])
            self.assertEqual(len(plan["pending"]), 2)

    def test_group_plan_detects_direct_add_availability(self):
        permissions = {permission: True for permission in ("members_visible", "invite_members", "remove_members", "manage_pending_members", "ban_members")}
        for plan, trial, expected in (("group_plan_basic", False, "invite"), ("group_plan_premium", True, "invite"),
                                      ("group_plan_premium", False, "direct"), ("group_plan_enterprise", False, "direct")):
            with self.subTest(plan=plan, trial=trial):
                result = {"id": 4, "email_address": "example-committee@groups.io", "plan": plan, "trial_group": trial}
                with patch.object(groups, "api_request", side_effect=[result, permissions]):
                    self.assertEqual(groups.group_details("example-committee@groups.io", self.key)["additionMode"], expected)

    def test_invitation_receipt_prevents_repeated_request(self):
        self.group["additionMode"] = "invite"
        self.roster = {"dummy@placeholder.test": "Test Recipient", "retained@placeholder.test": "Retained Member", "former@placeholder.test": "Former Member"}
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(groups, "PENDING_PATH", Path(directory) / "pending.json"), \
                patch.object(groups, "list_members", side_effect=self.list_members), \
                patch.object(groups, "api_request", return_value={"errors": []}) as request:
            plan = groups.build_plan(self.group, self.key, self.roster, 1)
            self.assertEqual(len(plan["invite"]), 1)
            groups.apply_plan(plan, self.key, 1)
            request.assert_called_once_with("invite", self.key, {"group_id": 4, "emails": "dummy@placeholder.test"}, write=True)
            repeated = groups.build_plan(self.group, self.key, self.roster, 1)
            self.assertEqual(repeated["invite"], [])
            self.assertEqual(repeated["pending"][0]["reason"], "Invitation sent; awaiting acceptance")

    def test_direct_add_and_remove_with_verified_membership(self):
        self.roster = {"dummy@placeholder.test": "Test Recipient", "retained@placeholder.test": "Retained Member"}
        self.pending = []
        writes = []

        def request(endpoint, key, parameters, *, write=False):
            if endpoint == "getmember":
                return next(member for member in self.current if member["id"] == parameters["member_info_id"])
            if not write:
                self.fail("Unexpected request")
            writes.append(endpoint)
            if endpoint == "directadd":
                self.current.append(self.member(9, parameters["emails"]))
                return {"errors": [], "added_members": [self.current[-1]]}
            if endpoint == "removemember":
                self.current = [member for member in self.current if member["id"] != parameters["member_info_id"]]
                return {}
            self.fail("Unexpected endpoint")

        with tempfile.TemporaryDirectory() as directory, \
                patch.object(groups, "PENDING_PATH", Path(directory) / "pending.json"), \
                patch.object(groups, "list_members", side_effect=self.list_members), \
                patch.object(groups, "api_request", side_effect=request):
            plan = groups.build_plan(self.group, self.key, self.roster, 1)
            self.assertEqual(writes, [])
            members = groups.apply_plan(plan, self.key, 1)
            self.assertEqual(writes, ["directadd", "removemember"])
            self.assertEqual(set(members), {"owner@placeholder.test", "retained@placeholder.test", "dummy@placeholder.test"})
            repeated = groups.build_plan(self.group, self.key, self.roster, 1)
            self.assertEqual(groups.summary(repeated), {"add": 0, "invite": 0, "remove": 0, "retain": 2, "pending": 0, "skip": 1})

    def test_provider_review_does_not_abort_remaining_invitations(self):
        self.group["additionMode"] = "invite"
        self.roster = {"dummy@placeholder.test": "Test Recipient", "second@placeholder.test": "Second Recipient",
                       "retained@placeholder.test": "Retained Member", "former@placeholder.test": "Former Member"}
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(groups, "PENDING_PATH", Path(directory) / "pending.json"), \
                patch.object(groups, "list_members", side_effect=self.list_members), \
                patch.object(groups, "api_request", side_effect=groups.GroupsError("pending_invites", "Review required")) as request:
            plan = groups.build_plan(self.group, self.key, self.roster, 1)
            groups.apply_plan(plan, self.key, 1)
            self.assertEqual(request.call_count, 2)
            repeated = groups.build_plan(self.group, self.key, self.roster, 1)
            self.assertEqual(repeated["invite"], [])
            self.assertEqual([entry["reason"] for entry in repeated["pending"]], ["Invitation awaiting Groups.io approval"] * 2)

    def test_stale_plan_requires_fresh_approval(self):
        args = Namespace(sync_command="apply", roster=Path("unused.csv"), approve="stale")
        with patch.object(groups, "load_api_key", return_value=self.key), \
                patch.object(groups, "configured_group", return_value=self.group["email_address"]), \
                patch.object(groups, "group_details", return_value=self.group), \
                patch.object(groups, "api_request", return_value={"id": 1}), \
                patch.object(groups, "read_email_roster", return_value=self.roster), \
                patch.object(groups, "list_members", side_effect=self.list_members), \
                patch.object(groups, "pending_state", return_value={}), \
                patch.object(groups, "apply_plan") as apply:
            with self.assertRaisesRegex(groups.GroupsError, "no longer matches"):
                groups.synchronize(args)
            apply.assert_not_called()

    def test_count_and_cursor_pagination(self):
        first, second = self.current[:2]
        pages = [{"data": [first], "has_more": True, "next_page_token": 17, "total_count": 2},
                 {"data": [second], "has_more": False, "total_count": 2}]
        with patch.object(groups, "api_request", side_effect=pages) as request:
            self.assertEqual(groups.list_members(4, self.key), [first, second])
            self.assertEqual(request.call_args[0][2]["page_token"], 17)


if __name__ == "__main__":
    unittest.main()
