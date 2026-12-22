"""Fetch checksum-pinned research files or verify cached copies."""

import argparse
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

DATA = Path(__file__).resolve().parents[1] / "data"
BASE = "https://archive.ics.uci.edu/static/public/"
ARCHIVES = {
    "student": (
        "320/student+performance.zip",
        40735,
        "82ae9d66437b9808df42e8c89d2bb179c46e9cfbcf06f38abc1d20b3b747e177",
    ),
    "garment": (
        "597/productivity+prediction+of+garment+employees.zip",
        95095,
        "446026846b37d73800d1fd01b852ceaf95f086f15a626802d784154f63885bc2",
    ),
}
RESEARCH_FILES = {
    Path(item["file"]).stem: item
    for item in json.loads(Path(__file__).with_name("research_sources.json").read_text())
}
SOURCES = {
    **{key: {"file": f"{key}.zip", "url": BASE + relative, "bytes": size, "sha256": digest}
       for key, (relative, size, digest) in ARCHIVES.items()},
    **RESEARCH_FILES,
}


def prepare(root):
    for name in ("raw", "interim", "processed", "synthetic"):
        (root / name).mkdir(parents=True, exist_ok=True)


def validate(name, payload):
    spec = SOURCES[name]
    if len(payload) != spec["bytes"] or hashlib.sha256(payload).hexdigest() != spec["sha256"]:
        raise ValueError(f"{name}: size or SHA-256 changed. Review the source before updating pins.")
    if spec["file"].endswith((".zip", ".xlsx")):
        with ZipFile(io.BytesIO(payload)) as archive:
            if archive.testzip() is not None:
                raise ValueError(f"{name}: invalid archive CRC")


def acquire(name, root, *, recheck=False, offline=False):
    spec = SOURCES[name]
    path = root / "raw" / spec["file"]
    cached = path.exists()
    if cached:
        validate(name, path.read_bytes())
    if offline and not cached:
        raise FileNotFoundError(path)
    if not offline and (not cached or recheck):
        with urlopen(spec["url"], timeout=90) as response:
            payload = response.read(spec["bytes"] + 1)
        validate(name, payload)
        if not cached:
            # Exclusive creation protects earlier downloads, including concurrent runs.
            with path.open("xb") as output:
                output.write(payload)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=["all", *SOURCES], default="all", nargs="?")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="Require verified local ZIPs")
    mode.add_argument("--recheck", action="store_true", help="Also compare the current remote bytes")
    args = parser.parse_args()
    prepare(DATA)
    for name in SOURCES if args.source == "all" else [args.source]:
        path = acquire(name, DATA, recheck=args.recheck, offline=args.offline)
        print(f"Verified {path.name}  sha256={SOURCES[name]['sha256']}")


if __name__ == "__main__":
    main()
