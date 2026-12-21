"""Shared local credentials and roster input for membership workflows."""

import csv
import os


def read_secret(root, variable):
    value = os.environ.get(variable, "").strip()
    if value:
        return value
    path = root / ".env"
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            name, separator, value = line.partition("=")
            if separator and name.strip() == variable:
                value = value.strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                    value = value[1:-1]
                if value:
                    return value
    return ""


def read_email_roster(path):
    names_by_email = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != ["Name", "Email"]:
            raise ValueError("Use a CSV with exactly the Name and Email columns.")
        for row_number, row in enumerate(reader, start=2):
            name = (row.get("Name") or "").strip()
            email = (row.get("Email") or "").strip().casefold()
            if None in row or email.count("@") != 1 or any(character.isspace() for character in email) or not all(email.split("@")):
                raise ValueError(f"Row {row_number} must have a valid email address.")
            names_by_email.setdefault(email, set()).add(name)
    return {email: " / ".join(sorted(names - {""}, key=str.casefold)) for email, names in names_by_email.items()}
