"""Report aggregate data quality only. No extraction to disk or person matching."""

import csv
import json
from collections import Counter
from io import BytesIO, TextIOWrapper
from zipfile import ZipFile

from acquire import DATA, acquire


def profile(archive, filename, delimiter=","):
    with archive.open(filename) as stream:
        reader = csv.DictReader(TextIOWrapper(stream, encoding="utf-8-sig"), delimiter=delimiter)
        fields = reader.fieldnames
        if not fields or len(fields) != len(set(fields)):
            raise ValueError(f"Invalid header in {filename}")
        rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError(f"Ragged record in {filename}")
    missing = Counter(key for row in rows for key, value in row.items()
                      if value.strip() in ("", "?"))
    report = {"rows": len(rows), "columns": len(fields), "blank_or_question": dict(missing)}
    if filename == "garments_worker_productivity.csv":
        report.update(
            teams=len({r["team"] for r in rows}),
            dates=len({r["date"] for r in rows}),
            departments=dict(Counter(r["department"] for r in rows)),
            above_one=sum(float(r["actual_productivity"]) > 1 for r in rows),
            missing_wip_by_department=dict(Counter(
                r["department"].strip() for r in rows if not r["wip"].strip()
            )),
        )
    return report


def audit(root):
    report = {}
    with (
        ZipFile(acquire("student", root, offline=True)) as outer,
        ZipFile(BytesIO(outer.read("student.zip"))) as student,
    ):
        for table in ("student-mat.csv", "student-por.csv"):
            report[table] = profile(student, table, ";")
    with ZipFile(acquire("garment", root, offline=True)) as garment:
        table = "garments_worker_productivity.csv"
        report[table] = profile(garment, table)
    return report


def longitudinal_audit(root):
    """Count independent units and observed labels without exporting participant data."""
    report = {}
    outcomes = {
        "0004_wang_ts": ("sleep_quality", "stress_level"),
        "0015_flueckiger_ts": ("sleep_quality", "learning_goal_achievement"),
        "0060_beck_ts": ("energetic", "difficulty_starting", "procrastinating"),
    }
    for name, fields in outcomes.items():
        path = acquire(name, root, offline=True)
        seen_ids = set()
        observed = Counter()
        count = 0
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            for row in reader:
                count += 1
                seen_ids.add(row["id"])
                for field in fields:
                    if row[field].strip() not in ("", "NA"):
                        observed[field] += 1
        report[name] = {"rows": count, "ids": len(seen_ids), "observed": dict(observed)}

    with ZipFile(acquire("oulad", root, offline=True)) as archive:
        def records(name):
            with archive.open(name) as member, TextIOWrapper(member, encoding="utf-8-sig") as stream:
                yield from csv.DictReader(stream)

        people = Counter(r["id_student"] for r in records("studentInfo.csv"))
        due = {}
        for row in records("assessments.csv"):
            key = row["id_assessment"]
            if key in due:
                raise ValueError("Duplicate OULAD assessment definition")
            due[key] = None if row["date"] in ("", "?") else int(row["date"])
        categories = Counter()
        for row in records("studentAssessment.csv"):
            deadline = due[row["id_assessment"]]
            if row["is_banked"] == "1":
                category = "banked"
            elif deadline is None or row["date_submitted"] in ("", "?"):
                category = "unknown_date"
            elif int(row["date_submitted"]) <= deadline:
                category = "on_time"
            else:
                category = "late"
            categories[category] += 1
        report["oulad"] = {"enrolments": sum(people.values()), "ids": len(people),
                           "submission_records": sum(categories.values()),
                           "submission_counts": dict(categories)}
    return report


if __name__ == "__main__":
    print(json.dumps({**audit(DATA), **longitudinal_audit(DATA)}, indent=2, sort_keys=True))
