# IaC Security Scanning Pipeline

A production-oriented GitHub Actions security pipeline that continuously scans a repository for vulnerable dependencies, leaked secrets, Infrastructure as Code (IaC) misconfigurations, and application-code vulnerabilities.

The workflow publishes findings as SARIF to GitHub's **Security → Code scanning** interface, giving developers one place to triage and remediate security issues.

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

Only `HIGH` and `CRITICAL` findings are included in the SARIF report. Results are uploaded to GitHub Code scanning under the `trivy` category.

### CodeQL analysis

CodeQL performs semantic static analysis using the `security-extended` query suite. The current configuration analyzes:

- JavaScript and TypeScript
- Python
- Go

Results are uploaded to GitHub Code scanning under the `codeql` category.

## When it runs

The workflow starts automatically on:

- Any push to `main` or `master`.
- Any pull request targeting `main` or `master`.
- A weekly schedule at 00:00 UTC every Monday.

The Trivy and CodeQL jobs have no dependency on each other, so GitHub Actions can run them concurrently.

## Prerequisites

Before deploying the workflow, ensure that:

1. The project is hosted on GitHub and GitHub Actions is enabled.
2. GitHub Code scanning is available for the repository. It is available for public repositories and for private repositories with an applicable GitHub Code Security/GitHub Advanced Security license.
3. The repository allows the actions referenced by the workflow under **Settings → Actions → General**.
4. The repository's default branch is named `main` or `master`, or the trigger configuration is updated accordingly.

No cloud credentials, API keys, or custom GitHub secrets are required. The workflow uses the short-lived `GITHUB_TOKEN` with only `contents: read` and `security-events: write` permissions.

## Deploying it to another repository

1. Copy `security-scan.yml` into the target repository at:

   ```text
   .github/workflows/security-scan.yml
   ```

2. Update the CodeQL language list to match the target repository:

   ```yaml
   with:
     languages: javascript-typescript,python,go
   ```

   Remove languages the repository does not use and add any supported languages it does use. See GitHub's CodeQL documentation for valid language identifiers and build-mode requirements.

3. Commit and push the file to `main` or `master`:

   ```bash
   git add .github/workflows/security-scan.yml
   git commit -m "Add security scanning pipeline"
   git push
   ```

4. Open the repository's **Actions** tab and select **Multi-Layer Security Scan** to monitor the first run.

5. Review findings under **Security → Code scanning**. Use the `trivy` and `codeql` categories to filter by scanner.

## Recommended repository configuration

For stronger enforcement, create a branch ruleset for `main` and/or `master` after the workflow has run at least once:

1. Open **Settings → Rules → Rulesets**.
2. Create or edit a branch ruleset targeting the protected branches.
3. Require pull requests and required status checks.
4. Select the Trivy and CodeQL workflow checks as required checks.
5. Prevent bypassing the ruleset except for designated administrators or emergency roles.

The current Trivy step uses `exit-code: "0"`, which guarantees SARIF upload and treats findings as reportable security alerts rather than an automatic build failure. To make `HIGH` or `CRITICAL` Trivy findings block a pull request, change it to:

```yaml
exit-code: "1"
```

The SARIF upload step uses `if: always()` so results can still be published when the scanner reports findings.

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
  contents: read
  security-events: write
```

`contents: read` permits checkout, while `security-events: write` permits SARIF uploads to Code scanning. The jobs do not receive permission to modify repository contents, packages, deployments, pull requests, or organization settings.
