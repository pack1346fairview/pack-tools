# Look up a youth roster in Scoutbook

Use this procedure to see the current youth roster available to your Scoutbook account. First complete [Scouts CLI setup](scouts-cli-setup.md). Run the commands from the `scouts-cli` folder. You need unit roster access for your role.

## Check sign-in and find your unit

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe scouts auth status
.\.venv\Scripts\python.exe scouts org list --refresh
```

**macOS Terminal**

```sh
./.venv/bin/python scouts auth status
./.venv/bin/python scouts org list --refresh
```

If the first command reports `not_authenticated` or `expired`, use the Chrome sign-in command in the setup guide and check your status again before running the second command. Find the unit you serve in the organization list and copy its `orgGuid`. If multiple units share the same number, confirm which entry is yours before continuing.

## Fetch the roster

Replace `YOUR-ORG-GUID` with the value you copied. The `--refresh` option fetches a current roster from Scoutbook Plus.

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe scouts roster list --org YOUR-ORG-GUID --refresh
```

**macOS Terminal**

```sh
./.venv/bin/python scouts roster list --org YOUR-ORG-GUID --refresh
```

The output lists the youth in `result.members` and gives a total in `result.count`. These commands leave Scoutbook records unchanged. Keep the output private and follow your unit’s records-handling practices if you need to save it.

- If the CLI reports an authentication error, sign in again and retry.
- If it reports access denied, confirm you used the correct unit and ask the person who manages Scoutbook access for your unit to check your roster permissions.
- If no youth are listed and you expected to see members, verify the unit and your roster access in Scoutbook Plus.

## Identify active members

Use your unit’s membership rules to identify active youth. If your unit uses den assignment to mark active membership, check `denNumber` on each youth entry. Under that rule, a missing, null, or blank den number indicates an inactive member who remains on the Scoutbook roster.

Also exclude anyone whose Scoutbook **Renewal Status** is **Opted Out**. This applies to both youth and adult members, even when they have a den assignment or leadership position. A youth who meets both exclusion rules is counted once among excluded members. Adult leaders can serve at the pack level without a den assignment.

Check renewal status in Scoutbook for the unit. The CLI roster output omits renewal status, so `result.count` is the raw total. If you filter by den first, the count remains provisional until you check renewal status. Finish that check before using the roster for a unit activity.

## Build a unit-wide email list

Use Scoutbook to collect email addresses from three sources for the verified active roster.

- Every active leader's email.
- Every direct email listed for an active youth.
- Every email listed for a guardian linked to an active youth, even when that youth also has a direct email.

Combine all three lists, trim spaces around the addresses, and remove duplicate addresses regardless of capitalization. If a leader and guardian share an address, keep one copy. Check which members have no available contact address before using the list.
