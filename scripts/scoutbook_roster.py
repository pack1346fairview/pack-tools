#!/usr/bin/env python3
"""Check Scoutbook access and export read-only roster reports."""

import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parents[1]
SCOUTS_CLI = ROOT.parent / "scouts-cli"


class WorkflowError(Exception):
    def __init__(self, status, message, exit_code=1):
        super().__init__(message)
        self.status = status
        self.exit_code = exit_code


def emit(data, stream=None):
    print(json.dumps(data), file=stream)


def require_checkout():
    if not all((SCOUTS_CLI / item).is_file() for item in ("bootstrap", "scouts", "scouts_cli/__init__.py")):
        raise WorkflowError("setup_required", "Clone the official scouts-cli repository alongside pack-tools and follow docs/scouts-cli-setup.md.")


def session_status(auth):
    info = auth.get_token_info()
    if not info:
        return "not_authenticated"
    return "expired" if info.get("is_expired") else "authenticated"


def sign_in_required(status):
    return WorkflowError(status, "Run this script with login, complete Scoutbook sign-in in Chrome if prompted, then rerun the original command.", 2)


def doctor():
    check = subprocess.run([sys.executable, str(SCOUTS_CLI / "bootstrap")], capture_output=True, text=True)
    try:
        result = json.loads(check.stdout)
        return {"ready": check.returncode == 0 and result["ready"], "failedChecks": [
            item["name"] for item in result["checks"] if item["status"] == "fail"
        ]}
    except (ValueError, KeyError, TypeError) as error:
        raise WorkflowError("setup_required", "Scouts CLI prerequisites check did not return a usable result. Run its bootstrap script directly.") from error


def text(value):
    return str(value or "").strip()


def unit_number(value):
    number = text(value)
    return (number.lstrip("0") or "0") if number.isdecimal() else number.casefold()


def selected_unit(organizations, config, requested_guid):
    guid = text(requested_guid or config.get("orgGuid")).casefold()
    matches = [
        unit for unit in organizations
        if text(unit.get("orgGuid"))
        and (not guid or text(unit.get("orgGuid")).casefold() == guid)
        and (requested_guid or (
            text(unit.get("unitType")).casefold() == text(config["unitType"]).casefold()
            and unit_number(unit.get("unitNumber")) == unit_number(config["unitNumber"])
        ))
    ]
    if len(matches) != 1:
        raise WorkflowError("unit_unresolved", f"Found {len(matches)} matching units. Check your Scoutbook access and unit configuration.")
    return matches[0]


def name(member):
    return text(member.get("personFullName")) or " ".join(
        part for key in ("firstName", "lastName") if (part := text(member.get(key)))
    )


def classify(client, guid, member, group, exclude_unassigned, missing_renewal_status="pending", include_den_chiefs=False):
    positions = member.get("positions") or []
    den_chief = group == "youth" and include_den_chiefs and any(
        text(position.get("position")).casefold() == "den chief" for position in positions
    )
    no_den = group == "youth" and exclude_unassigned and not den_chief and not any(text(p.get("denNumber")) for p in positions)
    person_guid = text(member.get("personGuid"))
    registrations = client.get_membership_registrations(person_guid, org_guid=guid, statuses=["current"]) if person_guid else []
    if not isinstance(registrations, list):
        raise WorkflowError("unexpected_response", "Scoutbook returned an unexpected membership registration response.")
    statuses = {
        text(reg.get("renewalStatus")).casefold() for reg in registrations
        if text(reg.get("organizationGuid")).casefold() == guid.casefold()
    }
    reasons = []
    if no_den:
        reasons.append("No den assignment")
    if "opted out" in statuses:
        reasons.append("Renewal status: Opted Out")
    if reasons:
        return "inactive", " / ".join(reasons)
    if den_chief:
        return "active", ""
    if not statuses or "" in statuses:
        if missing_renewal_status == "exclude":
            return "inactive", "No usable renewal status on current unit registration"
        return "pending", "Pending renewal verification: no usable status on current unit registration"
    return "active", ""


def roster(client, guid, config):
    groups = {}
    for group, fetch in (("youth", client.get_roster), ("adult", client.get_adults)):
        members = fetch(guid).get("users")
        if not isinstance(members, list):
            raise WorkflowError("unexpected_response", f"Scoutbook did not return a usable {group} roster.")
        groups[group] = {"active": [], "inactive": [], "pending": []}
        for member in members:
            state, reason = classify(
                client, guid, member, group,
                config.get("excludeYouthWithoutDen", False),
                config.get("missingRenewalStatus", "pending"),
                config.get("includeDenChiefs", False),
            )
            if group == "adult":
                position_reason = adult_position_exclusion_reason(member, config)
                if position_reason:
                    reason = " / ".join(part for part in (reason, position_reason) if part)
                    state = "inactive"
            groups[group][state].append((member, reason))
    return groups


ADULT_POSITION_SETTINGS = {
    "executive officer": "includeExecutiveOfficerIn",
    "unit scouter reserve": "includeUnitScouterReserveIn",
}


def excluded_adult_positions(member, config, roster_name):
    positions = {text(position.get("position")).casefold() for position in member.get("positions") or []}
    return [position for position, setting in ADULT_POSITION_SETTINGS.items()
            if position in positions and not config.get(setting + roster_name, True)]


def adults_for_roster(adults, config, roster_name):
    return [member for member in adults if not excluded_adult_positions(member, config, roster_name)]


def adult_position_exclusion_reason(member, config):
    committee = excluded_adult_positions(member, config, "Committee")
    whole_pack = excluded_adult_positions(member, config, "WholePack")
    if not committee or not whole_pack:
        return ""
    return "Position excluded from both leadership rosters: " + ", ".join(position.title() for position in sorted(set(committee + whole_pack)))


def export_rows(client, guid, groups, config=None):
    config = config or {}
    adults = [member for member, _ in groups["adult"]["active"]]
    youth = [member for member, _ in groups["youth"]["active"]]
    committee = [
        (name(member), text(member.get("email"))) for member in adults_for_roster(adults, config, "Committee")
        if name(member) and any(text(p.get("position")) for p in member.get("positions") or [])
    ]
    pack_adults = adults_for_roster(adults, config, "WholePack")
    active_youth_ids = {text(member.get("userId")) for member in youth} - {""}
    links = client.get_parents(guid)
    if not isinstance(links, list):
        raise WorkflowError("unexpected_response", "Scoutbook did not return usable guardian links.")
    guardians = [link.get("parentInformation") or {} for link in links if text(link.get("youthUserId")) in active_youth_ids]
    contacts = {}
    for member in [*pack_adults, *youth, *guardians]:
        email = text(member.get("email"))
        if email:
            _, names = contacts.setdefault(email.casefold(), (email, set()))
            if member_name := name(member):
                names.add(member_name)
    whole_pack = [(" / ".join(sorted(names, key=str.casefold)), email) for email, names in contacts.values()]
    inactive = [
        (name(member), text(member.get("email")), reason)
        for group in groups.values() for state in ("inactive", "pending") for member, reason in group[state]
    ]
    return {
        "committee-roster.csv": (("Name", "Email"), committee),
        "whole-pack-email-roster.csv": (("Name", "Email"), whole_pack),
        "inactive-members.csv": (("Name", "Email", "Reason"), inactive),
    }


def write_csv(path, header, rows):
    def safe_cell(value):
        return "'" + value if value.startswith(("=", "+", "-", "@", "\t", "\r", "\n")) else value

    with NamedTemporaryFile(mode="w", encoding="utf-8-sig", newline="", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
    try:
        with temporary.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(header)
            writer.writerows(tuple(map(safe_cell, row)) for row in sorted(rows, key=lambda row: tuple(v.casefold() for v in row)))
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def run(args):
    require_checkout()
    sys.path.insert(0, str(SCOUTS_CLI))
    from scouts_cli.client.auth import ScoutingAuth
    from scouts_cli.client.errors import AuthenticationError, AuthorizationError, BrowserAuthError, RateLimitError, ScoutingError

    auth = ScoutingAuth()
    if args.command == "doctor":
        result = doctor()
        result["session"] = session_status(auth)
        emit(result)
        return 1 if not result["ready"] else (0 if result["session"] == "authenticated" else 2)
    if args.command == "login":
        try:
            auth.login_with_browser()
        except (AuthenticationError, BrowserAuthError) as error:
            raise sign_in_required("login_incomplete") from error
        emit({"session": session_status(auth)})
        return 0

    status = session_status(auth)
    if status != "authenticated":
        raise sign_in_required(status)
    os.environ["SCOUTS_NO_BROWSER"] = "1"
    from requests.exceptions import RequestException
    from scouts_cli.client.scouting_client import ScoutingClient
    from scouts_cli.commands.org import OrgCommands

    config = json.loads((ROOT / "scoutbook-unit.json").read_text(encoding="utf-8"))
    if not text(config["unitType"]) or not text(config["unitNumber"]) or not isinstance(config.get("excludeYouthWithoutDen", False), bool):
        raise WorkflowError("configuration_error", "Set a unit type and number, and use true or false for excludeYouthWithoutDen.")
    if config.get("missingRenewalStatus", "pending") not in ("exclude", "pending"):
        raise WorkflowError("configuration_error", "Set missingRenewalStatus to exclude or pending.")
    if not isinstance(config.get("includeDenChiefs", False), bool):
        raise WorkflowError("configuration_error", "Set includeDenChiefs to true or false.")
    for prefix in ADULT_POSITION_SETTINGS.values():
        for roster_name in ("Committee", "WholePack"):
            setting = prefix + roster_name
            if not isinstance(config.get(setting, True), bool):
                raise WorkflowError("configuration_error", f"Set {setting} to true or false.")
    if args.command == "export":
        destination = args.output_dir.resolve()
        if not destination.is_dir() or destination.is_relative_to(ROOT) or destination.is_relative_to(SCOUTS_CLI):
            raise WorkflowError("output_error", "Choose an existing private output folder outside the Git repositories.")
        args.output_dir = destination
    try:
        client = ScoutingClient()
        # Organization discovery can suppress API errors while gathering context.
        user_id = auth.get_token_info().get("uid")
        if user_id:
            client.get_person_profile(user_id)
        unit = selected_unit(OrgCommands(client).list_orgs(refresh=True)["organizations"], config, args.org_guid)
        guid = unit["orgGuid"]
        groups = roster(client, guid, config)
        exports = export_rows(client, guid, groups, config) if args.command == "export" else {}
    except AuthenticationError as error:
        raise sign_in_required("authentication_failed") from error
    except AuthorizationError as error:
        raise WorkflowError("access_denied", "Scoutbook denied access. Confirm your account has roster and registration access for this unit.") from error
    except RateLimitError as error:
        raise WorkflowError("rate_limited", "Scoutbook rate-limited the request. Wait before retrying.") from error
    except RequestException as error:
        raise WorkflowError("network_error", "Could not reach the Scoutbook API. Check your connection and the agent's network permissions.") from error
    except ScoutingError as error:
        raise WorkflowError("scoutbook_error", f"Scoutbook returned {type(error).__name__}. No CSV was updated.") from error

    report = {"unit": f'{unit["unitType"]} {unit["unitNumber"]}'}
    for group, states in groups.items():
        report[group] = {state: len(members) for state, members in states.items()}
    if exports:
        report["files"] = {}
        for filename, (header, rows) in exports.items():
            write_csv(args.output_dir / filename, header, rows)
            report["files"][filename] = len(rows)
    emit(report)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Check local prerequisites and the cached session")
    commands.add_parser("login", help="Start or refresh the Scoutbook session using Chrome")
    for command, help_text in (("counts", "Count roster members"), ("export", "Export committee, unit email, and inactive review CSVs")):
        subparser = commands.add_parser(command, help=help_text)
        subparser.add_argument("--org-guid", help="Select a different verified unit for this run")
        if command == "export":
            subparser.add_argument("--output-dir", required=True, type=Path, help="Existing private destination folder")
    try:
        return run(parser.parse_args())
    except WorkflowError as error:
        emit({"status": error.status, "message": str(error)}, sys.stderr)
        return error.exit_code
    except ImportError:
        emit({"status": "setup_required", "message": "Use the Python environment set up for scouts-cli and run doctor."}, sys.stderr)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        emit({"status": "workflow_error", "message": f"Could not complete the operation ({type(error).__name__}). Check the setup guide, unit configuration, and destination folder."}, sys.stderr)
    except KeyboardInterrupt:
        return 130
    return 1


if __name__ == "__main__":
    sys.exit(main())
