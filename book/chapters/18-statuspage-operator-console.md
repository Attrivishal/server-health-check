# Chapter 18: The Statuspage Operator Console

While Grafana provides deep historical graphs across hours and days, an operator responding to an alert often wants one immediate answer: *"What is broken right now, how long has it been failing, and how do I test it from my terminal?"* **Server Health Check** answers that need directly on port `8088` with a built-in, zero-dependency **Statuspage operator console** served from [`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py). This chapter explains browser fundamentals, traces the `/api/status` JSON contract, and examines how the UI renders live diagnostics safely without frontend build frameworks.

## Browser Fundamentals: HTML, CSS, JavaScript, and the DOM

When you visit `http://127.0.0.1:8088/`, the browser downloads a single document composed of three layers:
- **HTML (Structure):** Defines headings, banners, buttons, `<dialog>`, and semantic `<table>` elements.
- **CSS (Presentation):** Controls layout, responsive breakpoints (`@container` queries), and adaptive light/dark colors (`light-dark()`).
- **JavaScript (Behavior):** Manipulates the **DOM (Document Object Model)**—the browser's live in-memory tree of HTML elements—and calls **Browser APIs** (`fetch`, `Notification`, `navigator.clipboard`, `localStorage`, `Blob`) to update the page without full reloads.

## The `/api/status` Contract and Browser Request Lifecycle

Inside [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L864-L895), `DedicatedServer` on port `8088` serves two routes for the console:
1. **`GET /`:** Returns `render_status_dashboard_html()` (`text/html; charset=utf-8`), which contains zero hardcoded service rows.
2. **`GET /api/status`:** Returns live JSON (`application/json`) containing:
   - `services`: Current status, `consecutive_failures`, `ever_healthy`, `type`, sanitized `target` (`_sanitize_target()`), `max_latency_ms`, and `startup_grace_seconds`.
   - `history`: The newest `checks` and `transitions` from SQLite or PostgreSQL (`history.recent()`).
   - `thresholds`: `check_interval_seconds`, `timeout_seconds`, and `max_consecutive_failures`.

Every `5` seconds (tracked by a live countdown in the `Auto: ON` button), JavaScript calls `fetch("/api/status", { cache: "no-store" })`, parses the JSON, and re-renders the DOM.

## Operational Features Inside `src/status_ui.py`

1. **Stale Telemetry Banner:** Checks the age of `checks[0].timestamp`. If older than `(check_interval_seconds * 2 + 5)` seconds, it turns the status dot amber and warns that monitor telemetry is stale.
2. **Active Incidents & Diagnostics:** Appears automatically whenever any service is `unhealthy`, `suspect`, or `degraded`, showing elapsed incident duration and a 1-click copyable `curl -i --max-time 5 ...` (HTTP) or `nc -zv ...` (TCP) probe command via `navigator.clipboard`.
3. **20-Probe Uptime Bars, Latency Budgets, and Percentiles:** Each service row renders 20 colored tick bars from `history.checks`, a latency budget progress bar (`% of max_latency_ms`, amber at `>=75%`, red at `>=100%`), `Uptime %`, `Latest`, `p95`, and `Fails`.
4. **Service Inspector (`<dialog>`):** Clicking **Inspect** opens a native modal `<dialog id="inspectorDialog" closedby="any">` (with a backdrop-click fallback for Safari) displaying `Uptime`, `p50`, `p95`, `Max`, `ever_healthy`, `startup_grace_seconds`, and copyable PromQL (`monitor_service_status{service="..."}`) and probe commands.
5. **Filtering, CSV Export, Notifications, Shortcuts, and Themes:** Operators can click any service row for 1-click drill-down, search logs (`/`), refresh (`r`), clear filters (`Esc`), export filtered probe rows as `server-health-probes.csv` via `Blob`, opt into browser `Notification` alerts on live transitions into `unhealthy`/`degraded`, and toggle `Auto / light / dark` themes persisted in `localStorage` with an inline FOUC-prevention script.

## XSS Safety, Accessibility, and Why Frameworks Were Avoided

Target error messages (`detail`) come from external network responses and could theoretically contain `<script>` tags. **Cross-Site Scripting (XSS)** occurs if untrusted strings are inserted via `innerHTML`. `src/status_ui.py` avoids `innerHTML` completely—building every element with `document.createElement()` and `node.textContent = String(text)`, which escapes HTML automatically. For accessibility, the console uses `aria-live="polite"`, `role="alert"`, `role="region"`, `tabindex="0"` scrollable table wrappers, and `@container (width < 600px)` stacked table layouts.

Why avoid **React** or **Server-Side Rendering (SSR)**? React requires Node.js, npm, and a bundler, which would bloat the container and add hundreds of JavaScript dependencies to maintain. SSR would require re-rendering full HTML on every 5-second poll instead of lightweight JSON updates. Vanilla HTML/CSS/JS keeps the entire UI in one self-contained Python module. Note that `test_status_dashboard_html_uses_live_api_without_dummy_data` verifies the HTML contract and headless Chrome captured [`docs/images/status-dashboard.png`](https://github.com/Attrivishal/server-health-check/blob/main/docs/images/status-dashboard.png), while automated browser-click tests (such as Playwright) are not implemented (`[REQUIRES VERIFICATION]`).

## Production Scenario: Tracing an Outage From Probe to Browser

When `httpbin-slow` responds in `2,837 ms` against `max_latency_ms: 1500`, `check_service()` records `ok=True`, `evaluate_result()` sets `status="degraded"`, and `HistoryStore` saves the row. Within `5` seconds, the browser's `fetch("/api/status")` poll receives the update: the top banner switches to *Partial Performance Degradation*, **Active Incidents & Diagnostics** displays `httpbin-slow` with its elapsed duration and copyable `curl` command, and the service row's latency budget bar turns red at `100% of 1500ms`.

---

## 1. Chapter Summary
[`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py) delivers a zero-framework Statuspage console on `:8088/` that polls `:8088/api/status` every `5` seconds. It turns live state and history into active incident diagnostics, copyable `curl`/`nc`/PromQL commands, 20-probe uptime bars, latency budgets, `p50`/`p95`/`Max` inspector dialogs, CSV exports, staleness warnings, keyboard shortcuts, and XSS-safe DOM updates.

## 2. Key Terms
- **DOM (Document Object Model):** The browser's live tree representation of HTML elements manipulated by JavaScript.
- **Polling:** Periodically calling `fetch("/api/status")` on a timer (`5s`) to refresh UI state.
- **XSS (Cross-Site Scripting):** Injecting executable HTML/JS via untrusted text; prevented here by using `textContent` instead of `innerHTML`.
- **`<dialog closedby="any">`:** Native HTML modal element supporting `Esc` and backdrop light-dismiss (with Safari JS fallback).

## 3. Architecture Decision
**Decision:** Serve a self-contained vanilla HTML/CSS/JS Statuspage UI (`src/status_ui.py`) backed by JSON `/api/status` rather than adopting React or server-side HTML re-rendering.
**Why:** Eliminates Node.js build pipelines and npm supply-chain dependencies while keeping updates fast, accessible, and XSS-safe.

## 4. Failure Model
- **`/api/status` unreachable or `401`:** UI shows `errorBanner` and turns the live dot red without crashing.
- **Monitor loop stalled:** `staleBanner` warns operators when the latest probe exceeds `2 * interval + 5` seconds.
- **Malicious error string in `detail`:** Escaped harmlessly by `node.textContent`.

## 5. Production Exercise
Run the dashboard HTML unit test in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py):

```bash
python3 -m unittest tests.test_monitor.ReliabilityAndShutdownTests.test_status_dashboard_html_uses_live_api_without_dummy_data -v
```

Verify that `render_status_dashboard_html()` references `/api/status` and contains zero dummy service data.

## 6. Interview Explanation
> *"The status console in `src/status_ui.py` is a zero-dependency single-page app polling `/api/status` every 5 seconds. It renders active incidents with copyable `curl`/`nc` commands, 20-probe uptime ticks, latency budget bars, a native `<dialog>` inspector with `p50`/`p95`/PromQL, staleness detection, and CSV export—using `textContent` instead of `innerHTML` to prevent XSS and avoiding React/npm to keep the container minimal."*

## 7. Review Questions
1. Why does `src/status_ui.py` use `document.createElement()` and `textContent` rather than `innerHTML` when rendering probe `detail` strings?
2. How does the browser detect that the backend monitor loop may be frozen even if `:8088/api/status` still responds `200`?
3. What trade-off did we make by choosing vanilla JS over React?

## 8. Next Chapter Link
Next: **Chapter 19: Structured Logs and Incident Evidence** (`19-structured-logs-and-incident-evidence.md`), where we examine `JsonlLogger`, JSON Lines, stdout vs. file logging, CloudWatch Logs (`[TERRAFORM SOURCE ONLY]`), and incident reconstruction.

## 9. Sources and Evidence
- **Statuspage UI & browser features:** [`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py) (`DASHBOARD_HTML`, `render_status_dashboard_html`) `[IMPLEMENTED AND TESTED]`
- **`/api/status` & target sanitization:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L864-L895) (`DedicatedServer`, `_sanitize_target`) `[IMPLEMENTED AND TESTED]`
- **Visual screenshot & unit test:** [`docs/images/status-dashboard.png`](https://github.com/Attrivishal/server-health-check/blob/main/docs/images/status-dashboard.png), [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_status_dashboard_html_uses_live_api_without_dummy_data`, `test_status_api_exposes_sanitized_targets_and_thresholds`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Automated end-to-end browser interaction tests (e.g. Playwright click/CSV/dialog assertions) (`[REQUIRES VERIFICATION]`).
