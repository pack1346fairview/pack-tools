# Diagnose Scouts CLI and fetch a youth roster

Use this workflow for Scoutbook roster requests and Scouts CLI troubleshooting. Run commands from the Scouts CLI checkout using the Python interpreter from its virtual environment. The [setup guide](https://github.com/pack1346fairview/pack-1346-runbooks/blob/main/docs/scouts-cli-setup.md) gives the Windows and macOS commands. Command examples below use `scouts` as shorthand for invoking that script with the selected interpreter.

## Diagnose readiness and authentication

1. If the CLI fails to start, run its `bootstrap` script with the same interpreter and inspect its JSON checks. Fix missing prerequisites using the setup guide and verify `scouts --help` before retrying. A broken interpreter, missing checkout, or import failure is a setup issue.
2. Run `scouts auth status` and read `result.status` from stdout. This command can exit successfully for `not_authenticated` or `expired`. For either state, tell the volunteer that Scoutbook sign-in is needed before you can verify a current roster. Use `scouts auth login` for interactive Chrome sign-in and have the volunteer complete it. If the shell cannot open Chrome on their computer, give them the setup guide's sign-in commands. Recheck `auth status` before continuing.
3. Treat `authenticated` as a local session check. Verify live access through the fresh API calls below. If a call fails, read the JSON error from stderr. For `AuthenticationError` or HTTP 401, repeat the sign-in check and retry once after successful sign-in. For `AuthorizationError` or HTTP 403, report that the account needs access to the selected unit or roster. For network failures, rate limits, or malformed output, report the actual problem. Keep passwords, token values, and session files out of chat.

## Select the unit and fetch its roster

1. Read [scoutbook-unit.json](../scoutbook-unit.json) from the active `pack-tools` checkout. A fork can change `unitType` and `unitNumber` to its own unit and optionally set `orgGuid` to pin a verified Scoutbook organization. An explicit unit requested by the volunteer takes precedence for that request.
2. Run `scouts org list --refresh` and inspect `result.organizations`. If an organization GUID was supplied, require that GUID to appear in the refreshed list. When using a configured GUID, also verify it matches the configured unit. Otherwise, match `unitType` and `unitNumber` together, ignoring case for the type and leading zeroes for a numeric unit number. If there is no match or more than one match, ask the volunteer to verify their account or select the correct unit before fetching a roster. A unit appearing in this list does not guarantee roster permissions.
3. Run `scouts roster list --org <verified-org-guid> --refresh`. Verify that the command succeeded and that `result.members` is a list. This command returns the youth roster visible to the signed-in account. A successful empty list warrants checking the unit and role if the volunteer expected members. Report the unit and the number returned, and include individual details only as needed for the volunteer's request. Keep roster output out of Git and shared project files.

## Apply Pack 1346’s active membership rule

Pack 1346 puts youth on standby by removing their den assignment because the pack cannot remove those members from Scoutbook. Treat an unassigned youth as an **inactive member** for pack operations. In a successful `scouts roster list` response, use `result.members[].denNumber` to identify den assignment. A missing, null, or blank den number means the youth is inactive. An assigned den number is sufficient even if `denType` is missing.

Exclude both youth and adults whose Scoutbook **Renewal Status** is **Opted Out**. This applies even when the member has a den assignment or an adult leadership position. The den-assignment rule applies only to youth. Apply either exclusion independently and count each excluded person once.

The current CLI youth and adult roster outputs omit renewal status. `scouts profile registrations` only reports registrations for the signed-in account. Use verified unit renewal information from Scoutbook to apply the opt-out rule. When those data are unavailable, label any den-filtered youth counts as provisional and report that the opt-out check is pending for both rosters.

Exclude inactive and opted-out members from downstream Pack 1346 activities by default. Include them when the volunteer requests a raw roster, a review of excluded members, or another task that explicitly includes them. Label raw and filtered counts clearly. For another unit, use that unit’s documented membership rules.

Volunteers can use the same commands directly by following the [youth roster runbook](https://github.com/pack1346fairview/pack-1346-runbooks/blob/main/docs/scoutbook-youth-roster.md).

## Build the whole-pack email list

Combine all email addresses on active leader records, all direct email addresses on active youth records, and all email addresses on guardian records linked to active youth. Include every linked guardian with an email even when the youth also has a direct email. Use `scouts roster adults --org <verified-org-guid>` for adult leader contacts and `scouts roster parents --org <verified-org-guid>` for guardian links. Match `youthUserId` to the verified active youth's `userId`. The current `scouts roster list` formatter omits direct youth email, so use the authorized Scoutbook roster data to obtain that field.

Trim surrounding whitespace and deduplicate addresses case-insensitively across all three sources. Retain the names associated with shared addresses for review. Report any members for whom no contact address was available. Building this list does not send a message.
