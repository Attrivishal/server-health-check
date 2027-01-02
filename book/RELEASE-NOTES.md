# Server Health Check: From First Principles to Production

Publication-ready technical book covering Server Health Check architecture, operations, security, observability, containers, cloud infrastructure, and CI/CD.

## Included Formats

- **Web / GitHub Pages:** `book/output/index.html` (with `styles.css`, `app.js`, and `.nojekyll`)
- **PDF:** `book/output/server-health-check.pdf` (204 pages, clean print layout without `file://` footers)
- **EPUB 3.0:** `book/output/server-health-check.epub` (40 navigable sections)
- **Source Manuscript:** `book/complete-manuscript.md` (35 chapters + Front Matter + Glossary + Appendix A: Verification Status + Appendix B: Sources and Evidence)

## Verification & Scope Notes

- **Implemented & CI-Verified:** Core Python 3.12 monitor, six-state lifecycle, SQLite & PostgreSQL 16 persistence/migrations, 41 unit/loopback tests (`tests/test_monitor.py`), 1 opt-in PostgreSQL 16 integration test (`tests/test_postgres_integration.py`), Docker Compose fault-injection smoke tests (`scripts/scenario_smoke.sh`), Helm/`kind` smoke test, Ruff, Trivy, TFLint, Checkov, and CodeQL SAST.
- **AWS Infrastructure Status:** All AWS Terraform (`infra/bootstrap/`, `infra/aws/`) and `.github/workflows/deploy-aws-oidc.yml` remain **`[TERRAFORM SOURCE ONLY]`** and **`[NOT DEPLOYED]`**.
- **Remaining Verification Gaps:** `promtool test rules` for Prometheus alert/SLO rules, visual Grafana dashboard panel checks, and GitHub repository platform settings remain `[REQUIRES VERIFICATION]`.
