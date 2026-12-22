"""Run python -m apps.api.tests.benchmark. Measures synthetic integration, never accuracy."""

from statistics import median, quantiles
from time import perf_counter_ns

import psycopg
from psycopg.rows import dict_row

from apps.api.personal import Estimate, infer
from apps.api.repository import Repository
from apps.api.services import Service
from apps.api.tests.personal_fixture import install, seed
from db.check import isolated_postgres
from db.database import migrate, owner_transaction


def run(n=200):
    with (
        isolated_postgres() as params,
        psycopg.connect(**params, autocommit=True) as db,
    ):
        migrate(db)
        subject = seed(db)
        for target in ("focus", "completion"):
            install(db, subject, target)
        with owner_transaction(db, subject):
            db.execute("SET LOCAL ROLE ls_api")
            db.execute("SET LOCAL search_path=pg_catalog,lifesync,pg_temp")
            db.row_factory = dict_row
            repo = Repository(db)
            service = Service(repo, None, {})
            task = repo.one(
                "INSERT INTO tasks(title,block_minutes) VALUES('SYNTHETIC',25) RETURNING id"
            )["id"]
            for target, command in (
                ("focus", "SELECT start_focus(25,%s) AS id"),
                ("completion", "SELECT promise(%s) AS id"),
            ):
                item = repo.one(command, task)["id"]
                row = repo.personal_input(item, target)
                expected = infer(row)
                if not isinstance(expected, Estimate):
                    raise TypeError(expected)
                cpu, transaction = [], []
                for _ in range(n):
                    start = perf_counter_ns()
                    result = infer(row)
                    cpu.append((perf_counter_ns() - start) / 1e6)
                    if result != expected:
                        raise RuntimeError("Decision changed")
                    # Reuse the same fresh snapshot without committing repeated estimates.
                    with db.transaction(force_rollback=True):
                        start = perf_counter_ns()
                        service.predict(item, target)
                        transaction.append((perf_counter_ns() - start) / 1e6)
                        issued = repo.one(
                            "SELECT value FROM estimates WHERE prediction_id=%s",
                            row["prediction_id"],
                        )
                        if not issued or issued["value"] != expected.value:
                            raise RuntimeError("Issuance failed")
                for stage, samples in (("inference", cpu), ("with SQL", transaction)):
                    print(
                        f"SYNTHETIC {target} {stage} {len(samples)}/{n} identical, "
                        f"p50 {median(samples):.4f} ms, p95 {quantiles(samples, n=100, method='inclusive')[94]:.4f} ms"
                    )


if __name__ == "__main__":
    run()
