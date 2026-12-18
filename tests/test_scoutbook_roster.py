import unittest
from unittest.mock import Mock

from scripts.scoutbook_roster import classify, export_rows, roster


class RenewalStatusTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.guid = "test-unit"
        self.member = {"personGuid": "test-person", "positions": [{"denNumber": "1"}]}

    def classify(self, registrations, policy, group="youth", include_den_chiefs=False):
        self.client.get_membership_registrations.return_value = registrations
        return classify(self.client, self.guid, self.member, group, True, policy, include_den_chiefs)

    def test_missing_status_is_excluded_without_verification(self):
        for group in ("youth", "adult"):
            with self.subTest(group=group):
                self.assertEqual(self.classify([], "exclude", group), (
                    "inactive", "No usable renewal status on current unit registration",
                ))

    def test_missing_status_can_be_pending(self):
        for group in ("youth", "adult"):
            with self.subTest(group=group):
                self.assertEqual(self.classify([], "pending", group)[0], "pending")

    def test_blank_status_respects_policy(self):
        registrations = [{"organizationGuid": self.guid, "renewalStatus": ""}]
        self.assertEqual(self.classify(registrations, "exclude")[0], "inactive")
        self.assertEqual(self.classify(registrations, "pending")[0], "pending")

    def test_opted_out_is_excluded_under_either_policy(self):
        registrations = [{"organizationGuid": self.guid, "renewalStatus": "Opted Out"}]
        for policy in ("exclude", "pending"):
            with self.subTest(policy=policy):
                self.assertEqual(self.classify(registrations, policy), ("inactive", "Renewal status: Opted Out"))

    def test_current_member_is_active_under_either_policy(self):
        registrations = [{"organizationGuid": self.guid, "renewalStatus": "Current"}]
        for policy in ("exclude", "pending"):
            with self.subTest(policy=policy):
                self.assertEqual(self.classify(registrations, policy), ("active", ""))

    def test_unassigned_youth_is_excluded_even_if_status_is_missing(self):
        self.member["positions"] = []
        self.assertEqual(self.classify([], "pending"), ("inactive", "No den assignment"))

    def test_den_chief_with_registration_in_another_unit_is_active(self):
        self.member["positions"] = [{"position": "Den Chief", "denNumber": "1"}]
        registrations = [{"organizationGuid": "troop", "renewalStatus": "Current"}]
        for policy in ("exclude", "pending"):
            with self.subTest(policy=policy):
                self.assertEqual(self.classify(registrations, policy, include_den_chiefs=True), ("active", ""))

    def test_den_chief_without_den_is_active_when_enabled(self):
        self.member["positions"] = [{"position": "Den Chief"}]
        self.assertEqual(self.classify([], "exclude", include_den_chiefs=True), ("active", ""))
        self.assertEqual(self.classify([], "exclude"), ("inactive", "No den assignment"))

    def test_explicit_opt_out_still_excludes_a_den_chief(self):
        self.member["positions"] = [{"position": "Den Chief"}]
        registrations = [{"organizationGuid": self.guid, "renewalStatus": "Opted Out"}]
        self.assertEqual(self.classify(registrations, "exclude", include_den_chiefs=True), ("inactive", "Renewal status: Opted Out"))


class AdultPositionRosterTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.client.get_parents.return_value = []
        self.officer = {"personFullName": "Test Officer", "email": "dummy@placeholder.test", "positions": [{"position": "Executive Officer"}]}
        self.leader = {"personFullName": "Test Leader", "email": "leader@placeholder.test", "positions": [{"position": "Den Leader"}]}
        self.groups = {"adult": {"active": [(self.officer, ""), (self.leader, "")], "inactive": [], "pending": []},
                       "youth": {"active": [], "inactive": [], "pending": []}}

    def exports(self, config):
        self.client.get_roster.return_value = {"users": []}
        for member in (self.officer, self.leader):
            member["personGuid"] = member["personFullName"]
        self.client.get_adults.return_value = {"users": [self.officer, self.leader]}
        self.client.get_membership_registrations.return_value = [{"organizationGuid": "test-unit", "renewalStatus": "Current"}]
        groups = roster(self.client, "test-unit", config)
        return export_rows(self.client, "test-unit", groups, config)

    def test_officer_settings_are_independent(self):
        for committee in (False, True):
            for whole_pack in (False, True):
                with self.subTest(committee=committee, whole_pack=whole_pack):
                    exports = self.exports({
                        "includeExecutiveOfficerInCommittee": committee,
                        "includeExecutiveOfficerInWholePack": whole_pack,
                    })
                    for filename, included in (("committee-roster.csv", committee), ("whole-pack-email-roster.csv", whole_pack)):
                        rows = exports[filename][1]
                        self.assertEqual(("Test Officer", "dummy@placeholder.test") in rows, included)
                        self.assertIn(("Test Leader", "leader@placeholder.test"), rows)
                    expected = [("Test Officer", "dummy@placeholder.test", "Position excluded from both leadership rosters: Executive Officer")] if not committee and not whole_pack else []
                    self.assertEqual(exports["inactive-members.csv"][1], expected)

    def test_officer_can_still_appear_as_guardian(self):
        self.groups["youth"]["active"] = [({"userId": "test-youth", "personFullName": "Test Youth"}, "")]
        self.client.get_parents.return_value = [{"youthUserId": "test-youth", "parentInformation": self.officer}]
        exports = export_rows(self.client, "test-unit", self.groups, {"includeExecutiveOfficerInWholePack": False})
        self.assertIn(("Test Officer", "dummy@placeholder.test"), exports["whole-pack-email-roster.csv"][1])

    def test_reserve_settings_are_independent(self):
        self.officer["positions"] = [{"position": "Unit Scouter Reserve"}]
        for committee in (False, True):
            for whole_pack in (False, True):
                with self.subTest(committee=committee, whole_pack=whole_pack):
                    exports = self.exports({
                        "includeUnitScouterReserveInCommittee": committee,
                        "includeUnitScouterReserveInWholePack": whole_pack,
                    })
                    for filename, included in (("committee-roster.csv", committee), ("whole-pack-email-roster.csv", whole_pack)):
                        rows = exports[filename][1]
                        self.assertEqual(("Test Officer", "dummy@placeholder.test") in rows, included)
                        self.assertIn(("Test Leader", "leader@placeholder.test"), rows)
                    expected = [("Test Officer", "dummy@placeholder.test", "Position excluded from both leadership rosters: Unit Scouter Reserve")] if not committee and not whole_pack else []
                    self.assertEqual(exports["inactive-members.csv"][1], expected)

    def test_excluded_reserve_position_takes_precedence_over_another_position(self):
        self.officer["positions"].append({"position": "Unit Scouter Reserve"})
        exports = export_rows(self.client, "test-unit", self.groups, {
            "includeExecutiveOfficerInCommittee": True,
            "includeUnitScouterReserveInCommittee": False,
        })
        self.assertNotIn(("Test Officer", "dummy@placeholder.test"), exports["committee-roster.csv"][1])


if __name__ == "__main__":
    unittest.main()
