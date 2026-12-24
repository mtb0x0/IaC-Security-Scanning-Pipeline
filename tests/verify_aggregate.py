"""Verify a scanner artifact contains only fixed-schema aggregate counts."""

import argparse
import json
from pathlib import Path


def read_aggregate(path: Path, scanner: str) -> dict:
    aggregate = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(aggregate, dict) or set(aggregate) != {
        "schema_version",
        "scanner",
        "total_findings",
    }:
        raise ValueError("Aggregate has unexpected fields")
    if type(aggregate["schema_version"]) is not int or aggregate["schema_version"] != 1:
        raise ValueError("Unsupported aggregate schema")
    if aggregate["scanner"] != scanner:
        raise ValueError("Unexpected scanner field")
    if type(aggregate["total_findings"]) is not int or aggregate["total_findings"] < 0:
        raise ValueError("Aggregate must contain a nonnegative integer count")
    return aggregate


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("scanner", choices=["trivy", "semgrep"])
    args = parser.parse_args()
    read_aggregate(args.path, args.scanner)
    print(f"{args.scanner}: aggregate schema passed")


if __name__ == "__main__":
    main()
