"""Check SARIF structure and, for synthetic fixtures, prove a finding was reported."""

import argparse
import json
from pathlib import Path


def read_results(path: Path) -> list[dict]:
    report = json.loads(path.read_text(encoding="utf-8"))
    if report.get("version") != "2.1.0":
        raise ValueError(f"{path}: expected SARIF 2.1.0")
    runs = report.get("runs")
    if not isinstance(runs, list) or not runs:
        raise ValueError(f"{path}: expected at least one SARIF run")
    results = []
    for run in runs:
        if not isinstance(run.get("tool", {}).get("driver", {}).get("name"), str):
            raise ValueError(f"{path}: missing scanner name")
        # SARIF permits omission of results when the run has no findings.
        findings = run.get("results", [])
        if not isinstance(findings, list):
            raise ValueError(f"{path}: invalid results list")
        results.extend(findings)
    if any(not isinstance(item, dict) for item in results):
        raise ValueError(f"{path}: invalid finding")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--require-finding", action="store_true")
    parser.add_argument("--expected-rule")
    parser.add_argument("--aggregate", type=Path)
    parser.add_argument("--scanner", choices=["trivy", "semgrep"])
    args = parser.parse_args()
    findings = read_results(args.report)
    if args.require_finding and not findings:
        parser.error(f"{args.report}: no synthetic findings were reported")
    if args.expected_rule and not any(
        item.get("ruleId") == args.expected_rule for item in findings
    ):
        parser.error(f"{args.report}: expected rule {args.expected_rule!r} was not found")
    if bool(args.aggregate) != bool(args.scanner):
        parser.error("--aggregate and --scanner must be used together")
    if args.aggregate:
        args.aggregate.write_text(
            json.dumps({"schema_version": 1, "scanner": args.scanner, "total_findings": len(findings)}) + "\n",
            encoding="utf-8",
        )
    print(f"{args.report.name}: valid SARIF structure; {len(findings)} finding(s)")


if __name__ == "__main__":
    main()
