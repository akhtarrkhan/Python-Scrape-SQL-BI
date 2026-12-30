"""Checks an incident CSV. No database or web code here, so it is easy to test."""

import csv
import io
import ipaddress
import re
from datetime import date, datetime

COLUMNS = [
    "entity_name", "entity_address", "no_grievance", "incident_id", "incident_date",
    "entity_id", "login_area", "country", "fraud_type", "review_status",
    "entity_pincode", "entity_city", "ip_address",
]
FRAUD_TYPES = ["Recruiter Impersonation", "Credential Phishing",
               "Payment Solicitation", "Fake Job Posting"]
REVIEW_STATUSES = ["Reported", "Under Review", "Closed"]
CITY_SPELLINGS = {"delhi": "New Delhi", "newdelhi": "New Delhi", "new delhi": "New Delhi"}

# First two digits of the pincodes expected for each city.
CITY_PINCODES = {"New Delhi": "11", "Mumbai": "40", "Chennai": "60",
                 "Kolkata": "70", "Hyderabad": "50", "Lucknow": "22"}

# The real maximum in the source PDF is 13. Anything over this is almost certainly
# a phone number that landed in the wrong column.
MAX_GRIEVANCES = 1000


class FileError(Exception):
    """The whole file is unusable, so there is no point checking its rows."""


def read_csv(content: bytes) -> list[dict]:
    """Turn the uploaded bytes into a list of rows, or raise FileError."""
    if not content.strip():
        raise FileError("The file is empty.")
    if b"\x00" in content:
        raise FileError("This isn't a CSV file. In Excel, use Save As and pick CSV UTF-8.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("cp1252", errors="replace")  # Excel's older CSV format

    reader = csv.DictReader(io.StringIO(text, newline=""))
    try:
        headers = [(h or "").strip().lower() for h in reader.fieldnames or []]
        missing = [c for c in COLUMNS if c not in headers]
        if missing:
            raise FileError("Missing columns: " + ", ".join(missing))
        if len(set(headers)) != len(headers):
            raise FileError("Two columns have the same name.")
        reader.fieldnames = headers
        rows = list(reader)
    except csv.Error as error:
        raise FileError(f"The file couldn't be read as a CSV: {error}")
    if not rows:
        raise FileError("The file has headings but no rows.")
    return rows


def parse_date(text: str) -> date | None:
    # Excel in Ireland rewrites 2017-11-26 as 26/11/2017, so accept both.
    for pattern in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            pass
    return None


def match_option(text: str, options: list[str]) -> str | None:
    """Match without caring about capitals, and return the standard spelling."""
    return next((o for o in options if o.lower() == text.lower()), None)


def check_row(raw: dict) -> tuple[dict, list[str], list[str]]:
    """Return the cleaned row, its errors (reject it) and warnings (load, but flag it)."""
    errors, warnings = [], []
    if None in raw or any(raw.get(c) is None for c in COLUMNS):
        return {}, ["Wrong number of columns in this row"], []

    row = {c: raw[c].strip() for c in COLUMNS}
    blank = [c for c in COLUMNS if not row[c]]
    if blank:
        errors.append("Blank: " + ", ".join(blank))

    if row["no_grievance"]:
        if not re.fullmatch(r"[0-9]+", row["no_grievance"]):
            errors.append(f"Grievance count isn't a whole number: {row['no_grievance'][:30]}")
        elif len(row["no_grievance"]) > 9 or not 1 <= int(row["no_grievance"]) <= MAX_GRIEVANCES:
            errors.append(f"Grievance count must be 1 to {MAX_GRIEVANCES}: {row['no_grievance'][:30]}")
        else:
            row["no_grievance"] = int(row["no_grievance"])

    if row["incident_date"]:
        parsed = parse_date(row["incident_date"])
        if parsed is None:
            errors.append(f"Date must be YYYY-MM-DD or DD/MM/YYYY: {row['incident_date'][:30]}")
        elif parsed > date.today():
            errors.append(f"Date is in the future: {parsed}")
        else:
            row["incident_date"] = parsed

    for column, options in (("fraud_type", FRAUD_TYPES), ("review_status", REVIEW_STATUSES)):
        if row[column]:
            match = match_option(row[column], options)
            if match:
                row[column] = match
            else:
                errors.append(f"Unknown {column}: {row[column][:40]}")

    if row["ip_address"]:
        try:
            ipaddress.ip_address(row["ip_address"])
        except ValueError:
            errors.append(f"Not a valid IP address: {row['ip_address'][:40]}")

    city = row["entity_city"]
    row["entity_city"] = CITY_SPELLINGS.get(city.lower()) or match_option(city, list(CITY_PINCODES)) or city

    if row["entity_pincode"]:
        prefix = CITY_PINCODES.get(row["entity_city"])
        if not re.fullmatch(r"[1-9][0-9]{5}", row["entity_pincode"]):
            errors.append(f"Pincode must be 6 digits: {row['entity_pincode'][:30]}")
        elif prefix and not row["entity_pincode"].startswith(prefix):
            warnings.append(f"Pincode {row['entity_pincode']} doesn't look like {row['entity_city']}")

    return row, errors, warnings


def validate(content: bytes) -> dict:
    """Check every row. Row numbers match Excel, where the headings are row 1."""
    valid, rejected, warned = [], [], []
    first_seen = {}
    for number, raw in enumerate(read_csv(content), start=2):
        row, errors, warnings = check_row(raw)
        incident_id = row.get("incident_id")
        if incident_id:
            if incident_id in first_seen:
                errors.append(f"{incident_id} is already on row {first_seen[incident_id]}")
            else:
                first_seen[incident_id] = number
        if errors:
            rejected.append(reject(number, raw, errors))
            continue
        valid.append({"row_number": number, "raw": raw, "data": row})
        if warnings:
            warned.append({"row_number": number, "incident_id": incident_id,
                           "entity_name": row["entity_name"], "reasons": warnings})
    return {"valid": valid, "rejected": rejected, "warnings": warned}


def reject(number: int, raw: dict, reasons: list[str]) -> dict:
    return {"row_number": number,
            "incident_id": (raw.get("incident_id") or "").strip(),
            "entity_name": (raw.get("entity_name") or "").strip(),
            "reasons": reasons,
            "raw": {str(k or "extra"): v for k, v in raw.items()}}
