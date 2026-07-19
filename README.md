# IaC Security Scanning Pipeline

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A production-oriented GitHub Actions security pipeline that continuously scans public or private repositories for vulnerable dependencies, leaked secrets, Infrastructure as Code (IaC) misconfigurations, and application-code vulnerabilities.

The default portable mode shows readable findings in the Actions run summary and retains both text and SARIF reports as downloadable artifacts. It works in private repositories without GitHub Code Security. An optional integration mode also publishes findings to GitHub's **Security → Code scanning** interface when that feature is available.

## Why this matters

Security defects are least expensive to fix before they reach production. This pipeline moves detection into the pull-request and source-control workflow so teams can identify:

- Known vulnerabilities in operating-system and application dependencies.
- Accidentally committed passwords, tokens, API keys, and other secrets.
- Unsafe Terraform, Kubernetes, Helm, CloudFormation, Dockerfile, and other supported IaC configurations.
- Application vulnerabilities such as injection flaws, insecure data flows, and unsafe API usage.
- Security-related engineering-quality issues covered by CodeQL's extended query suite.

It also runs every Monday even when the source code has not changed. This is valuable because a dependency considered safe when it was committed may become vulnerable after a new CVE is disclosed.

## What the pipeline does

The workflow is defined in [`.github/workflows/security-scan.yml`](.github/workflows/security-scan.yml) and runs two independent jobs in parallel:

### Trivy filesystem scan

Trivy scans the complete checked-out repository for:

- Dependency vulnerabilities.
- Secrets and API keys.
- Misconfigurations across all IaC types supported by Trivy.

Only `HIGH` and `CRITICAL` findings are included. The workflow writes a readable table to the Actions summary and retains `trivy-report.txt` plus `trivy-results.sarif` in the `trivy-sarif` artifact. Integration mode also uploads SARIF to GitHub Code scanning under the `trivy` category.

### CodeQL analysis

CodeQL performs semantic static analysis using the `security-extended` query suite. Reusable callers can configure:

- JavaScript and TypeScript
- Python
- Go

Results are uploaded to GitHub Code scanning under the `codeql` category.

The central repository contains no application source code, so direct runs use Trivy and Semgrep CE to self-scan the repository. CodeQL runs only when a target repository enables GitHub Code Scanning mode and supplies `codeql_languages`.

### Semgrep CE portable source analysis

Private repositories without GitHub Code Security use Semgrep Community Edition for source-code static analysis. The workflow writes readable results to the Actions summary and retains `semgrep-report.txt` plus `semgrep-results.sarif` in the `semgrep-sarif` artifact. Both scanner artifacts are retained for 30 days.

Set `github_code_scanning_enabled: true` only for a public repository or a private repository where GitHub Code Security is licensed and enabled. In that mode, the workflow uses CodeQL and uploads Trivy results to the Security tab instead of running Semgrep CE.

## Reviewing results

Open the repository's **Actions** tab, select the latest security scan run, and open **Summary** to read the Trivy and Semgrep sections directly. When a scanner has no matching findings, the summary explicitly says `No findings` rather than presenting an empty report.

For download or automation, use the run's **Artifacts** section:

| Artifact | Human-readable file | Machine-readable file |
| --- | --- | --- |
| `trivy-sarif` | `trivy-report.txt` | `trivy-results.sarif` |
| `semgrep-sarif` | `semgrep-report.txt` | `semgrep-results.sarif` |

The `.txt` files are intended for manual review. SARIF is structured JSON intended for security platforms, IDE extensions, and other automation; an empty SARIF `results` array means the scanner found no matching issues.

## When it runs

The workflow starts automatically on:

- Any push to `main` or `master`.
- Any pull request targeting `main` or `master`.
- A weekly schedule at 00:00 UTC every Monday.

The Trivy job and the selected source-analysis job (Semgrep CE or CodeQL) have no dependency on each other, so GitHub Actions can run them concurrently.

## Prerequisites

Before deploying the workflow, ensure that:

1. The project is hosted on GitHub and GitHub Actions is enabled.
2. The repository allows the actions referenced by the workflow under **Settings → Actions → General**.
3. The repository's default branch is named `main` or `master`, or the trigger configuration is updated accordingly.
4. GitHub Code scanning is required only when `github_code_scanning_enabled` is set to `true`.

No cloud credentials, API keys, or custom GitHub secrets are required. The workflow uses the short-lived `GITHUB_TOKEN` with only `actions: read`, `contents: read`, and `security-events: write` permissions. The portable Semgrep job narrows its job-level token to `contents: read`.

## Deploying it to another repository

1. Ensure this central repository is public, or configure GitHub Actions access if it remains private.

2. Copy [`examples/security-scan-caller.yml`](examples/security-scan-caller.yml) into the target repository at:

   ```text
   .github/workflows/security-scan.yml
   ```

3. Keep `github_code_scanning_enabled: false` for portable private-repository scanning. If GitHub Code Security is available and enabled, set it to `true` and update the CodeQL language list:

   ```yaml
   with:
     codeql_languages: javascript-typescript,python,go
     github_code_scanning_enabled: true
   ```

   Remove languages the repository does not use and add any supported languages it does use. See GitHub's CodeQL documentation for valid language identifiers and build-mode requirements.

4. Commit and push the file to `main` or `master`:

   ```bash
   git add .github/workflows/security-scan.yml
   git commit -m "Add security scanning pipeline"
   git push
   ```

5. Open the repository's **Actions** tab and select **Organization Security Scan** to monitor the first run.

6. Read the scanner sections on the run summary or download the `.txt` files from `trivy-sarif` and `semgrep-sarif`. In integration mode, also review the `trivy` and `codeql` categories under **Security → Code scanning**.

## Reusable organization-wide deployment

The primary workflow also supports GitHub's `workflow_call` event, so it can act as a centrally maintained security workflow. Each application or infrastructure repository contains only a small caller file, while scanner configuration remains in this repository.

This model provides:

- One central location for scanner upgrades and policy improvements.
- Consistent Trivy plus Semgrep CE or CodeQL settings across repositories.
- Repository-specific triggers, schedules, and CodeQL languages.
- Smaller deployment files that are easy to distribute with organization tooling.

### Caller workflow required in each repository

Copy [`examples/security-scan-caller.yml`](examples/security-scan-caller.yml) into every target repository as:

```text
.github/workflows/security-scan.yml
```

The complete caller is intentionally small:

```yaml
name: Organization Security Scan

on:
  push:
    branches: [main, master]
  pull_request:
    branches: [main, master]
  schedule:
    - cron: "0 0 * * 1"

permissions:
  actions: read
  contents: read
  security-events: write

jobs:
  security-scan:
    uses: mannytzan/IaC-Security-Scanning-Pipeline/.github/workflows/security-scan.yml@main
    with:
      codeql_languages: javascript-typescript,python,go
      github_code_scanning_enabled: false
```

Change `codeql_languages` in each caller to include only the CodeQL-supported languages present in that repository. For example:

```yaml
with:
  codeql_languages: python
```

Valid identifiers include `javascript-typescript`, `python`, `go`, `java-kotlin`, `c-cpp`, `csharp`, `ruby`, `swift`, and `actions`. The reusable workflow runs CodeQL autobuild so compiled languages such as Go can be extracted. Repositories with specialized or multi-step builds may need a dedicated workflow with manual build commands.

`github_code_scanning_enabled` controls the reporting engine:

- `false` (default): Trivy and Semgrep CE run without GitHub Code Security; readable summaries, text reports, and SARIF reports are retained with the workflow run.
- `true`: CodeQL runs and SARIF is uploaded to GitHub Code scanning. This requires a public repository or a private repository with GitHub Code Security licensed and enabled.

### Deployment steps

1. Keep this central repository accessible to every target repository. Public repositories can reference it directly. For a private central repository, configure organization Actions access under **Settings → Actions → General** so target repositories can use its reusable workflows.
2. Copy the caller template into `.github/workflows/security-scan.yml` in each target repository.
3. Edit its branch names and `codeql_languages` value for that repository.
4. Commit and merge the caller file.
5. Confirm the first run under **Actions → Organization Security Scan**.
6. Confirm uploaded alerts under **Security → Code scanning**.
7. Add the resulting checks to an organization or repository branch ruleset if they must block merges.

The `schedule` trigger must remain in every caller repository. Scheduled events only start workflows stored in the repository where the schedule is declared; a schedule in this central repository cannot initiate scans of other repositories.

### Rolling it out across an organization

For a small number of repositories, copy and commit the caller manually. At larger scale, automate pull requests containing the caller file with the GitHub CLI, GitHub API, an internal repository-management tool, or an organization repository template.

Use organization rulesets to require the resulting status checks on protected branches. A ruleset can enforce execution, but it does not by itself place an arbitrary caller workflow into every existing repository.

Track deployment with a repository inventory containing at least:

- Repository name and owner.
- Default branch.
- Languages enabled for CodeQL.
- Caller workflow version.
- Last successful scheduled scan.
- Code scanning/license availability.
- Exception owner and expiration date, when applicable.

### Versioning and supply-chain safety

The example references `@main` so repositories immediately receive updates from this central workflow. That is convenient during initial development, but a mutable branch is not the strongest production control.

For production, publish reviewed release tags and update callers to a version such as:

```yaml
uses: mannytzan/IaC-Security-Scanning-Pipeline/.github/workflows/security-scan.yml@v1
```

For maximum immutability, reference a full commit SHA and use an automated dependency process to propose reviewed SHA updates. Test central workflow changes in a non-production repository before advancing the organization-wide release tag.

### Permissions and secrets

Portable mode needs only `contents: read`. Integration mode must additionally grant `actions: read` and `security-events: write`; a reusable workflow cannot elevate the permissions supplied by its caller. No secrets are required, and the caller deliberately does not use `secrets: inherit`.

Pull requests from forks may receive a read-only token and may not be able to upload SARIF. Do not switch to `pull_request_target` merely to obtain write permissions: running untrusted fork code in that context can expose privileged credentials or repository access.

## Recommended repository configuration

For stronger enforcement, create a branch ruleset for `main` and/or `master` after the workflow has run at least once:

1. Open **Settings → Rules → Rulesets**.
2. Create or edit a branch ruleset targeting the protected branches.
3. Require pull requests and required status checks.
4. Select the Trivy and active source-analysis check (Semgrep CE or CodeQL) as required checks.
5. Prevent bypassing the ruleset except for designated administrators or emergency roles.

The current Trivy step uses `exit-code: "0"`, which preserves report generation and treats findings as reviewable security results rather than an automatic build failure. To make `HIGH` or `CRITICAL` Trivy findings block a pull request, change it to:

```yaml
exit-code: "1"
```

The artifact steps use `if: always()` so generated text and SARIF reports are retained even when another scanner step fails. Security-tab upload runs only when integration mode is explicitly enabled.

## Customization

Common adjustments include:

- **Branches:** Change the `push.branches` and `pull_request.branches` lists.
- **Schedule:** Update the POSIX cron expression under `schedule`. GitHub scheduled workflows use UTC.
- **Severity threshold:** Change Trivy's `severity` input.
- **CodeQL languages:** Change the comma-separated `languages` input.
- **CodeQL queries:** Replace or supplement `security-extended` with another CodeQL query suite.
- **Scan exclusions:** Add Trivy `skip-dirs`, `skip-files`, or a reviewed `.trivyignore.yaml` policy.
- **Runner selection:** Replace `ubuntu-latest` if organizational policy requires a specific or self-hosted runner.

Treat exclusions as security policy changes: document the reason, assign an owner, and give temporary exceptions an expiration date.

## Operational guidance

- Triage new `CRITICAL` alerts first, followed by `HIGH` alerts with an exploitable path or internet-facing impact.
- Never commit a replacement secret after a leak. Revoke or rotate the exposed credential first, then remove it from the repository and, when necessary, its Git history.
- Review scanner updates and Dependabot pull requests for the actions used by this workflow.
- Investigate repeated false positives before suppressing them and keep suppressions narrow.
- Confirm that scheduled runs remain enabled; GitHub may disable scheduled workflows in inactive public repositories.

## Security model and limitations

- Static analysis identifies risk but cannot prove that an application is secure.
- Trivy's dependency coverage depends on recognizable package manifests and lockfiles.
- CodeQL must be configured for the languages actually present in the repository.
- Uploading Code scanning results from pull requests originating from forks may be restricted because GitHub gives forked workflows a read-only token.
- Runtime controls, cloud posture management, dynamic testing, container-image scanning, and penetration testing remain complementary controls.

## Workflow permissions

The workflow deliberately uses least-privilege permissions:

```yaml
permissions:
  actions: read
  contents: read
  security-events: write
```

`contents: read` permits checkout. In integration mode, `actions: read` permits SARIF processing to inspect the current run and `security-events: write` permits Code scanning uploads. The Semgrep CE job explicitly narrows its token to `contents: read`. No job can modify repository contents, packages, deployments, pull requests, or organization settings.

## Security

Report suspected vulnerabilities privately according to [SECURITY.md](SECURITY.md). Do not include credentials, private source code, or sensitive SARIF findings in public issues.

## License

This project is available under the [MIT License](LICENSE).
