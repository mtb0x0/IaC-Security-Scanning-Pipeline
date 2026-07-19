# IaC Security Scanning Pipeline

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A GitHub Actions security workflow for public and private repositories. It scans code on pushes, pull requests, and every Monday so newly disclosed vulnerabilities are found even when the repository has not changed.

## What it scans

| Scanner | Coverage |
| --- | --- |
| Trivy | Vulnerable dependencies, exposed secrets, and IaC misconfigurations |
| Semgrep CE | Source-code security issues using the `p/security-audit` ruleset |
| CodeQL (optional) | Extended source analysis for repositories with GitHub Code Scanning enabled |

Trivy reports only HIGH and CRITICAL issues. Scans run in parallel to keep feedback reasonably fast.

## Quick start

The default setup works with private repositories and does not require GitHub Code Security.

1. Copy [`examples/security-scan-caller.yml`](examples/security-scan-caller.yml) into the target repository:

   ```text
   .github/workflows/security-scan.yml
   ```

2. Commit and push it:

   ```bash
   git add .github/workflows/security-scan.yml
   git commit -m "Add security scanning"
   git push
   ```

3. Open the repository's **Actions** tab and select the latest security scan.

The central repository must be public or shared with the target repository under **Settings → Actions → General**. If central access is not possible, copy [the complete workflow](.github/workflows/security-scan.yml) into the target repository instead of using the small caller.

## Reviewing results

The run summary shows readable Trivy and Semgrep results. When nothing is found, it says **No findings**.

Each run also retains reports for 30 days:

| Artifact | Read this file | Automation format |
| --- | --- | --- |
| `trivy-sarif` | `trivy-report.txt` | `trivy-results.sarif` |
| `semgrep-sarif` | `semgrep-report.txt` | `semgrep-results.sarif` |

SARIF is structured JSON for tools and IDE extensions. For manual review, use the `.txt` files or the Actions summary.

## Optional GitHub Code Scanning mode

Public repositories—and private repositories with GitHub Code Security—can send findings to the **Security → Code scanning** dashboard.

Update the caller permissions:

```yaml
permissions:
  actions: read
  contents: read
  security-events: write
```

Then enable integration mode and list the repository's CodeQL languages:

```yaml
with:
  github_code_scanning_enabled: true
  codeql_languages: javascript-typescript,python,go
```

Integration mode uses CodeQL instead of Semgrep CE and uploads Trivy SARIF to GitHub Code scanning.

## Changing the schedule or branches

The caller runs on `main` and `master`, plus Monday at 00:00 UTC. Edit its trigger block if your repository uses different branches or timing:

```yaml
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  schedule:
    - cron: "0 0 * * 1"
```

## What it does not do

The workflow reports findings but does not currently fail builds when issues are found. This avoids blocking teams before policies and false-positive handling are agreed upon.

It also does not scan built container images, test a running website, or deploy fixes. Those controls should be added when the repository needs them.

To make Trivy findings fail a job, change its input to:

```yaml
exit-code: "1"
```

Then require the security checks in a branch ruleset before treating the workflow as a merge or deployment gate.

## Organization rollout

Keep this repository accessible to the repositories that call it, then copy the small caller into each target repository. Set `github_code_scanning_enabled` and `codeql_languages` per repository.

For stable production rollout, reference a reviewed release tag or full commit SHA instead of `@main`.

## Security

The workflow uses read-only repository access in portable mode. It does not require cloud credentials or inherited secrets. Third-party actions are pinned to commit SHAs, and Dependabot proposes updates.

Report vulnerabilities privately according to [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
