# Official Publication Checklist

**Book:** *Server Health Check: From First Principles to Production*  
**Publication Status:** **Not officially published** — assets are staged locally in `book/output/` and have not been uploaded, pushed, or deployed.  
**AWS Infrastructure Status:** All AWS infrastructure (`infra/bootstrap/`, `infra/aws/`, `.github/workflows/deploy-aws-oidc.yml`, and `terraform-plan`) remains **`[TERRAFORM SOURCE ONLY]`** and **`[NOT DEPLOYED]`**.

---

## 1. Confirmed Publication Settings

- **Web:** GitHub Pages (`book/output/`)
- **PDF:** GitHub Releases and repository (`book/output/server-health-check.pdf`)
- **EPUB:** GitHub Releases and repository (`book/output/server-health-check.epub`)
- **Repository visibility:** Public (`Attrivishal/server-health-check`)
- **Release title:** Server Health Check: From First Principles to Production
- **Release description:** Publication-ready technical book covering Server Health Check architecture, operations, security, observability, containers, cloud infrastructure, and CI/CD.
- **Include verification appendix (`Appendix A: Verification Status`):** Yes
- **Include sources and evidence appendix (`Appendix B: Sources and Evidence`):** Yes
- **Remove PDF `file://` footer:** Yes (reprinted with `--no-pdf-header-footer`)

## 2. Staged Publication Assets

| Asset | Location | Format | Size |
| --- | --- | --- | --- |
| PDF edition (reprinted, clean margins) | `book/output/server-health-check.pdf` | PDF (204 pages) | 8,224,422 bytes |
| EPUB edition | `book/output/server-health-check.epub` | EPUB 3.0 (40 sections) | 211,003 bytes |
| Web / GitHub Pages entry | `book/output/index.html` | HTML5 (40 `<h1>`, 577 headings) | 643,347 bytes |
| Stylesheet | `book/output/styles.css` | CSS (screen + `@media print`) | 3,767 bytes |
| Sidebar TOC filter | `book/output/app.js` | JavaScript | 407 bytes |
| GitHub Pages marker | `book/output/.nojekyll` | Empty marker file | 0 bytes |

## 3. Validation Results

- **PDF (`book/output/server-health-check.pdf`):** Reprinted via headless Google Chrome with `--no-pdf-header-footer` (`8,224,422` bytes, **204** pages). Visual inspection of pages 1–2 confirmed the `file://` footer and local path are completely removed.
- **EPUB (`book/output/server-health-check.epub`):** Validated EPUB 3.0 `OEBPS/content.opf` metadata (`en`), `40` valid `OEBPS/nav.xhtml` TOC entries (`0` broken), uncompressed `mimetype` first, `ZipFile.testzip()` = `None`, and **0** `file://` or `/Users/` paths.
- **HTML & HTTP serving (`book/output/`):** Served over local `http.server` (`HTTP 200 OK` on `/index.html`, `/styles.css`, `/app.js`, and `/.nojekyll`); **0** broken internal `#anchor` links, **0** broken relative asset links, `485` GitHub source links, and **0** `file://` or `/Users/` paths.
- **Repository integrity:** `book/complete-manuscript.md`, all 35 chapter files, and all application, test, Docker, Helm, Terraform, and CI files remain unchanged.

## 4. Remaining Verification Gaps

- **AWS infrastructure:** `infra/bootstrap/`, `infra/aws/`, `.github/workflows/deploy-aws-oidc.yml`, and `terraform-plan` are **`[TERRAFORM SOURCE ONLY]`** and **`[NOT DEPLOYED]`**.
- **Prometheus rules:** `observability/prometheus/alerts.yml` and `slo_rules.yml` have not been tested via `promtool test rules` (`[REQUIRES VERIFICATION]`).
- **Grafana visuals:** Grafana dashboard panels have not been visually verified in a browser (`[REQUIRES VERIFICATION]`).
- **GitHub platform settings:** Branch protection rulesets and GitHub native Secret Scanning / Push Protection reside in GitHub repository settings rather than repository files (`[REQUIRES VERIFICATION]`).
