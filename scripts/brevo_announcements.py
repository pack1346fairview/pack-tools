#!/usr/bin/env python3
"""Access the configured Brevo announcements list."""

import argparse
import csv
import hashlib
from html import escape
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import quote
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


def request_json(path, key, payload=None):
    headers = {"accept": "application/json", "api-key": key}
    body = None
    if payload is not None:
        headers["content-type"] = "application/json"
        body = json.dumps(payload).encode("utf-8")
    request = Request(API_URL + path, data=body, headers=headers)
    try:
        with urlopen(request, timeout=30) as response:
            contents = response.read()
            return json.loads(contents) if contents else {}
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


def configured_list_id():
    config = json.loads((ROOT / "brevo.json").read_text(encoding="utf-8-sig"))
    list_id = config.get("listId")
    if type(list_id) is not int or list_id <= 0:
        raise BrevoError("configuration_error", "Set listId to the numeric Brevo announcement list ID.")
    return list_id


def get_list(list_id, key):
    contact_list = request_json(f"/contacts/lists/{list_id}", key)
    if contact_list.get("id") != list_id or not contact_list.get("name"):
        raise BrevoError("unexpected_response", "Brevo did not return the configured announcement list.")
    return contact_list


def doctor():
    list_id = configured_list_id()
    key = load_api_key()
    request_json("/account", key)
    contact_list = get_list(list_id, key)
    senders = request_json("/senders", key).get("senders", [])
    active_senders = sum(sender.get("active") is True for sender in senders)
    return {
        "status": "ready" if active_senders else "sender_required",
        "listId": list_id,
        "listName": contact_list["name"],
        "activeSenders": active_senders,
        "totalSubscribers": contact_list.get("totalSubscribers"),
        "totalBlacklisted": contact_list.get("totalBlacklisted"),
    }


def read_roster(path):
    names_by_email = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != ["Name", "Email"]:
            raise BrevoError("invalid_roster", "Use a CSV with exactly the Name and Email columns.")
        for row_number, row in enumerate(reader, start=2):
            name = (row.get("Name") or "").strip()
            email = (row.get("Email") or "").strip().casefold()
            if None in row or email.count("@") != 1 or any(character.isspace() for character in email) or not all(email.split("@")):
                raise BrevoError("invalid_roster", f"Row {row_number} must have a valid email address.")
            names_by_email.setdefault(email, set()).add(name)
    return {email: " / ".join(sorted(names - {""}, key=str.casefold)) for email, names in names_by_email.items()}


def list_contacts(list_id, key):
    contacts = {}
    offset = 0
    while True:
        result = request_json(f"/contacts/lists/{list_id}/contacts?limit=500&offset={offset}", key)
        page = result.get("contacts")
        count = result.get("count")
        if not isinstance(page, list) or type(count) is not int:
            raise BrevoError("unexpected_response", "Brevo did not return a usable contact list.")
        for contact in page:
            contact_id = contact.get("id")
            if type(contact_id) is not int or contact_id in contacts:
                raise BrevoError("list_changed", "The contact list changed while reading it. Run the preview again.")
            contacts[contact_id] = contact
        offset += len(page)
        if offset == count:
            return list(contacts.values())
        if offset > count or not page:
            raise BrevoError("list_changed", "The contact list changed while reading it. Run the preview again.")


def find_contact(email, key):
    try:
        return request_json(f"/contacts/{quote(email, safe='')}", key)
    except BrevoError as error:
        if error.status != "not_found":
            raise
        return None


def suppression_reason(contact, list_id):
    if contact.get("emailBlacklisted") is not False:
        return "Email blocklisted or subscription status unavailable"
    if list_id in (contact.get("listUnsubscribed") or []):
        return "Unsubscribed from announcement list"
    return None


def contact_name(contact):
    attributes = contact.get("attributes") or {}
    first = attributes.get("FIRSTNAME") or attributes.get("FNAME") or attributes.get("FIRST_NAME") or ""
    last = attributes.get("LASTNAME") or attributes.get("LNAME") or attributes.get("LAST_NAME") or ""
    return " ".join(part for part in (first, last) if part)


def name_attributes(name, available):
    first_key = next((key for key in ("FIRSTNAME", "FNAME", "FIRST_NAME") if key in available), None)
    last_key = next((key for key in ("LASTNAME", "LNAME", "LAST_NAME") if key in available), None)
    if not name or not first_key:
        return {}
    if " / " in name or not last_key or " " not in name:
        return {first_key: name}
    first, last = name.rsplit(" ", 1)
    return {first_key: first, last_key: last}


def build_plan(list_id, key, roster):
    contact_list = get_list(list_id, key)
    if contact_list.get("dynamicList"):
        raise BrevoError("configuration_error", "Choose a static announcement list for synchronization.")
    plan = {"listId": list_id, "listName": contact_list["name"], "rosterCount": len(roster),
            "create": [], "add": [], "remove": [], "retain": [], "skip": []}
    current = {}
    for contact in list_contacts(list_id, key):
        email = (contact.get("email") or "").strip().casefold()
        if not email:
            plan["skip"].append({"contactId": contact["id"], "reason": "Contact has no email address"})
            continue
        if email in current:
            raise BrevoError("unexpected_response", "Brevo returned duplicate email addresses in the announcement list.")
        current[email] = contact
    available = None
    for email, name in sorted(roster.items()):
        contact = current.get(email)
        if contact is None:
            contact = find_contact(email, key)
        entry = {"name": name, "email": email}
        if contact is None:
            if available is None:
                available = {attribute["name"] for attribute in request_json("/contacts/attributes", key)["attributes"]
                             if attribute.get("type") == "text"}
            plan["create"].append({**entry, "attributes": name_attributes(name, available)})
            continue
        entry["contactId"] = contact["id"]
        reason = suppression_reason(contact, list_id)
        if reason:
            plan["skip"].append({**entry, "reason": reason})
        elif email in current:
            plan["retain"].append(entry)
        elif list_id in (contact.get("listIds") or []):
            raise BrevoError("list_changed", "The contact list changed while preparing the preview. Run it again.")
        else:
            plan["add"].append(entry)
    for email in sorted(current.keys() - roster.keys()):
        contact = current[email]
        entry = {"name": contact_name(contact), "email": email, "contactId": contact["id"]}
        reason = suppression_reason(contact, list_id)
        if reason:
            plan["skip"].append({**entry, "reason": reason})
        else:
            plan["remove"].append(entry)
    plan["skip"].sort(key=lambda entry: (entry.get("email", ""), entry.get("contactId", 0)))
    # Bind approval to the exact plan and the credential used to identify the account.
    encoded = json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()
    plan["planId"] = hashlib.sha256(hashlib.sha256(key.encode()).digest() + encoded).hexdigest()
    return plan


def update_list_membership(list_id, key, operation, entry):
    contact = find_contact(entry["email"], key)
    if contact is None or contact.get("id") != entry["contactId"] or suppression_reason(contact, list_id):
        raise BrevoError("plan_changed", "A contact or subscription changed. Run a fresh preview.")
    already_member = list_id in (contact.get("listIds") or [])
    if already_member != (operation == "remove"):
        raise BrevoError("plan_changed", "A contact's list membership changed. Run a fresh preview.")
    result = request_json(f"/contacts/lists/{list_id}/contacts/{operation}", key, {"emails": [entry["email"]]})
    outcome = result.get("contacts") or result
    if outcome.get("failure"):
        raise BrevoError("update_failed", "Brevo reported a failed list membership update. Run a fresh preview.")


def apply_plan(plan, key):
    list_id = plan["listId"]
    for entry in plan["create"]:
        if find_contact(entry["email"], key) is not None:
            raise BrevoError("plan_changed", "A contact was created after approval. Run a fresh preview.")
        request_json("/contacts", key, {"email": entry["email"], "attributes": entry["attributes"],
                                        "listIds": [list_id], "updateEnabled": False})
    for operation in ("add", "remove"):
        for entry in plan[operation]:
            update_list_membership(list_id, key, operation, entry)


PLAN_CATEGORIES = (
    ("create", "Create new contacts and add to list"),
    ("add", "Add existing contacts to list"),
    ("remove", "Remove contacts from list"),
    ("retain", "Retain existing list members"),
    ("skip", "Skip contacts"),
)


def plan_summary(plan):
    return {category: len(plan[category]) for category, _ in PLAN_CATEGORIES}


def markdown_cell(value):
    return escape(str(value or "")).replace("|", "&#124;").replace("\n", " ").replace("\r", " ").replace("`", "&#96;")


def write_preview_report(path, plan):
    path = path.resolve()
    if path.is_relative_to(ROOT) or not path.parent.is_dir():
        raise BrevoError("output_error", "Choose a private review report path outside the repository in an existing folder.")
    lines = [
        "# Brevo announcement list synchronization preview", "",
        f"**List:** {markdown_cell(plan['listName'])} (ID {plan['listId']})", "",
        f"**Eligible addresses in source roster:** {plan['rosterCount']}", "",
        "## Proposed changes", "",
        "| Action | Contacts |", "| --- | ---: |",
    ]
    for category, title in PLAN_CATEGORIES:
        lines.append(f"| {title} | {len(plan[category])} |")
    lines.extend(["", "No changes have been applied. Review each proposed action below and confirm consent for new subscribers before approving.", ""])
    for category, title in PLAN_CATEGORIES:
        entries = plan[category]
        lines.extend([f"## {title} ({len(entries)})", ""])
        if not entries:
            lines.extend(["None.", ""])
            continue
        lines.extend(["| Name | Email | Details |", "| --- | --- | --- |"])
        for entry in entries:
            details = entry.get("reason", "")
            if category == "create" and entry.get("attributes"):
                details = ", ".join(f"{field}={value}" for field, value in entry["attributes"].items())
            if not details and category == "remove":
                details = "No longer in eligible roster"
            name = entry.get("name") or (f"Contact {entry['contactId']}" if "contactId" in entry else "")
            lines.append(f"| {markdown_cell(name)} | {markdown_cell(entry.get('email'))} | {markdown_cell(details)} |")
        lines.append("")
    lines.extend(["## Approval", "", "Approve this specific plan only after reviewing the additions, removals, and skipped contacts.", "", f"Plan ID: `{plan['planId']}`", ""])
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
    try:
        temporary.write_text("\n".join(lines), encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def synchronize(args):
    list_id = configured_list_id()
    key = load_api_key()
    roster = read_roster(args.roster)
    plan = build_plan(list_id, key, roster)
    if args.approve is None:
        if args.report:
            write_preview_report(args.report, plan)
            return {"status": "preview", "listId": list_id, "listName": plan["listName"],
                    "rosterCount": plan["rosterCount"], "counts": plan_summary(plan),
                    "report": str(args.report.resolve()), "planId": plan["planId"]}
        return {"status": "preview", **plan}
    if args.approve != plan["planId"]:
        raise BrevoError("plan_changed", "The approved plan no longer matches. Run a new preview and obtain approval.")
    try:
        apply_plan(plan, key)
        remaining = build_plan(list_id, key, roster)
    except BrevoError as error:
        raise BrevoError(error.status, f"{error} Some approved changes may have completed. Run a fresh preview before retrying.") from error
    if any(remaining[operation] for operation in ("create", "add", "remove")):
        raise BrevoError("verification_failed", "The list does not yet match the approved changes. Run a fresh preview before retrying.")
    return {"status": "synchronized", "listId": list_id, "listName": plan["listName"],
            "created": len(plan["create"]), "added": len(plan["add"]), "removed": len(plan["remove"]),
            "retained": len(remaining["retain"]), "skipped": len(remaining["skip"])}


def verified_recipients(list_id, key, roster_path):
    roster = read_roster(roster_path)
    contacts = list_contacts(list_id, key)
    addresses = {(contact.get("email") or "").strip().casefold() for contact in contacts}
    if not roster or addresses != roster.keys() or any(suppression_reason(contact, list_id) for contact in contacts):
        raise BrevoError("recipients_changed", "Current list membership or subscription status differs from the approved recipient roster. Review the list before sending.")
    return len(addresses)


def campaign_status(campaign_id, key):
    campaign = request_json(f"/emailCampaigns/{campaign_id}", key)
    stats = (campaign.get("statistics") or {}).get("globalStats") or {}
    return {"campaignId": campaign_id, "status": campaign.get("status"), "subject": campaign.get("subject"),
            "sent": stats.get("sent"), "delivered": stats.get("delivered"), "hardBounces": stats.get("hardBounces")}


def campaign(args):
    key = load_api_key()
    if args.campaign_command == "status":
        return campaign_status(args.campaign_id, key)
    list_id = configured_list_id()
    contact_list = get_list(list_id, key)
    count = verified_recipients(list_id, key, args.roster)
    if args.campaign_command == "draft":
        senders = [sender for sender in request_json("/senders", key).get("senders", [])
                   if sender.get("active") is True and (args.sender_id is None or sender["id"] == args.sender_id)]
        if len(senders) != 1:
            raise BrevoError("sender_required", "Select exactly one active Brevo sender using --sender-id.")
        html_content = "<p>" + escape(args.text).replace("\n", "<br>") + "</p>"
        result = request_json("/emailCampaigns", key, {
            "name": args.subject, "subject": args.subject, "sender": {"id": senders[0]["id"]},
            "htmlContent": html_content, "recipients": {"listIds": [list_id]},
        })
        return {"status": "drafted", "campaignId": result["id"], "listId": list_id,
                "listName": contact_list["name"], "recipientCount": count, "subject": args.subject,
                "message": args.text}
    draft = request_json(f"/emailCampaigns/{args.campaign_id}", key)
    recipients = draft.get("recipients") or {}
    if draft.get("status") != "draft" or recipients.get("lists") != [list_id] or recipients.get("segments") or recipients.get("exclusionLists"):
        raise BrevoError("campaign_changed", "The campaign is not an unsent draft addressed solely to the configured list.")
    request_json(f"/emailCampaigns/{args.campaign_id}/sendNow", key, {})
    return {"status": "send_requested", "campaignId": args.campaign_id, "listId": list_id,
            "listName": contact_list["name"], "recipientCount": count, "subject": draft.get("subject")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Verify Brevo API access, the list, and available senders")
    sync = commands.add_parser("sync", help="Preview and apply approved roster synchronization")
    sync_commands = sync.add_subparsers(dest="sync_command", required=True)
    for operation in ("preview", "apply"):
        subparser = sync_commands.add_parser(operation)
        subparser.add_argument("--roster", type=Path, required=True, help="Private Name,Email CSV of eligible contacts")
        if operation == "apply":
            subparser.add_argument("--approve", required=True, help="Plan ID explicitly approved by the volunteer")
        else:
            subparser.add_argument("--report", type=Path, help="Private Markdown review report path")
            subparser.set_defaults(approve=None)
    campaign_parser = commands.add_parser("campaign", help="Draft, send or check a plain-text announcement")
    campaign_commands = campaign_parser.add_subparsers(dest="campaign_command", required=True)
    draft = campaign_commands.add_parser("draft")
    draft.add_argument("--roster", type=Path, required=True, help="Approved recipient roster CSV")
    draft.add_argument("--subject", required=True)
    draft.add_argument("--text", required=True)
    draft.add_argument("--sender-id", type=int)
    send = campaign_commands.add_parser("send")
    send.add_argument("--roster", type=Path, required=True, help="Approved recipient roster CSV")
    send.add_argument("--campaign-id", type=int, required=True)
    status = campaign_commands.add_parser("status")
    status.add_argument("--campaign-id", type=int, required=True)
    args = parser.parse_args()
    try:
        if args.command == "doctor":
            result = doctor()
        elif args.command == "sync":
            result = synchronize(args)
        else:
            result = campaign(args)
        print(json.dumps(result, indent=2))
        return 1 if result["status"] == "sender_required" else 0
    except BrevoError as error:
        print(json.dumps({"status": error.status, "message": str(error)}), file=sys.stderr)
    except (OSError, ValueError, TypeError, AttributeError):
        print(json.dumps({"status": "setup_required", "message": "Check the local Brevo configuration and credential file."}), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
