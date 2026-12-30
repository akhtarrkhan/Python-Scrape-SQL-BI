import csv
import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from validation import COLUMNS, FileError, validate

GOOD = {
    "entity_name": "Simulated Recruiter 1", "entity_address": "1 Test Road,\nNew Delhi-110008",
    "no_grievance": "4", "incident_id": "FR-0001", "incident_date": "2017-11-26",
    "entity_id": "ENT-0001", "login_area": "Laxmi Nagar", "country": "India",
    "fraud_type": "Fake Job Posting", "review_status": "Closed",
    "entity_pincode": "110008", "entity_city": "New Delhi", "ip_address": "10.217.5.125",
}


def make_csv(*changes):
    out = io.StringIO()
    writer = csv.DictWriter(out, COLUMNS)
    writer.writeheader()
    for change in changes:
        writer.writerow({**GOOD, **change})
    return out.getvalue().encode()


def test_good_row_passes():
    result = validate(make_csv({}))
    assert len(result["valid"]) == 1
    assert result["rejected"] == result["warnings"] == []


@pytest.mark.parametrize("change, reason", [
    ({"no_grievance": "019Co4ntact"}, "whole number"),     # garbled PDF text
    ({"no_grievance": "442031322417"}, "1 to 1000"),       # phone number in the wrong column
    ({"no_grievance": "0"}, "1 to 1000"),
    ({"entity_name": "  "}, "Blank: entity_name"),
    ({"entity_pincode": "11032"}, "6 digits"),
    ({"incident_date": "2017-13-45"}, "Date must be"),
    ({"incident_date": "2999-01-01"}, "future"),
    ({"fraud_type": "Something else"}, "Unknown fraud_type"),
    ({"ip_address": "10.300.1.1"}, "IP address"),
])
def test_bad_values_are_rejected_with_a_reason(change, reason):
    result = validate(make_csv(change))
    assert result["valid"] == []
    assert reason in result["rejected"][0]["reasons"][0]


def test_duplicate_id_in_file_is_rejected():
    result = validate(make_csv({}, {"entity_name": "Another"}))
    assert len(result["valid"]) == 1
    assert "already on row 2" in result["rejected"][0]["reasons"][0]


def test_pincode_from_another_city_is_a_warning():
    result = validate(make_csv({"entity_pincode": "165039"}))
    assert len(result["valid"]) == 1
    assert "doesn't look like New Delhi" in result["warnings"][0]["reasons"][0]


def test_excel_dates_and_city_spellings_are_standardised():
    row = validate(make_csv({"incident_date": "26/11/2017", "entity_city": "delhi"}))["valid"][0]["data"]
    assert str(row["incident_date"]) == "2017-11-26"
    assert row["entity_city"] == "New Delhi"


@pytest.mark.parametrize("content", [b"", b"a,b\n1,2\n", b"PK\x03\x04\x00\x00"])
def test_unusable_files(content):
    with pytest.raises(FileError):
        validate(content)
