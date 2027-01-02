# Server Health Check: From First Principles to Production

**Subtitle:** Building, Hardening, Observing, and Deploying a Noise-Resistant Synthetic Monitoring Platform with Python, Docker, Kubernetes, Prometheus, Terraform, and AWS

**Repository:** `https://github.com/Attrivishal/server-health-check` (branch: `main`)  
**Manuscript Status:** Compiled internal draft — not published.

---

## Target Reader

Early-career developers, computer science students, and junior-to-mid Cloud, DevOps, and SRE engineers who understand basic programming concepts (variables, loops, functions, and basic networking) and want to understand how a complete, production-minded monitoring system is engineered—from raw TCP sockets and state machines to containers, SLO burn-rate alerting, Infrastructure as Code (IaC), and DevSecOps.

## Book Premise

This book uses the `Attrivishal/server-health-check` (`main` branch) repository as a transparent, inspectable engineering case study to teach reliability engineering from first principles. It traces how concurrent HTTP and TCP probes, a six-state lifecycle with one-time startup grace, fail-fast PostgreSQL connection pooling, Prometheus 99.9% SLO burn-rate alerts, hardened Docker and Helm packaging, a 13-job DevSecOps CI pipeline, and source-only AWS Terraform fit together—while strictly separating locally and CI-verified behavior from undeployed cloud infrastructure and future scale-out proposals.

## Scope

### What This Book Covers
1. Operational foundations (availability, latency, alert fatigue, monitor freshness, and SLIs/SLOs/error budgets).
2. Application runtime in Python 3.12 (`src/health_monitor.py`, `src/status_ui.py`, `src/migrate.py`).
3. Persistence in SQLite and pooled PostgreSQL 16 (`migrations/001_init.sql`).
4. Application, container, supply-chain, and cloud security (`hmac.compare_digest`, URL sanitization, Trivy, CodeQL, Checkov, TFLint, and IAM OIDC).
5. Observability via Prometheus, PromQL, SLO burn-rate rules, Grafana, JSONL logs, and the Statuspage UI.
6. Containerization and orchestration via Docker, Docker Compose, Helm, and `kind`.
7. AWS reference architecture (`infra/bootstrap/` and `infra/aws/`), Terraform IaC, and GitHub Actions CI/CD.
8. System limits, scaling toward 10,000+ targets, production incident runbooks, interview explanations, and portfolio presentation.

### What This Book Does Not Claim
- Live AWS deployment (`terraform apply`), live ALB HTTPS endpoints, live RDS operations, or live AWS cost invoices.
- Live production traffic or real customer SLA/SLO compliance.
- Unverified `promtool test rules` execution or browser-verified Grafana panel screenshots.

## Evidence-Status Legend

Every major technical claim in this book uses explicit evidence labels grounded in the repository source code and CI logs:

| Label | Meaning |
| --- | --- |
| `[IMPLEMENTED]` | Present in repository source code or configuration files. |
| `[IMPLEMENTED AND TESTED]` | Present in source code and verified by unit tests or local smoke execution. |
| `[CI-VERIFIED]` | Verified by a passing GitHub Actions job on `main` (e.g., `CI and DevSecOps` run `53267281225`, `CodeQL SAST` run `53267281188`). |
| `[DOCUMENTED]` | Recorded in repository documentation (`README.md`, `SECURITY.md`, `docs/*`) but not necessarily executed live. |
| `[TERRAFORM SOURCE ONLY]` | Defined in `infra/bootstrap/`, `infra/aws/`, or `.github/workflows/deploy-aws-oidc.yml` as source code only. |
| `[NOT DEPLOYED]` | Not deployed or executed against a live AWS account. |
| `[FUTURE IMPROVEMENT]` | Proposed architectural evolution not yet implemented in the repository. |
| `[REQUIRES VERIFICATION]` | Claim requiring external or additional verification (e.g., `promtool test rules`, Grafana browser check, or GitHub repository settings). |
| `[AMBIGUOUS]` | Evidence exists in older documentation or baselines but conflicts with current source code. |

## Verification and Publication Limitations

1. **Primary versus secondary sources:** Repository source files (`src/`, `tests/`, `infra/`, `deploy/`, `observability/`, `.github/workflows/`) are the primary authority. Secondary summaries (`Server-Health-Check-Engineering-Guide.pdf`, `TESTING_SCENARIOS.md`, `APPLY_TO_REPOSITORY.md`) are never treated as proof when they conflict with source code.
2. **AWS deployment boundary:** All AWS resources (`VPC`, `ALB`, `ECS Fargate`, `RDS PostgreSQL`, `ECR`, `Secrets Manager`, `S3/KMS` bootstrap, and `GitHub OIDC` workflows) remain `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
3. **Draft status:** This compiled manuscript (`book/complete-manuscript.md`) is an internal technical draft and has not been published.

---

**Navigation:** [Table of Contents](./00-table-of-contents.md) · [Glossary](./00-glossary.md) · [Appendix A: Verification Status](./appendices/verification-status.md) · [Appendix B: Sources and Evidence](./appendices/sources-and-evidence.md)
