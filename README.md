# IaC Security Scanning Pipeline

A reusable GitHub Actions workflow for security findings in source code, infrastructure-as-code, and dependencies, with a least-privilege integration model and report-contract tests.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Workflow contract tests](https://github.com/mtb0x0/IaC-Security-Scanning-Pipeline/actions/workflows/validate-workflows.yml/badge.svg)](https://github.com/mtb0x0/IaC-Security-Scanning-Pipeline/actions/workflows/validate-workflows.yml)

## Objective

Find security issues early without making privileged GitHub features, production credentials, or cloud access prerequisites for adopting a common scanning workflow. The pipeline runs on changes, scheduled rescans, and manual requests.

The design deliberately separates discovery from enforcement: scanner findings are reports for engineering review, while scanner execution errors fail the job. This is not a merge gate or a certification of repository security.

## Architecture and trust boundaries

| Mode | Scanners and output | Required caller permissions |
|---|---|---|
| **Portable** (default) | Trivy 0.77.0 for vulnerabilities, secrets, and IaC misconfigurations at HIGH/CRITICAL severity; Semgrep CE 1.170.0 for source analysis. Aggregate counts for every caller; detailed SARIF and text only for confirmed private callers. | `contents: read` |
| **GitHub Code Scanning** (optional, private-only) | The portable Trivy scanner, Trivy SARIF upload, and CodeQL source analysis instead of Semgrep. Findings appear in GitHub Code Scanning. | `contents: read`, `actions: read`, `security-events: write` on the called job. The caller must be confirmed private and GitHub Code Scanning must be enabled. |

Portable execution grants no Code Scanning write permission, even to unused jobs. The separate Code Scanning entry point requests additional permissions only for upload and CodeQL jobs, reducing the risk of unintended token permissions. Reusable workflows cannot elevate the permissions provided by their caller. Public, internal and unknown-visibility repositories fail closed if they request this privileged integration.

Third-party actions are referenced by full commit SHA, the Trivy installer and scanner versions are explicitly pinned, Dependabot proposes dependency changes, and checkout credentials are not persisted. Vulnerability databases, check bundles, and the Semgrep Registry policy remain time-dependent; identical source scans can therefore produce different results over time.

## Adopt the workflow

1. Review and copy the [portable caller](examples/security-scan-caller.yml) to the target repository at `.github/workflows/security-scan.yml`. Do not inherit secrets.
2. For experimentation, the example calls `@main`. For controlled rollout, review the central workflow at a specific full commit SHA and replace **`@main` with that reviewed SHA**. Roll out to a test repository before referencing the same SHA elsewhere.
3. Commit the caller and open **Actions**. Review aggregate scan counts. Detailed reports are retained only for confirmed private callers. The supplied trigger covers pushes to and PRs against `main` or `master`, a weekly Monday scheduled run, and manual execution. Change branch names and scheduling for your environment.
4. Treat the caller's security policy and artifact visibility as part of onboarding. Restrict access where results are sensitive.

The central repository must be public or explicitly accessible to the target repository under GitHub Actions settings. If central access is not possible, copy the portable workflow itself rather than assuming the example caller will work.

### Optional GitHub Code Scanning mode

Use the [Code Scanning caller](examples/security-scan-codeql-caller.yml) instead of the portable caller only when the target is a confirmed private repository and GitHub Code Scanning is available and enabled. Public, internal or unconfirmed visibility repositories must use the portable mode. This is a deliberate fail-closed disclosure control, not a limitation of GitHub Code Scanning itself. Specify the CodeQL-supported languages actually present in your repository.

The former `github_code_scanning_enabled: true` switch on the portable workflow is retired. Migrate to `security-scan-codeql.yml`. Older portable callers passing `false` remain compatible. Fork pull requests and repository policy restrictions may prevent Code Scanning uploads; validate those event types before rollout.

## Evidence and verification

The [workflow contract tests](.github/workflows/validate-workflows.yml) define three independent checks:

1. Invoke the actual portable reusable workflow with only `contents: read`. This catches caller-permission regressions.
2. Download both aggregate scanner artifacts and verify their fixed schemas. Exercise the actual workflow aggregate code with a harmless synthetic sentinel in raw message, rule, path and snippet fields. Confirm no sentinel appears in logs, aggregate JSON or summary; malformed reports must fail without printing raw contents.
3. Statically scan harmless synthetic Terraform and Python fixtures, requiring reported findings. The Terraform fixture is never deployed and the Python source is never executed. The deterministic Semgrep test rule verifies scanner/report handling, not coverage of the entire Registry policy.

See [Actions](https://github.com/mtb0x0/IaC-Security-Scanning-Pipeline/actions) for actual execution evidence, including failed runs. The artifact `synthetic-scan-evidence` contains aggregate counts from the successful synthetic test, not raw SARIF. The repository does not contain fabricated report output.

For a local workflow syntax check with [actionlint](https://github.com/rhysd/actionlint):

```bash
actionlint .github/workflows/security-scan.yml \
  .github/workflows/security-scan-codeql.yml \
  .github/workflows/validate-workflows.yml \
  examples/security-scan-caller.yml \
  examples/security-scan-codeql-caller.yml
```

## Report handling and disclosure boundary

Raw reports can contain secret matches, file paths, code snippets or other sensitive evidence. The workflow redirects scanner stdout/stderr to runner-local files, never copies raw finding text into job summaries, and builds a new fixed-schema JSON document with only the scanner name and total finding count.

| Artifact | Visibility condition | Content |
|---|---|---|
| `trivy-summary` | All callers | Aggregate finding count; no raw SARIF |
| `semgrep-summary` | All callers in portable mode | Aggregate finding count; no raw SARIF |
| `trivy-sarif` | Confirmed private caller only | Detailed SARIF and readable table |
| `semgrep-sarif` | Confirmed private caller only | Detailed SARIF and readable report |

Private-only detailed reports require GitHub's event metadata to affirm that the caller repository is private and not public/internal. Unknown or incomplete caller identity fails closed to aggregate-only reporting. The optional Code Scanning integration likewise rejects public, internal and unknown visibility callers. Raw reports and captured scanner logs are removed after the job; logs are not uploaded.

All retained artifacts expire after 30 days. Private repository access can still be broad: restrict access to scan artifacts, do not automatically forward them, and review them before any external sharing. **A private artifact may contain sensitive finding evidence.** If a private scan fails, the public-safe failure message intentionally withholds raw scanner error text; reproduce in an authorized, isolated environment to investigate.

Validate scanner findings, affected code, reachability, severity and business impact before assigning remediation. A passing workflow can still contain findings; scan errors and policy findings are different outcomes. For public repository triage, reproduce the scanner locally in an isolated authorized environment rather than publishing detailed reports.

## Enforcement and limitations

The portable workflow deliberately reports findings without failing solely because issues were discovered. Define severity thresholds, exception owners and expiration, and false-positive handling before using a scan as a required merge gate. Preserve reports when enforcing a failure threshold.

- Trivy filesystem scanning covers the checked-out source tree, not Git history, container images or deployed infrastructure.
- Static analysis does not establish exploitability or security effectiveness.
- No application is deployed, no live host is probed, and cloud credentials are not required.
- Scheduled workflows in inactive public repositories may be disabled automatically by GitHub; monitor workflow state and last successful run rather than assuming the schedule is active.
- Pin the central workflow by reviewed commit for production adoption and review new dependency pins before rollout.

## Security reporting

Report vulnerabilities privately according to [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
