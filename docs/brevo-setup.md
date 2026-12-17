# Set up the Brevo announcements integration

## Set up the account

Create the unit's announcement list in Brevo under CRM > Contacts > Lists. Configure the sender name, verified sender email, and reply-to address in the list settings. Set the numeric list ID in [brevo.json](../brevo.json).

Create a standard API key with Restricted access under Settings > SMTP & API > API Keys & MCP. Grant Contacts (All), Email campaigns (All), and Account (Read). These permissions support the planned roster and announcement workflows. See [Brevo API key permissions](https://help.brevo.com/hc/en-us/articles/40158277171474-About-API-key-permissions).

## Store the API key locally

In the `pack-tools` checkout, make a copy of `.env.example` named `.env` and open it in a local text editor. Paste the key between the double quotation marks on the `BREVO_API_KEY` line, preserving every character in the key. Save the file. The repository ignores `.env` so each volunteer can have their own credential. Keep the secret in your local copy and avoid pasting it into chat or command arguments. If you already use an OS or organizational secret store, you can instead expose the key to the script as the `BREVO_API_KEY` environment variable. The process environment takes precedence over the file.

Windows PowerShell, from the repository root:

```powershell
Copy-Item .env.example .env
notepad .env
```

macOS Terminal, from the repository root:

```sh
cp .env.example .env
open -e .env
```

If `.env` already exists, open it and edit the existing key instead of copying the template over it.

## Confirm your local configuration

Open the `.env` file in the root of your local `pack-tools` checkout. It should contain this line, with your actual Brevo API key replacing `YOUR_API_KEY_HERE`.

```dotenv
BREVO_API_KEY="YOUR_API_KEY_HERE"
```

Save the file as `.env` and leave `.env.example` as the blank template. Keep the key out of `brevo.json`.

Open [brevo.json](../brevo.json) and check that `listId` is the numeric ID of your unit's announcement list. Find this value in Brevo under CRM > Contacts > Lists. The repository already contains the originating unit's list ID. Volunteers using that same Brevo list can leave it as configured. Volunteers using a different unit's account must replace it with their own list ID. Maintain the list's sender name, sender email, reply-to address, and list name in Brevo.

## Verify the connection

Use Python 3.10 or later. See the [Python prerequisites in the Scouts CLI setup guide](scouts-cli-setup.md) if Python is missing.

Windows PowerShell:

```powershell
python scripts/brevo_announcements.py doctor
```

macOS Terminal:

```sh
python3 scripts/brevo_announcements.py doctor
```

The same command works for an AI agent with access to the local checkout. It reads the key automatically, checks the account, retrieves the list name and subscriber counts, and checks whether an active sender is available. If the agent's environment restricts outbound network access, allow the read-only command to reach `api.brevo.com` under the applicable permission policy.

### Expected successful result

The command returns a JSON object like this example. The list ID, list name, and counts will reflect your unit's Brevo account.

```json
{"status": "ready", "listId": 12, "listName": "Unit Announcements", "activeSenders": 1, "totalSubscribers": 64, "totalBlacklisted": 0}
```

Look for `"status": "ready"`, which indicates that Brevo accepted the key, the configured list was found, and the account has an active sender. Verify that the returned list ID and name are those of your intended announcement list. The example subscriber and blocklist counts are illustrative. Confirm the list-specific sender and reply-to settings in Brevo before creating a campaign.

### Results indicating misconfiguration

For example, a missing or empty API key produces the following output.

```json
{"status": "setup_required", "message": "Set BREVO_API_KEY in the local .env file or process environment. See docs/brevo-setup.md."}
```

A key that Brevo rejects may produce this output.

```json
{"status": "authentication_failed", "message": "Brevo rejected the API key. Verify it is active and has not expired."}
```

Other possible statuses and how to correct them are listed below.

| Status | What to check |
| --- | --- |
| `configuration_error` | Set `listId` in `brevo.json` to a positive integer. |
| `not_found` | Confirm the configured list exists in the Brevo account associated with the key. |
| `access_denied` | Check the API key's permissions and Brevo's authorized IP settings. |
| `sender_required` | Verify a sender in Brevo. The response will show `activeSenders` as zero. |
| `network_error` | Check your internet connection and the AI agent's network permissions. |
| `rate_limited` | Wait before retrying. |

After correcting the issue, rerun the same command. The connection check makes no changes to the account and sends no email.
