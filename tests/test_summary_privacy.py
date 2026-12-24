"""Exercise the actual inline workflow summary code using a harmless sentinel."""

import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

from verify_aggregate import read_aggregate


def main() -> None:
    workflow = Path(".github/workflows/security-scan.yml").read_text(encoding="utf-8")
    scripts = re.findall(
        r"SCANNER: (trivy|semgrep)\n        run: \|\n          python3 - <<'PY_SUMMARY'\n(.*?)\n          PY_SUMMARY",
        workflow,
        re.DOTALL,
    )
    if {scanner for scanner, _ in scripts} != {"trivy", "semgrep"} or len(scripts) != 2:
        raise ValueError("Expected one actual aggregate script per scanner")
    sentinel = "HARMLESS_SYNTHETIC_PRIVACY_SENTINEL_ONLY"
    sarif = {
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "fixture"}},
            "results": [{
                "ruleId": sentinel,
                "message": {"text": sentinel},
                "locations": [{"physicalLocation": {
                    "artifactLocation": {"uri": sentinel},
                    "region": {"snippet": {"text": sentinel}},
                }}],
                "properties": {"synthetic_secret_match": sentinel},
            }],
        }],
    }
    for scanner, script in scripts:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            source = temp / f"{scanner}-results.sarif"
            source.write_text(json.dumps(sarif), encoding="utf-8")
            summary = temp / "job-summary.md"
            aggregate = temp / f"{scanner}-summary.json"
            environment = {
                **os.environ,
                "SCANNER": scanner,
                "RUNNER_TEMP": temp_dir,
                "GITHUB_STEP_SUMMARY": str(summary),
            }
            result = subprocess.run(
                [sys.executable, "-c", textwrap.dedent(script)],
                env=environment,
                check=True,
                capture_output=True,
                text=True,
            )
            document = read_aggregate(aggregate, scanner)
            if document["total_findings"] != 1:
                raise AssertionError("Expected a single aggregate finding")
            for output in (
                aggregate.read_text(encoding="utf-8"),
                summary.read_text(encoding="utf-8"),
                result.stdout,
                result.stderr,
            ):
                if sentinel in output:
                    raise AssertionError("Workflow aggregate exposed synthetic private content")

            # Malformed reports must fail without echoing the source text.
            source.write_text(sentinel, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-c", textwrap.dedent(script)],
                env=environment,
                check=False,
                capture_output=True,
                text=True,
            )
            if result.returncode == 0 or sentinel in result.stdout or sentinel in result.stderr:
                raise AssertionError("Malformed report did not fail closed")
        print(f"{scanner}: workflow privacy sentinel and malformed-report checks passed")


if __name__ == "__main__":
    main()
