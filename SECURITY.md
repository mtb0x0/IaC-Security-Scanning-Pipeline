# Security Policy

## Supported versions

Security fixes are applied to the latest revision of the `main` branch and to
maintained release tags. Callers pinned to older revisions should update after
a reviewed security release.

## Reporting a vulnerability

Report suspected vulnerabilities privately through the repository's
**Security** tab by selecting **Report a vulnerability**. Include the affected
workflow revision, reproduction details, impact, and any suggested mitigation.

Do not publish exploit details in an issue, discussion, pull request, workflow
log, or SARIF file before the report has been reviewed. If private vulnerability
reporting is unavailable, contact the repository owner through their GitHub
profile without including sensitive technical details in a public message.

You should receive an acknowledgement within seven days. The maintainer will
coordinate remediation and responsible disclosure according to severity and
exploitability.

## Scope

Reports involving workflow permissions, unsafe event handling, command or
expression injection, SARIF handling, action pinning, reusable-workflow trust
boundaries, and unintended credential exposure are in scope. Vulnerabilities in
Trivy, CodeQL, GitHub Actions, or another upstream dependency should also be
reported to the affected upstream project.

Never include live credentials, customer source code, proprietary findings, or
personal data in reports or reproduction fixtures.
