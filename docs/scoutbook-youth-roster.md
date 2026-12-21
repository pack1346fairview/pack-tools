# Scoutbook roster and email exports

Use these commands to check access, count members, and export the committee, unit-wide email, and inactive-member rosters. You can do everything from a terminal without an AI tool.

## Set up and select your unit

Follow the [Scouts CLI setup guide](scouts-cli-setup.md). Keep the two checkouts side by side, with the directories named `pack-tools` and `scouts-cli`. Run the commands below from the `pack-tools` directory.

Set the unit type and number in [scoutbook-unit.json](../scoutbook-unit.json). Set `orgGuid` to a verified Scoutbook organization identifier if your account can see multiple units with the same type and number. Set `excludeYouthWithoutDen` to `true` only if your unit uses den assignment to mark active youth. Set `missingRenewalStatus` to `exclude` to exclude members with no usable current renewal status without a verification step, or to `pending` to flag them for review. Set `includeDenChiefs` to `true` to include youth holding a Den Chief position in the unit. The `counts` and `export` commands also accept `--org-guid YOUR-ORG-GUID` for a unit you can access. They apply the membership rules configured in this checkout.

## Check access and count members

**Windows PowerShell**

```powershell
..\scouts-cli\.venv\Scripts\python.exe scripts\scoutbook_roster.py doctor
..\scouts-cli\.venv\Scripts\python.exe scripts\scoutbook_roster.py counts
```

**macOS Terminal**

```sh
../scouts-cli/.venv/bin/python scripts/scoutbook_roster.py doctor
../scouts-cli/.venv/bin/python scripts/scoutbook_roster.py counts
```

`doctor` checks prerequisites and the cached session. If it reports failed checks, revisit the setup guide. If the session is missing or expired, or Scoutbook rejects a previously valid session, run the same script with `login` in place of `doctor`. Complete Scoutbook sign-in in Chrome if prompted. Run `doctor` again and then repeat the original command. The roster commands exit with a sign-in message if they need a fresh session. If Scoutbook reports access denied, ask the person who manages unit access to check your roster and registration permissions.

## Export the three CSVs

Create a private folder outside your Git checkouts. Replace the example folder path with that folder’s full path. Repeating the export to the same destination replaces the three CSV files there.

**Windows PowerShell**

```powershell
..\scouts-cli\.venv\Scripts\python.exe scripts\scoutbook_roster.py export --output-dir "C:\path\to\private-folder"
```

**macOS Terminal**

```sh
../scouts-cli/.venv/bin/python scripts/scoutbook_roster.py export --output-dir "/path/to/private-folder"
```

| File | Contents |
| --- | --- |
| `committee-roster.csv` | Names and direct emails for active adults with a recorded position. |
| `whole-pack-email-roster.csv` | Active leader emails, active youth emails, and all guardian emails linked to active youth. Shared addresses appear once with the associated names. |
| `inactive-members.csv` | Names, direct emails, and reasons for inactive members, adults excluded from both leadership rosters by position, and members pending renewal verification. A blank email means the roster has no direct address. |

Use these independent settings in `scoutbook-unit.json` to control active adult inclusion by position. Each setting accepts `true` or `false`.

| Position | Committee roster setting | Whole-pack email roster setting |
| --- | --- | --- |
| Executive Officer | `includeExecutiveOfficerInCommittee` | `includeExecutiveOfficerInWholePack` |
| Unit Scouter Reserve | `includeUnitScouterReserveInCommittee` | `includeUnitScouterReserveInWholePack` |

An adult holding a position whose setting is `false` is excluded from that roster as a leader, even if the adult holds other positions. Adults excluded from both leadership rosters are counted as inactive for unit operations and appear in the inactive-member CSV with the position exclusion reason. Their email may still qualify through an independent eligible guardian relationship.

Both roster commands check renewal status on current registrations for the selected unit. A status of **Opted Out** excludes a youth or adult from active counts and lists. Youth without a den are also excluded when that rule is enabled. Members with missing or unusable renewal status are excluded or flagged as pending according to `missingRenewalStatus`, unless another rule already excludes them. For a raw roster, use Scoutbook Plus or the [Scouts CLI roster commands](https://github.com/natbros-git/scouts-cli#quick-start).

A youth who transitions to a Scouts BSA troop can still serve as a Den Chief in the pack. Scoutbook may display a renewal status of Current with no renewal date, while the API lookup scoped to current pack registrations returns no usable status. The roster script uses renewal status from the selected unit's registration records. When `includeDenChiefs` is enabled, a Den Chief position qualifies that youth as active even without a den assignment or current pack renewal status. An explicit Opted Out status for the pack still excludes them.
