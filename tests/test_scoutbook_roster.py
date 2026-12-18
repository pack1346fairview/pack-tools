import unittest
from unittest.mock import Mock

from scripts.scoutbook_roster import classify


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


if __name__ == "__main__":
    unittest.main()
