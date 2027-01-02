# Title and Premise

## Provisional Title
**Server Health Check: From First Principles to Production**

## Subtitle
Building, Hardening, Observing, and Deploying a Noise-Resistant Synthetic Monitoring Platform with Python, Docker, Kubernetes, Prometheus, Terraform, and AWS

## Target Reader
Early-career developers, computer science students, and junior-to-mid Cloud, DevOps, and SRE engineers who understand basic programming concepts (variables, loops, functions, basic networking) and want to master how a complete, production-minded monitoring system is engineered—from raw TCP sockets and state machines to containers, SLO burn-rate alerting, IaC, and DevSecOps.

## One-Paragraph Book Premise
This book uses the `Attrivishal/server-health-check` (`main` branch) repository as a transparent, inspectable engineering case study to teach reliability engineering from first principles: how concurrent HTTP and TCP probes, a six-state lifecycle with one-time startup grace, fail-fast PostgreSQL connection pooling, Prometheus 99.9% SLO burn-rate alerts, hardened Docker and Helm packaging, a 13-job DevSecOps CI pipeline, and source-only AWS Terraform fit together—while strictly separating locally and CI-verified behavior from un-deployed cloud infrastructure and future scale-out proposals.

## Scope of the Book
- **What this book covers:**
  1. Operational foundations (availability, latency, alert fatigue, monitor freshness, SLIs/SLOs/error budgets).
  2. Application runtime in Python 3.12 (`src/health_monitor.py`, `src/status_ui.py`, `src/migrate.py`).
  3. Persistence in SQLite and pooled PostgreSQL 16 (`migrations/001_init.sql`).
  4. Application, container, supply-chain, and cloud security (`hmac.compare_digest`, URL sanitization, Trivy, CodeQL, Checkov, TFLint, IAM OIDC).
  5. Observability via Prometheus, PromQL, SLO burn-rate rules, Grafana, JSONL logs, and the Statuspage UI.
  6. Containerization and orchestration via Docker, Docker Compose, Helm, and `kind`.
  7. AWS reference architecture (`infra/bootstrap/` and `infra/aws/`), Terraform IaC, and GitHub Actions CI/CD.
  8. System limits, scaling toward 10,000+ targets, production incident runbooks, interview explanations, and responsible technical publishing.

- **What this book will NOT claim without evidence:**
  - Every implementation claim will carry an explicit evidence label (`[IMPLEMENTED]`, `[IMPLEMENTED AND TESTED]`, `[CI-VERIFIED]`, `[DOCUMENTED]`, `[TERRAFORM SOURCE ONLY]`, `[FUTURE IMPROVEMENT]`, `[NOT DEPLOYED]`, `[REQUIRES VERIFICATION]`, or `[AMBIGUOUS]`).
  - **AWS infrastructure is `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`** unless repository evidence proves a live `terraform apply` and deployment occurred.
  - This book will not claim live production traffic, real uptime SLAs/SLOs, live RDS snapshot restores, or live AWS billing/cost invoices.
  - Where secondary summaries (`Server-Health-Check-Engineering-Guide.pdf`, `README.md`, `TESTING_SCENARIOS.md`, `APPLY_TO_REPOSITORY.md`) disagree with the source code, the source code is followed and the discrepancy is explicitly documented.
