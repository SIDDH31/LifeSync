"""Verified inputs and aggregate inventories. Synthetic fixtures have a separate entry point."""

from io import BytesIO
from zipfile import ZipFile

import numpy as np
import pandas as pd
from acquire import DATA, acquire


def studies(root=DATA):
    def local(name):
        return acquire(name, root, offline=True)

    tables = {}
    with ZipFile(local("student")) as outer, ZipFile(BytesIO(outer.read("student.zip"))) as inner:
        for subject in ("mat", "por"):
            tables[subject] = pd.read_csv(inner.open(f"student-{subject}.csv"), sep=";")
    tables["garment"] = pd.read_csv(local("garment"))
    for name, source in [("diary", "0015_flueckiger_ts"), ("wang", "0004_wang_ts"),
                         ("beck", "0060_beck_ts")]:
        tables[name] = pd.read_csv(local(source), sep="\t", na_values=["-99"])
    with ZipFile(local("oulad")) as archive:
        for name in ("courses", "vle", "studentInfo", "studentRegistration",
                     "assessments", "studentAssessment"):
            tables[name] = pd.read_csv(archive.open(name + ".csv"), na_values="?")
    return tables


def click_log(root=DATA):
    """Use compact dtypes for the 10M-row click table. Call only for the full EDA."""
    with ZipFile(acquire("oulad", root, offline=True)) as archive:
        return pd.read_csv(archive.open("studentVle.csv"), na_values="?",
                           dtype={"code_module": "category", "code_presentation": "category",
                                  "id_student": "int32", "id_site": "int32",
                                  "date": "int32", "sum_click": "int32"})


def inventory(tables):
    """Exact duplicates count repeated full rows beyond the first, across the entire file."""
    return pd.DataFrame.from_dict({
        name: {"rows": len(df), "columns": df.shape[1], "duplicates": int(df.duplicated().sum()),
               "missing_cells": int(df.isna().sum().sum()),
               "inferred_types": str(df.dtypes.astype(str).value_counts().to_dict())}
        for name, df in tables.items()
    }, orient="index")


def profile(df):
    """Tukey fences flag potential extremes, including valid values on skewed scales."""
    out = pd.DataFrame({"dtype": df.dtypes.astype(str), "missing": df.isna().sum(),
                        "distinct": df.nunique(), "missing_pct": df.isna().mean() * 100})
    for col in df.select_dtypes(include=np.number):
        values = df[col].dropna()
        if values.empty:
            continue
        low, q1, median, q3, high = values.quantile([0, .25, .5, .75, 1])
        width = 1.5 * (q3 - q1)
        out.loc[col, ["min", "q1", "median", "q3", "max"]] = low, q1, median, q3, high
        out.loc[col, "iqr_flags"] = ((values < q1 - width) | (values > q3 + width)).sum()
    return out.round(3)


def synthetic_inventory(root=DATA):
    rows = pd.read_json(root / "synthetic" / "SYNTHETIC_v1_seed42_users4_days28.jsonl",
                        lines=True, convert_dates=False)
    if not (rows["is_synthetic"].eq(True).all() and
            rows["source"].eq("SYNTHETIC_LIFESYNC_V1").all() and
            rows["user_id"].str.startswith("SYNTHETIC-").all()):
        raise ValueError("Unexpected fixture provenance")
    return inventory({kind: group.dropna(axis=1, how="all") for kind, group in rows.groupby("kind")})
