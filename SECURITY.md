# Security Policy

## Supported Versions

Security updates and dependency patches are applied to the `main` branch only.

| Version / Component | Supported |
| --- | --- |
| `main` (Python monitor, Helm chart, Terraform) | :white_check_mark: |
| `legacy/` (Bash host checker) | :x: |

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues.**

If you discover a security issue in `server-health-check` (application code, container image, Helm chart, Terraform, or CI workflows):

1. Report it privately via **[GitHub Security Advisories](https://github.com/Attrivishal/server-health-check/security/advisories/new)**.
2. Include:
   - Affected file(s) or component (`src/`, `infra/`, `deploy/helm/`, `.github/workflows/`).
   - Clear reproduction steps or proof of concept.
   - Potential impact and any suggested remediation.

### Response Expectations
- **Acknowledgment:** Within 72 hours of submission.
- **Triage & Updates:** You will receive updates as the issue is reproduced, scoped, and patched.
- **Resolution:** If accepted, a fix will be prepared privately, verified against the CI/DevSecOps pipeline, and released on `main` with coordinated disclosure. If declined (e.g., out-of-scope local-only test fixture behavior), an explanation will be provided.

## Security Architecture & Automated Checks

For design boundaries, assumptions, and known limitations (such as Basic Auth on local status/metrics endpoints and best-effort webhooks), see [docs/threat-model.md](docs/threat-model.md). Automated security gates in CI include Trivy container and Terraform scans (SARIF), Checkov, TFLint, and weekly Dependabot updates.
