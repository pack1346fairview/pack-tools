#!/usr/bin/env python3
"""Synchronize a committee roster with a Groups.io group."""

import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

if __package__:
    from .sync_common import read_email_roster, read_secret
else:
    from sync_common import read_email_roster, read_secret


ROOT = Path(__file__).resolve().parents[1]
API_URL = "https://groups.io/api/v1/"
PENDING_PATH = ROOT / ".groups-io-pending.json"
CATEGORIES = (
    ("add", "Directly add members"), ("invite", "Send membership invitations"),
    ("remove", "Remove members"), ("retain", "Retain members"),
    ("pending", "Await membership confirmation"), ("skip", "Skip or protect members"),
)


class GroupsError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def load_api_key():
    key = read_secret(ROOT, "GROUPS_IO_API_KEY")
    if not key:
        raise GroupsError("setup_required", "Set GROUPS_IO_API_KEY in the local .env file or process environment. See docs/groups-io-setup.md.")
    return key


def configured_group():
    config = json.loads((ROOT / "groups-io.json").read_text(encoding="utf-8-sig"))
    address = config.get("groupName", "")
    if isinstance(address, str):
        address = address.strip()
    if not isinstance(address, str) or address.count("@") != 1 or not address.lower().endswith("@groups.io") or not address.split("@")[0]:
        raise GroupsError("configuration_error", "Set groupName in groups-io.json to the full committee group email address.")
    return address.strip().casefold()


def api_request(endpoint, key, parameters=None, *, write=False):
    encoded = urlencode(parameters or {})
    headers = {"Accept": "application/json", "Authorization": f"Bearer {key}"}
    url = API_URL + endpoint
    body = encoded.encode("utf-8") if write else None
    if write:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif encoded:
        url += "?" + encoded
    try:
        with urlopen(Request(url, headers=headers, data=body), timeout=30) as response:
            raw = response.read()
            result = json.loads(raw) if raw else {}
    except HTTPError as error:
        try:
            details = json.load(error)
            error_type = details.get("type", "")
            extra = details.get("extra", "")
        except (ValueError, AttributeError):
            error_type, extra = "", ""
        if error_type == "pending_adds":
            raise GroupsError("pending_adds", "Groups.io requires review of these direct additions.") from error
        if error_type == "pending_invites":
            raise GroupsError("pending_invites", "Groups.io requires review before sending these invitations.") from error
        if error.code == 401 or error_type in ("not_logged_in", "invalid_api_key"):
            raise GroupsError("authentication_failed", "Groups.io rejected the API key. Check the key in .env and your account's API Keys settings.") from error
        if error.code == 403 or error_type in ("inadequate_permissions", "not_subscribed"):
            raise GroupsError("access_denied", "The key's account needs group owner or membership-management permissions.") from error
        if error.code == 429:
            raise GroupsError("rate_limited", "Groups.io rate-limited the request. Wait before making a new preview.") from error
        if error.code == 404 or error_type == "not_found":
            raise GroupsError("group_not_found", "Check the group address in groups-io.json and account access.") from error
        if extra in ("basic group", "trial group", "direct add in subgroup"):
            raise GroupsError("direct_add_unavailable", "Direct addition is unavailable for this group. Refresh the group preview.") from error
        raise GroupsError("api_error", f"Groups.io returned HTTP {error.code} ({error_type or 'unknown error'}). Check group settings.") from error
    except (URLError, TimeoutError):
        raise GroupsError("network_error", "Could not reach groups.io. Check the connection and agent network permissions.") from None
    except ValueError:
        raise GroupsError("unexpected_response", "Groups.io returned an unexpected response.") from None
    if not isinstance(result, dict) or result.get("object") == "error":
        raise GroupsError("unexpected_response", "Groups.io returned an unexpected response.")
    return result


def group_details(address, key):
    group = api_request("getgroup", key, {"group_name": address.split("@")[0]})
    if type(group.get("id")) is not int or group.get("email_address", "").casefold() != address:
        raise GroupsError("group_mismatch", "The API did not return the configured group email address.")
    perms = api_request("getperms", key, {"group_id": group["id"]})
    missing = [permission for permission in ("members_visible", "invite_members", "remove_members", "manage_pending_members", "ban_members")
               if perms.get(permission) is not True]
    if missing:
        raise GroupsError("access_denied", "The account lacks membership permissions: " + ", ".join(missing) + ". Use the group owner or a moderator with those permissions.")
    plan = group.get("plan")
    if plan not in ("group_plan_basic", "group_plan_premium", "group_plan_enterprise"):
        raise GroupsError("unexpected_response", "Groups.io did not return the group's subscription plan.")
    group["additionMode"] = "direct" if plan != "group_plan_basic" and not group.get("trial_group") and not group.get("parent_group_id") else "invite"
    return group


def list_members(group_id, key, member_type="members"):
    members = []
    seen_ids = set()
    seen_tokens = set()
    parameters = {"group_id": group_id, "type": member_type, "limit": 100}
    while True:
        page = api_request("getmembers", key, parameters)
        data = page.get("data") or []
        if not isinstance(data, list) or type(page.get("total_count")) is not int or type(page.get("has_more")) is not bool:
            raise GroupsError("unexpected_response", "Groups.io did not return a usable member list.")
        for member in data:
            member_id = member.get("id")
            if type(member_id) is not int or member_id in seen_ids or member.get("group_id") != group_id:
                raise GroupsError("group_changed", "The group changed during member retrieval. Run the preview again.")
            seen_ids.add(member_id)
            members.append(member)
        if not page["has_more"]:
            if len(members) != page["total_count"]:
                raise GroupsError("group_changed", "The group changed during member retrieval. Run the preview again.")
            return members
        token = page.get("next_page_token")
        if token is None or token in seen_tokens or not data:
            raise GroupsError("unexpected_response", "Groups.io did not provide a usable next page.")
        seen_tokens.add(token)
        parameters["page_token"] = token


def pending_state():
    if not PENDING_PATH.is_file():
        return {}
    return json.loads(PENDING_PATH.read_text(encoding="utf-8"))


def write_pending_state(state):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=PENDING_PATH.parent, delete=False) as file:
        temporary = Path(file.name)
    try:
        temporary.write_text(json.dumps(state, indent=2), encoding="utf-8")
        temporary.replace(PENDING_PATH)
    finally:
        temporary.unlink(missing_ok=True)


def member_address(member):
    return (member.get("email") or "").strip().casefold()


def member_entry(member):
    return {"name": member.get("full_name") or "", "email": member_address(member), "memberId": member["id"]}


def protected_member(member, user_id):
    return member.get("mod_status") == "sub_modstatus_owner" or member.get("user_id") == user_id


def index_members(members):
    indexed = {}
    for member in members:
        email = member_address(member)
        if not email or email.count("@") != 1 or email.endswith("@...") or email in indexed:
            raise GroupsError("unexpected_response", "A member's complete email is unavailable or duplicated. Verify the membership list in Groups.io.")
        indexed[email] = member
    return indexed


def build_plan(group, key, roster, user_id):
    group_id = group["id"]
    current = index_members(list_members(group_id, key))
    pending = index_members(list_members(group_id, key, "pending"))
    banned = index_members(list_members(group_id, key, "banned"))
    receipts = pending_state().get(str(group_id), {})
    plan = {"groupId": group_id, "groupName": group["email_address"], "additionMode": group["additionMode"],
            "rosterCount": len(roster), **{category: [] for category, _ in CATEGORIES}}
    for email, name in sorted(roster.items()):
        entry = {"name": name, "email": email}
        if email in current:
            plan["retain"].append({**entry, "memberId": current[email]["id"]})
        elif email in banned:
            plan["skip"].append({**entry, "reason": "Banned from the group"})
        elif email in pending:
            plan["pending"].append({**entry, "reason": "Pending membership application"})
        elif email in receipts:
            plan["pending"].append({**entry, "reason": receipts[email]["status"]})
        else:
            plan["add" if group["additionMode"] == "direct" else "invite"].append(entry)
    for email in sorted(current.keys() - roster.keys()):
        member = current[email]
        entry = member_entry(member)
        if protected_member(member, user_id):
            plan["skip"].append({**entry, "reason": "Group owner or account used for synchronization"})
        elif member.get("mod_status") not in ("sub_modstatus_none", "sub_modstatus_moderator"):
            plan["skip"].append({**entry, "reason": "Member role unavailable; review manually"})
        else:
            plan["remove"].append({**entry, "reason": "Not on the committee roster"})
    for email in sorted((pending.keys() | receipts.keys()) - roster.keys() - current.keys()):
        name = pending[email].get("full_name", "") if email in pending else receipts[email].get("name", "")
        plan["skip"].append({"name": name, "email": email, "reason": "Outstanding application or invitation outside the roster; review and cancel in Groups.io"})
    encoded = json.dumps(plan, sort_keys=True, separators=(",", ":")).encode("utf-8")
    plan["planId"] = hashlib.sha256(hashlib.sha256(key.encode()).digest() + encoded).hexdigest()
    return plan


def summary(plan):
    return {category: len(plan[category]) for category, _ in CATEGORIES}


def markdown_cell(value):
    return escape(str(value or "")).replace("|", "&#124;").replace("\n", " ").replace("\r", " ").replace("`", "&#96;")


def write_report(path, plan):
    path = path.resolve()
    if path.is_relative_to(ROOT) or not path.parent.is_dir():
        raise GroupsError("output_error", "Choose a private review report outside the repository in an existing folder.")
    lines = ["# Groups.io committee synchronization preview", "", f"**Group:** {markdown_cell(plan['groupName'])}", "",
             f"**Committee roster addresses:** {plan['rosterCount']}", "", "| Proposed action | Count |", "| --- | ---: |"]
    for category, title in CATEGORIES:
        lines.append(f"| {title} | {len(plan[category])} |")
    lines.extend(["", "Review the proposed changes. Groups.io may send membership notices or invitations when the approved plan is applied.", ""])
    for category, title in CATEGORIES:
        entries = plan[category]
        lines.extend([f"## {title} ({len(entries)})", ""])
        if entries:
            lines.extend(["| Name | Email | Reason |", "| --- | --- | --- |"])
            for entry in entries:
                lines.append("| " + " | ".join(markdown_cell(entry.get(field)) for field in ("name", "email", "reason")) + " |")
        else:
            lines.append("None.")
        lines.append("")
    lines.extend(["## Approval", "", f"Plan ID: `{plan['planId']}`", ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def apply_plan(plan, key, user_id):
    group_id = plan["groupId"]
    state = pending_state()
    receipts = state.setdefault(str(group_id), {})
    for category, endpoint in (("add", "directadd"), ("invite", "invite")):
        for entry in plan[category]:
            email = entry["email"]
            # Record an uncertain outcome before a write so a retry does not resend invitations.
            receipts[email] = {"name": entry["name"], "status": "Previous request outcome unverified; check Groups.io"}
            write_pending_state(state)
            try:
                result = api_request(endpoint, key, {"group_id": group_id, "emails": email}, write=True)
            except GroupsError as error:
                if category == "invite" and error.status == "pending_invites":
                    receipts[email]["status"] = "Invitation awaiting Groups.io approval"
                elif category == "add" and error.status == "pending_adds":
                    receipts[email]["status"] = "Direct addition awaiting Groups.io approval"
                else:
                    raise
            else:
                if result.get("errors"):
                    raise GroupsError("member_update_failed", "Groups.io reported a failed membership addition or invitation. Review it in Groups.io before retrying.")
                receipts[email]["status"] = "Invitation sent; awaiting acceptance" if category == "invite" else "Direct addition submitted; awaiting verification"
            write_pending_state(state)
    for entry in plan["remove"]:
        member = api_request("getmember", key, {"group_id": group_id, "member_info_id": entry["memberId"]})
        if member_address(member) != entry["email"] or protected_member(member, user_id) or member.get("mod_status") not in ("sub_modstatus_none", "sub_modstatus_moderator"):
            raise GroupsError("plan_changed", "A member's identity or role changed. Run a new preview.")
        api_request("removemember", key, {"group_id": group_id, "member_info_id": entry["memberId"]}, write=True)
    members = index_members(list_members(group_id, key))
    for email in list(receipts):
        if email in members:
            del receipts[email]
    write_pending_state(state)
    return members


def synchronize(args):
    key = load_api_key()
    group = group_details(configured_group(), key)
    user = api_request("getuser", key)
    user_id = user.get("id")
    if type(user_id) is not int:
        raise GroupsError("authentication_failed", "Could not verify the Groups.io account identity.")
    try:
        roster = read_email_roster(args.roster)
    except (OSError, ValueError) as error:
        raise GroupsError("invalid_roster", str(error)) from error
    plan = build_plan(group, key, roster, user_id)
    if args.sync_command == "preview":
        if args.report:
            write_report(args.report, plan)
            return {"status": "preview", "groupName": plan["groupName"], "additionMode": plan["additionMode"],
                    "rosterCount": plan["rosterCount"], "counts": summary(plan), "report": str(args.report.resolve()), "planId": plan["planId"]}
        return {"status": "preview", **plan}
    if args.approve != plan["planId"]:
        raise GroupsError("plan_changed", "The approved plan no longer matches. Run a fresh preview and obtain approval.")
    try:
        members = apply_plan(plan, key, user_id)
    except GroupsError as error:
        raise GroupsError(error.status, f"{error} Some approved changes may have completed. Run a fresh preview and review Groups.io before retrying.") from error
    still_present = [entry for entry in plan["remove"] if entry["email"] in members]
    if still_present:
        raise GroupsError("verification_failed", "Some removed members remain in the group. Run a fresh preview.")
    remaining = build_plan(group, key, roster, user_id)
    return {"status": "synchronized" if not any(remaining[c] for c in ("add", "invite", "remove", "pending")) else "changes_pending",
            "groupName": plan["groupName"], "groupMemberCount": len(members),
            "added": sum(entry["email"] in members for entry in plan["add"]), "invitationsSubmitted": len(plan["invite"]),
            "removed": len(plan["remove"]), "remaining": summary(remaining)}


def doctor():
    key = load_api_key()
    group = group_details(configured_group(), key)
    members = list_members(group["id"], key)
    return {"status": "ready", "groupName": group["email_address"], "groupId": group["id"],
            "plan": group["plan"], "additionMode": group["additionMode"], "memberCount": len(members)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Check API credentials, group and membership permissions")
    sync = commands.add_parser("sync", help="Preview and apply committee membership changes")
    operations = sync.add_subparsers(dest="sync_command", required=True)
    for operation in ("preview", "apply"):
        command = operations.add_parser(operation)
        command.add_argument("--roster", type=Path, required=True)
        if operation == "preview":
            command.add_argument("--report", type=Path)
        else:
            command.add_argument("--approve", required=True)
    args = parser.parse_args()
    try:
        result = doctor() if args.command == "doctor" else synchronize(args)
        print(json.dumps(result, indent=2))
        return 0
    except GroupsError as error:
        print(json.dumps({"status": error.status, "message": str(error)}), file=sys.stderr)
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        print(json.dumps({"status": "setup_required", "message": "Check local Groups.io configuration, credentials, and roster or report paths."}), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
