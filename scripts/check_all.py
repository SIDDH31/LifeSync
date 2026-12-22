"""Run offline research and PostgreSQL checks, optionally including the API suite."""

import argparse
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-python", default=sys.executable,
                        help="Interpreter with db/requirements.txt installed")
    parser.add_argument("--api-python", help="Also run HTTP tests with requirements-personal.txt")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    for command in (
        [sys.executable, "scripts/acquire.py", "--offline"],
        [sys.executable, "-m", "unittest", "discover", "-s", "scripts", "-p", "test_*.py", "-v"],
        [args.db_python, "db/check.py"],
    ):
        subprocess.run(command, cwd=root, check=True)
    if args.api_python:
        subprocess.run([args.api_python, "-m", "unittest", "discover", "-s", "apps/api/tests", "-v"],
                       cwd=root, check=True)


if __name__ == "__main__":
    main()
