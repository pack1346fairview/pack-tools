# Set up Groups.io committee synchronization

Use Groups.io to maintain the discussion group for the members of your unit's committee. The Scoutbook committee roster supplies the intended membership.

## Configure your Groups.io account

Create or identify the committee group in Groups.io. Sign in as an owner or moderator with access to view the member list, invite or add members, remove members, and review pending and banned members. Create an API key under [Account > Settings > API Keys](https://groups.io/settings/apikeys). A key inherits the account's group permissions.

Set `groupName` in [groups-io.json](../groups-io.json) to the full group email address. The repository is preconfigured for its originating unit. When adopting the tools for another unit, use your own group address.

## Store your key

Open the local `.env` file in the root of the `pack-tools` checkout. If that file does not exist, copy `.env.example` to `.env` first. Add the following line, replacing the placeholder string with your actual API key. Preserve existing entries, such as the Brevo credential.

```dotenv
GROUPS_IO_API_KEY="YOUR_API_KEY_HERE"
```

Save `.env`. It is ignored by Git. The tools also accept `GROUPS_IO_API_KEY` from the process environment, which takes precedence. Keep the key in your local environment and avoid putting it in chat or command arguments.

## Verify the connection

Use Python 3.10 or later and run the following from `pack-tools`.

Windows PowerShell:

```powershell
python scripts/groups_io.py doctor
```

macOS Terminal:

```sh
python3 scripts/groups_io.py doctor
```

A successful result resembles this example, with your group's address, ID, plan and current member count.

```json
{"status": "ready", "groupName": "example-committee@groups.io", "groupId": 123, "plan": "group_plan_basic", "additionMode": "invite", "memberCount": 1}
```

| Status | What to check |
| --- | --- |
| `setup_required` | Verify the key exists in `.env` and the configuration file is readable. |
| `authentication_failed` | Check that the key is correct and has not been revoked. |
| `access_denied` | Use the group owner or a moderator with membership-management permissions. |
| `group_not_found` or `group_mismatch` | Verify the full committee group address and account access. |
| `network_error` | Check internet access and your agent's permission to reach `groups.io`. |

Groups.io supports direct addition for paid Premium and Enterprise groups. A basic or trial group requires email invitations, and recipients must accept before becoming members. The script detects the group plan automatically and previews the applicable operation. See the [Groups.io API reference](https://groups.io/api).

## Preview committee synchronization

Follow the [Scoutbook roster guide](scoutbook-youth-roster.md) to export `committee-roster.csv`. For a test, supply a private CSV with the `Name,Email` header containing only the intended test recipients. The preview compares the entire supplied roster with the configured group. Use the appropriate group and roster for the operation.

Windows PowerShell:

```powershell
python scripts/groups_io.py sync preview --roster "C:\private\committee-roster.csv" --report "C:\private\groups-io-preview.md"
```

macOS Terminal:

```sh
python3 scripts/groups_io.py sync preview --roster "/path/to/private/committee-roster.csv" --report "/path/to/private/groups-io-preview.md"
```

The report shows six categories with counts and itemized details.

| Proposed action | Meaning |
| --- | --- |
| Directly add members | Eligible address absent from a group that permits direct additions. |
| Send membership invitations | Eligible address absent from a group that requires invitations. |
| Remove members | Existing member whose address is absent from the committee roster. |
| Retain members | Existing members on the committee roster. |
| Await membership confirmation | A pending application or locally recorded invitation or direct addition awaiting confirmation. |
| Skip or protect members | Group owners, the account used for synchronization, banned addresses, members without a usable role, or outstanding applications or invitations outside the roster. Review these separately. |

The report includes a plan ID for approval. Review the group address, each proposed membership change, and skipped members. Groups.io can notify members of admission or removal. Confirm that the recipients should receive these notices. The preview issues read-only API calls.

## Apply the approved plan

After reviewing the report, approve the specific plan. If using an AI agent, it must show the exact proposed changes and obtain your approval before using the plan ID. Use the same roster file and replace `YOUR-PLAN-ID` with the reviewed plan identifier.

Windows PowerShell:

```powershell
python scripts/groups_io.py sync apply --roster "C:\private\committee-roster.csv" --approve YOUR-PLAN-ID
```

macOS Terminal:

```sh
python3 scripts/groups_io.py sync apply --roster "/path/to/private/committee-roster.csv" --approve YOUR-PLAN-ID
```

The script recalculates the plan before any updates and requires a fresh approval if membership, roster or the detected addition mode changed. It verifies the group following the approved actions. A `synchronized` result means no further planned membership updates remain. `changes_pending` means there is an outstanding invitation, approval, or membership change to review.

Groups.io may hold invitation requests for its own review before delivering email. The script records these as awaiting Groups.io approval, so a submitted invitation may still be undelivered. Check the group's Invitations screen for its status.

Large invitation batches can hit the service's 20-invitation review threshold in a 24-hour period. See the [Groups.io FAQ](groups-io-faq.md#how-many-invitations-can-we-send-at-once) for how to verify partial results and continue on a later day.

The local ignored `.groups-io-pending.json` file records submitted or uncertain addition requests so rerunning from the same checkout does not automatically resend an invitation. Check Groups.io's Admin > Membership > Invitations screen to confirm outstanding invitations, particularly when using a different checkout. Cancel outdated invitations or handle declined and expired invitations there. If a local record is no longer current after reviewing the Invitations screen, remove the corresponding entry from the ignored pending file before preparing a new preview. Keep membership CSVs, reports and this local state out of Git. Group owners and the account used to synchronize are protected from automatic removal.
