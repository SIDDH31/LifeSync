"""LS-05 source boundaries. Only the checksum-verified study reader supplies inputs."""

from dataclasses import dataclass
from itertools import combinations

import numpy as np
import pandas as pd
from preprocess import Study, daily, deadlines, garment
from study_data import studies


@dataclass
class Benchmark:
    name: str
    study: Study
    train: pd.DataFrame
    validation: pd.DataFrame
    test: pd.DataFrame

    @property
    def fields(self):
        return self.study.numeric + self.study.categories

    @property
    def binary(self):
        return self.name == "oulad"

    def validate(self):
        groups = (self.train, self.validation, self.test)
        forbidden = {"id", "team", "id_student", "id_assessment", "date_submitted",
                     "partition", self.study.target}
        if forbidden.intersection(self.fields):
            raise ValueError("Identity, metadata or target leakage")
        for part in groups:
            if part.empty or part[self.study.target].isna().any():
                raise ValueError("Missing labels or empty partition")
            if self.binary and set(part[self.study.target]) != {0, 1}:
                raise ValueError("Both classes required")
        for early, late in combinations(groups, 2):
            if self.binary:
                if set(early.id_student).intersection(late.id_student):
                    raise ValueError("Student overlap")
                if early.code_presentation.max() >= late.code_presentation.min():
                    raise ValueError("Presentation order")
            elif early.stamp.max() >= late.stamp.min():
                raise ValueError("Non-chronological split")
        return self


def submission_case(tables):
    spec = deadlines(tables)
    rows = spec.rows
    # B = February, J = October. Day 200 closes before October even for a late
    # February start. The existing day-300 cap on 2013J leaves a gap to 2014J.
    first = rows.code_presentation.eq("2013B")
    train = rows.loc[first & rows.stamp.le(160) & rows.date_submitted.le(200)]
    validation = rows.loc[rows.code_presentation.eq("2013J") &
                          ~rows.id_student.isin(rows.loc[first, "id_student"])]
    test = rows.loc[rows.code_presentation.eq("2014J") &
                    ~rows.id_student.isin(rows.loc[rows.partition.eq("train"), "id_student"])]
    return Benchmark("oulad", spec, train, validation, test).validate()


def temporal_case(name, spec, boundary):
    data = spec.rows.dropna(subset=[spec.target])
    earlier = data.partition.eq("train")
    return Benchmark(name, spec, data.loc[earlier & data.stamp.lt(boundary)],
                     data.loc[earlier & data.stamp.ge(boundary)], data.loc[~earlier]).validate()


def load_benchmarks():
    tables = studies()
    return [
        submission_case(tables),
        temporal_case("garment", garment(tables["garment"]), pd.Timestamp("2015-02-01")),
        temporal_case("diary", daily(tables["diary"], "diary"), 17)
    ], tables["diary"]


def profiles(diary, first=1, last=23, minimum=10):
    """Aggregate over each participant. IDs are index keys only."""
    observed = diary.loc[diary.day.between(first, last)].dropna(
        subset=["learning_goal_achievement", "sleep_quality", "physical_activity"])
    summary = observed.groupby("id").agg(
        reports=("day", "size"), goal_mean=("learning_goal_achievement", "mean"),
        goal_sd=("learning_goal_achievement", "std"), sleep_quality=("sleep_quality", "mean"),
        activity=("physical_activity", "median"))
    summary = summary.loc[summary.reports.ge(minimum)].drop(columns="reports")
    # The study's weighted activity score is right-skewed and is not minutes.
    summary["log_activity"] = np.log1p(summary.pop("activity"))
    return summary
