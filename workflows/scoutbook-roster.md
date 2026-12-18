# Diagnose Scoutbook access and run roster reports

Use the [volunteer roster guide](../docs/scoutbook-youth-roster.md) for the Windows and macOS commands. Run the same [roster script](../scripts/scoutbook_roster.py) volunteers use, with the Python interpreter from the sibling Scouts CLI checkout. The script reads [unit configuration](../scoutbook-unit.json) and verifies the selected unit against the signed-in account before fetching membership data.

1. Run `doctor` to check prerequisites and cached session status. Use the [setup guide](../docs/scouts-cli-setup.md) for failed prerequisite checks.
2. Use `counts` for active, inactive, and pending counts by youth and adults. Use `export --output-dir <private-folder>` for the committee, unit email, and inactive-member CSVs. Keep exports outside Git and share member details only as requested.
3. Exit code 2 indicates a sign-in issue. Start the script's separate `login` command and ask the volunteer to complete sign-in in Chrome if prompted, or give them the command to run locally. Verify with `doctor` and retry the original command once. A successful cached session check still needs live access verification. For a permissions, network, or rate-limit error, report the cause shown by the script.
4. Follow the configured membership policy. When `includeDenChiefs` is enabled, active Den Chiefs can lack a current unit registration or den assignment. Apply the `missingRenewalStatus` policy to the remaining members. For `exclude`, report members without usable renewal status among the exclusions with their reason. For `pending`, report them separately from inactive and active members. The unit email list includes all available linked guardian addresses for active youth, including youth with their own direct email.

The script reports counts and filenames in JSON and writes member details only to the requested CSV destination. For a raw roster lookup, use the Scouts CLI commands in its README with the verified unit.
