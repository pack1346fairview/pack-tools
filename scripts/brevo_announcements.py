#!/usr/bin/env python3
"""Access the configured Brevo announcements list."""

import argparse
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
API_URL = "https://api.brevo.com/v3"


class BrevoError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def load_api_key():
    key = os.environ.get("BREVO_API_KEY", "").strip()
    if key:
        return key
    path = ROOT / ".env"
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            name, separator, value = line.partition("=")
            if separator and name.strip() == "BREVO_API_KEY":
                key = value.strip()
                if len(key) >= 2 and key[0] == key[-1] and key[0] in ('"', "'"):
                    key = key[1:-1]
                if key:
                    return key
    raise BrevoError("setup_required", "Set BREVO_API_KEY in the local .env file or process environment. See docs/brevo-setup.md.")


def get_json(path, key):
    request = Request(API_URL + path, headers={"accept": "application/json", "api-key": key})
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        messages = {
            401: ("authentication_failed", "Brevo rejected the API key. Verify it is active and has not expired."),
            403: ("access_denied", "Brevo denied access. Check key permissions and authorized IP settings."),
            404: ("not_found", "The configured Brevo resource was not found. Verify the list ID and account."),
            429: ("rate_limited", "Brevo rate-limited the request. Wait before retrying."),
        }
        status, message = messages.get(error.code, ("api_error", f"Brevo returned HTTP {error.code}."))
        raise BrevoError(status, message) from error
    except (URLError, TimeoutError):
        raise BrevoError("network_error", "Could not reach Brevo. Check your connection and AI agent network permissions.") from None
    except ValueError:
        raise BrevoError("unexpected_response", "Brevo returned an unexpected response.") from None


def doctor():
    config = json.loads((ROOT / "brevo.json").read_text(encoding="utf-8-sig"))
    list_id = config.get("listId")
    if type(list_id) is not int or list_id <= 0:
        raise BrevoError("configuration_error", "Set listId to the numeric Brevo announcement list ID.")
    key = load_api_key()
    get_json("/account", key)
    contact_list = get_json(f"/contacts/lists/{list_id}", key)
    senders = get_json("/senders", key).get("senders", [])
    if contact_list.get("id") != list_id or not contact_list.get("name"):
        raise BrevoError("unexpected_response", "Brevo did not return the configured announcement list.")
    active_senders = sum(sender.get("active") is True for sender in senders)
    return {
        "status": "ready" if active_senders else "sender_required",
        "listId": list_id,
        "listName": contact_list["name"],
        "activeSenders": active_senders,
        "totalSubscribers": contact_list.get("totalSubscribers"),
        "totalBlacklisted": contact_list.get("totalBlacklisted"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Verify Brevo API access, the list, and available senders")
    parser.parse_args()
    try:
        result = doctor()
        print(json.dumps(result))
        return 0 if result["status"] == "ready" else 1
    except BrevoError as error:
        print(json.dumps({"status": error.status, "message": str(error)}), file=sys.stderr)
    except (OSError, ValueError, TypeError, AttributeError):
        print(json.dumps({"status": "setup_required", "message": "Check the local Brevo configuration and credential file."}), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
