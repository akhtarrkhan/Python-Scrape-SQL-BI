"""Everything that talks to Postgres."""

from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from validation import COLUMNS, reject

SCHEMA = Path(__file__).with_name("schema.sql")


def connect() -> psycopg.Connection:
    # Host, user, password and database come from the PG* values in .env
    return psycopg.connect(row_factory=dict_row, connect_timeout=5)


def create_tables() -> None:
    with connect() as conn:
        conn.execute(SCHEMA.read_text(encoding="utf-8"))


def compare(conn, result: dict) -> dict:
    """Split the valid rows into new, updated and same, by comparing with the database."""
    ids = [v["data"]["incident_id"] for v in result["valid"]]
    found = conn.execute(
        f"SELECT {', '.join(COLUMNS)} FROM incidents WHERE incident_id = ANY(%s)", (ids,))
    existing = {r["incident_id"]: r for r in found}

    groups = {"new": [], "updated": [], "same": []}
    rejected = list(result["rejected"])
    for item in result["valid"]:
        row, old = item["data"], existing.get(item["data"]["incident_id"])
        if old is None:
            groups["new"].append(row)
        elif old["entity_id"] != row["entity_id"]:
            # Same ID, different agency: two datasets are reusing the same numbering.
            rejected.append(reject(item["row_number"], item["raw"], [
                f"{row['incident_id']} already belongs to {old['entity_id']} in the database"]))
        elif old == row:
            groups["same"].append(row)
        else:
            groups["updated"].append(row)

    rejected.sort(key=lambda r: r["row_number"])
    rejected_numbers = {r["row_number"] for r in rejected}
    warnings = [w for w in result["warnings"] if w["row_number"] not in rejected_numbers]
    return {**groups, "rejected": rejected, "warnings": warnings}


def save(conn, file_name: str, groups: dict) -> int:
    """Save one upload. The connection block makes this all-or-nothing."""
    upload_id = conn.execute(
        """INSERT INTO uploads (file_name, rows_new, rows_updated, rows_same, rows_rejected)
           VALUES (%s, %s, %s, %s, %s) RETURNING upload_id""",
        (file_name, len(groups["new"]), len(groups["updated"]),
         len(groups["same"]), len(groups["rejected"]))).fetchone()["upload_id"]

    fields = COLUMNS + ["upload_id"]
    changes = ", ".join(f"{c} = EXCLUDED.{c}" for c in fields if c != "incident_id")
    with conn.cursor() as cur:
        cur.executemany(
            f"""INSERT INTO incidents ({', '.join(fields)})
                VALUES ({', '.join(f'%({c})s' for c in fields)})
                ON CONFLICT (incident_id) DO UPDATE SET {changes}""",
            [{**row, "upload_id": upload_id} for row in groups["new"] + groups["updated"]])
        cur.executemany(
            "INSERT INTO rejected_rows VALUES (%s, %s, %s, %s)",
            [(upload_id, r["row_number"], "; ".join(r["reasons"]), Jsonb(r["raw"]))
             for r in groups["rejected"]])
    return upload_id


def summary(conn) -> dict:
    totals = conn.execute(
        """SELECT count(*) AS incidents, coalesce(sum(no_grievance), 0) AS grievances,
                  count(DISTINCT entity_city) AS cities, max(incident_date) AS latest
           FROM incidents""").fetchone()
    uploads = conn.execute("SELECT * FROM uploads ORDER BY upload_id DESC LIMIT 8").fetchall()
    return {"totals": totals, "uploads": uploads}
