"""Single-page live status dashboard served on the monitor status port.

Renders strictly from live `/api/status` responses with zero hardcoded or
synthetic placeholder records.
"""

from __future__ import annotations

DASHBOARD_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>Server Health Check — System Status</title>
  <style>
    :root {
      color-scheme: light dark;
      --bg: light-dark(#f6f8fa, #0d1117);
      --surface: light-dark(#ffffff, #161b22);
      --surface-subtle: light-dark(#f3f4f6, #1c2128);
      --border: light-dark(#d0d7de, #30363d);
      --text: light-dark(#1f2328, #e6edf3);
      --muted: light-dark(#59636e, #8b949e);
      --ok: light-dark(#1a7f37, #3fb950);
      --ok-bg: light-dark(#dafbe1, rgba(63, 185, 80, 0.14));
      --warn: light-dark(#9a6700, #d29922);
      --warn-bg: light-dark(#fff8c5, rgba(210, 153, 34, 0.15));
      --suspect: light-dark(#bc4c00, #f0883e);
      --suspect-bg: light-dark(#fff1e5, rgba(240, 136, 62, 0.15));
      --err: light-dark(#cf222e, #f85149);
      --err-bg: light-dark(#ffebe9, rgba(248, 81, 73, 0.15));
      --info: light-dark(#0969da, #58a6ff);
      --info-bg: light-dark(#ddf4ff, rgba(88, 166, 255, 0.14));
      --neutral: light-dark(#6e7781, #8b949e);
      --neutral-bg: light-dark(#eaeef2, rgba(139, 148, 158, 0.15));
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      font-family: var(--sans);
      background: var(--bg);
      color: var(--text);
      font-size: 14px;
      line-height: 1.5;
    }

    .topbar {
      background: var(--surface);
      border-bottom: 1px solid var(--border);
    }

    .topbar-inner,
    .container {
      max-width: 1040px;
      margin: 0 auto;
      padding: 0 20px;
    }

    .topbar-inner {
      min-height: 56px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      padding-top: 10px;
      padding-bottom: 10px;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .brand h1 {
      margin: 0;
      font-size: 16px;
      font-weight: 600;
      letter-spacing: -0.01em;
    }

    .live-meta {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 12px;
      color: var(--muted);
    }

    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--ok);
    }

    .dot.error { background: var(--err); }

    .actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .btn {
      font-family: inherit;
      font-size: 12px;
      font-weight: 500;
      padding: 5px 10px;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      text-decoration: none;
      cursor: pointer;
    }

    .btn:hover { background: var(--surface-subtle); }

    .btn.active {
      border-color: var(--info);
      color: var(--info);
    }

    .container {
      padding-top: 24px;
      padding-bottom: 48px;
      display: flex;
      flex-direction: column;
      gap: 20px;
    }

    .status-banner {
      background: var(--surface);
      border: 1px solid var(--border);
      border-left: 4px solid var(--neutral);
      border-radius: 6px;
      padding: 14px 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }

    .status-banner.healthy { border-left-color: var(--ok); }
    .status-banner.degraded { border-left-color: var(--warn); }
    .status-banner.unhealthy { border-left-color: var(--err); }
    .status-banner.starting { border-left-color: var(--info); }

    .banner-title {
      font-size: 16px;
      font-weight: 600;
      margin: 0;
    }

    .banner-summary {
      font-size: 13px;
      color: var(--muted);
      font-family: var(--mono);
    }

    .error-banner {
      display: none;
      padding: 10px 14px;
      border-radius: 6px;
      border: 1px solid var(--err);
      background: var(--err-bg);
      color: var(--err);
      font-size: 13px;
    }

    .error-banner.show { display: block; }

    .section {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 6px;
      overflow: hidden;
    }

    .section-head {
      padding: 12px 16px;
      background: var(--surface-subtle);
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }

    .section-head h2 {
      margin: 0;
      font-size: 14px;
      font-weight: 600;
    }

    .section-meta {
      font-size: 12px;
      color: var(--muted);
      font-family: var(--mono);
    }

    .service-list {
      display: flex;
      flex-direction: column;
    }

    .service-row {
      padding: 14px 16px;
      border-bottom: 1px solid var(--border);
      display: grid;
      grid-template-columns: minmax(180px, 1.4fr) auto minmax(170px, auto) auto;
      align-items: center;
      gap: 16px;
    }

    .service-row:last-child { border-bottom: 0; }

    .svc-name {
      font-weight: 600;
      font-size: 14px;
    }

    .svc-detail {
      font-size: 12px;
      color: var(--muted);
      font-family: var(--mono);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .uptime-bars {
      display: inline-flex;
      align-items: center;
      gap: 3px;
      height: 22px;
    }

    .bar {
      width: 5px;
      height: 18px;
      border-radius: 2px;
      background: var(--neutral-bg);
    }

    .bar.healthy { background: var(--ok); }
    .bar.degraded { background: var(--warn); }
    .bar.suspect { background: var(--suspect); }
    .bar.unhealthy { background: var(--err); }
    .bar.starting { background: var(--info); }

    .svc-metrics {
      display: flex;
      gap: 14px;
      font-family: var(--mono);
      font-size: 12px;
      color: var(--muted);
      justify-content: flex-end;
    }

    .svc-metrics strong {
      color: var(--text);
      font-weight: 600;
    }

    .badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 500;
      font-family: var(--mono);
      text-transform: lowercase;
    }

    .badge.healthy, .badge.ready, .badge.recovered {
      color: var(--ok);
      background: var(--ok-bg);
    }
    .badge.degraded { color: var(--warn); background: var(--warn-bg); }
    .badge.suspect { color: var(--suspect); background: var(--suspect-bg); }
    .badge.unhealthy { color: var(--err); background: var(--err-bg); }
    .badge.starting { color: var(--info); background: var(--info-bg); }
    .badge.unknown { color: var(--neutral); background: var(--neutral-bg); }

    .timeline {
      max-height: 260px;
      overflow-y: auto;
    }

    .event-row {
      padding: 10px 16px;
      border-bottom: 1px solid var(--border);
      display: grid;
      grid-template-columns: 96px 140px 1fr auto;
      align-items: center;
      gap: 12px;
      font-size: 13px;
    }

    .event-row:last-child { border-bottom: 0; }

    .event-detail {
      color: var(--muted);
      font-family: var(--mono);
      font-size: 12px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .event-time {
      color: var(--muted);
      font-family: var(--mono);
      font-size: 12px;
    }

    .filters {
      display: flex;
      gap: 8px;
    }

    select {
      font-family: inherit;
      font-size: 12px;
      padding: 4px 8px;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
    }

    .table-wrapper {
      overflow: auto;
      max-inline-size: 100%;
      max-block-size: min(440px, 70vh);
      container-type: inline-size;
    }

    table {
      width: 100%;
      border-collapse: separate;
      border-spacing: 0;
      font-size: 13px;
      --label-1: "Time";
      --label-2: "Service";
      --label-3: "Status";
      --label-4: "Latency";
      --label-5: "Fails";
      --label-6: "Detail";
    }

    thead {
      position: sticky;
      inset-block-start: 0;
      z-index: 1;
      background: var(--surface-subtle);
    }

    th, td {
      padding: 8px 14px;
      text-align: left;
      border-bottom: 1px solid var(--border);
      white-space: nowrap;
    }

    th {
      font-size: 12px;
      font-weight: 600;
      color: var(--muted);
    }

    td.mono { font-family: var(--mono); font-size: 12px; }
    td.detail-cell { max-width: 340px; overflow: hidden; text-overflow: ellipsis; }

    .empty {
      padding: 20px 16px;
      color: var(--muted);
      font-size: 13px;
    }

    footer {
      font-size: 12px;
      color: var(--muted);
      text-align: center;
    }

    @media (max-width: 780px) {
      .service-row {
        grid-template-columns: 1fr auto;
      }
      .uptime-bars, .svc-metrics {
        grid-column: 1 / -1;
        justify-content: flex-start;
      }
      .event-row {
        grid-template-columns: 90px 1fr auto;
      }
      .event-detail { grid-column: 1 / -1; }
    }

    @container (width < 600px) {
      table, thead, tbody, tr, th, td { display: block; }
      thead { display: none; }
      tr {
        border-bottom: 1px solid var(--border);
        padding: 8px 12px;
      }
      td {
        border-bottom: 0;
        padding: 3px 0;
        white-space: normal;
      }
      td:nth-child(1)::before { content: var(--label-1) ": "; font-weight: 600; color: var(--muted); }
      td:nth-child(2)::before { content: var(--label-2) ": "; font-weight: 600; color: var(--muted); }
      td:nth-child(3)::before { content: var(--label-3) ": "; font-weight: 600; color: var(--muted); }
      td:nth-child(4)::before { content: var(--label-4) ": "; font-weight: 600; color: var(--muted); }
      td:nth-child(5)::before { content: var(--label-5) ": "; font-weight: 600; color: var(--muted); }
      td:nth-child(6)::before { content: var(--label-6) ": "; font-weight: 600; color: var(--muted); }
    }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand">
        <h1>Server Health Check</h1>
        <span class="live-meta">
          <span id="liveDot" class="dot" aria-hidden="true"></span>
          <span id="lastUpdated">Connecting…</span>
        </span>
      </div>
      <div class="actions">
        <button id="toggleAuto" class="btn active" type="button">Auto-refresh: ON (5s)</button>
        <button id="refreshBtn" class="btn" type="button">Refresh</button>
        <a class="btn" href="/api/status" target="_blank" rel="noopener">JSON</a>
        <a class="btn" href="http://127.0.0.1:9091/alerts" target="_blank" rel="noopener">Prometheus</a>
        <a class="btn" href="http://127.0.0.1:3000" target="_blank" rel="noopener">Grafana</a>
      </div>
    </div>
  </header>

  <main class="container">
    <div id="errorBanner" class="error-banner" role="alert"></div>

    <section id="statusBanner" class="status-banner" aria-live="polite">
      <h2 id="bannerTitle" class="banner-title">Loading system status…</h2>
      <div id="bannerSummary" class="banner-summary">—</div>
    </section>

    <section class="section">
      <div class="section-head">
        <h2>Monitored Services</h2>
        <span id="serviceMeta" class="section-meta">0 services</span>
      </div>
      <div id="serviceList" class="service-list">
        <div class="empty">Waiting for live data from <code>/api/status</code>…</div>
      </div>
    </section>

    <section class="section">
      <div class="section-head">
        <h2>State Transitions</h2>
        <span id="transitionCount" class="section-meta">0 events</span>
      </div>
      <div id="transitionList" class="timeline">
        <div class="empty">No state transitions recorded yet.</div>
      </div>
    </section>

    <section class="section">
      <div class="section-head">
        <h2 id="probe-log-heading">Recent Probe Log</h2>
        <div class="filters">
          <select id="serviceFilter" aria-label="Filter by service">
            <option value="all">All services</option>
          </select>
          <select id="statusFilter" aria-label="Filter by status">
            <option value="all">All statuses</option>
            <option value="healthy">healthy</option>
            <option value="degraded">degraded</option>
            <option value="suspect">suspect</option>
            <option value="unhealthy">unhealthy</option>
            <option value="starting">starting</option>
          </select>
        </div>
      </div>
      <div tabindex="0" role="region" aria-labelledby="probe-log-heading" class="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>Time</th>
              <th>Service</th>
              <th>Status</th>
              <th>Latency</th>
              <th>Fails</th>
              <th>Detail</th>
            </tr>
          </thead>
          <tbody id="checksBody">
            <tr><td colspan="6" class="empty">No probe results recorded yet.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <footer>
      Data source: live <code>/api/status</code> response only — zero placeholder or mock records.
    </footer>
  </main>

  <script>
    (() => {
      const POLL_MS = 5000;
      let autoRefresh = true;
      let timer = null;
      let latestChecks = [];
      const $ = (id) => document.getElementById(id);

      function el(tag, className, text) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined && text !== null) node.textContent = String(text);
        return node;
      }

      function formatTime(iso) {
        if (!iso) return "—";
        const d = new Date(iso);
        if (Number.isNaN(d.getTime())) return String(iso);
        return d.toLocaleTimeString([], { hour12: false });
      }

      function formatLatency(value) {
        if (typeof value !== "number" || !Number.isFinite(value)) return "—";
        return `${value.toFixed(value >= 100 ? 0 : 1)} ms`;
      }

      function renderBanner(services) {
        const entries = Object.values(services);
        const counts = { healthy: 0, degraded: 0, failing: 0, starting: 0 };
        for (const s of entries) {
          if (s.status === "healthy") counts.healthy++;
          else if (s.status === "degraded") counts.degraded++;
          else if (s.status === "suspect" || s.status === "unhealthy") counts.failing++;
          else counts.starting++;
        }
        const banner = $("statusBanner");
        banner.className = "status-banner";
        if (!entries.length) {
          $("bannerTitle").textContent = "Waiting for service checks…";
        } else if (counts.failing > 0) {
          banner.classList.add("unhealthy");
          $("bannerTitle").textContent = `${counts.failing} Service${counts.failing > 1 ? "s" : ""} Experiencing Outage`;
        } else if (counts.degraded > 0) {
          banner.classList.add("degraded");
          $("bannerTitle").textContent = "Partial Performance Degradation";
        } else if (counts.starting > 0 && counts.healthy === 0) {
          banner.classList.add("starting");
          $("bannerTitle").textContent = "Services Initializing";
        } else {
          banner.classList.add("healthy");
          $("bannerTitle").textContent = "All Systems Operational";
        }
        $("bannerSummary").textContent =
          `${counts.healthy}/${entries.length} healthy · ${counts.degraded} degraded · ${counts.failing} failing`;
      }

      function renderServices(services, checks) {
        const list = $("serviceList");
        list.textContent = "";
        const names = Object.keys(services).sort();
        $("serviceMeta").textContent =
          `${names.length} service${names.length === 1 ? "" : "s"} · ${checks.length} recent probe${checks.length === 1 ? "" : "s"}`;
        if (!names.length) {
          list.appendChild(el("div", "empty", "No services reported yet by /api/status."));
          return;
        }
        const checksByService = {};
        for (const row of checks) {
          if (!checksByService[row.service]) checksByService[row.service] = [];
          checksByService[row.service].push(row);
        }
        for (const name of names) {
          const state = services[name];
          const svcChecks = checksByService[name] || [];
          const latest = svcChecks[0] || null;
          const recent20 = svcChecks.slice(0, 20).reverse();
          const samples = recent20
            .map((r) => r.latency_ms)
            .filter((v) => typeof v === "number" && Number.isFinite(v));
          const avg = samples.length
            ? samples.reduce((a, b) => a + b, 0) / samples.length
            : null;

          const row = el("div", "service-row");

          const info = el("div");
          info.style.minWidth = "0";
          info.appendChild(el("div", "svc-name", name));
          info.appendChild(
            el("div", "svc-detail", latest ? latest.detail : "Waiting for first probe…")
          );

          const bars = el("div", "uptime-bars");
          bars.title = "Last 20 probes (oldest to newest)";
          const pad = Math.max(0, 20 - recent20.length);
          for (let i = 0; i < pad; i++) {
            bars.appendChild(el("span", "bar"));
          }
          for (const c of recent20) {
            const bar = el("span", `bar ${c.status || "unknown"}`);
            bar.title = `${formatTime(c.timestamp)} · ${c.status} · ${formatLatency(c.latency_ms)}`;
            bars.appendChild(bar);
          }

          const metrics = el("div", "svc-metrics");
          const mLatest = el("span");
          mLatest.append("latest ");
          mLatest.appendChild(el("strong", "", latest ? formatLatency(latest.latency_ms) : "—"));
          const mAvg = el("span");
          mAvg.append("avg ");
          mAvg.appendChild(el("strong", "", avg !== null ? formatLatency(avg) : "—"));
          const mFails = el("span");
          mFails.append("fails ");
          mFails.appendChild(el("strong", "", String(state.consecutive_failures ?? 0)));
          metrics.append(mLatest, mAvg, mFails);

          const badge = el("span", `badge ${state.status || "unknown"}`, state.status || "unknown");

          row.append(info, bars, metrics, badge);
          list.appendChild(row);
        }
      }

      function renderTransitions(transitions) {
        const list = $("transitionList");
        list.textContent = "";
        $("transitionCount").textContent =
          `${transitions.length} event${transitions.length === 1 ? "" : "s"}`;
        if (!transitions.length) {
          list.appendChild(el("div", "empty", "No state transitions recorded yet."));
          return;
        }
        for (const row of transitions.slice(0, 40)) {
          const item = el("div", "event-row");
          const badge = el("span", `badge ${row.event || row.status || "unknown"}`, row.event || "event");
          const svc = el("strong", "", row.service);
          const detail = el("span", "event-detail", row.detail || row.status || "");
          const time = el("span", "event-time", formatTime(row.timestamp));
          item.append(badge, svc, detail, time);
          list.appendChild(item);
        }
      }

      function syncServiceFilter(services) {
        const select = $("serviceFilter");
        const current = select.value;
        const names = Object.keys(services).sort();
        const existing = Array.from(select.options).map((o) => o.value);
        const desired = ["all", ...names];
        if (existing.join("|") === desired.join("|")) return;
        select.textContent = "";
        const allOpt = el("option", "", "All services");
        allOpt.value = "all";
        select.appendChild(allOpt);
        for (const name of names) {
          const opt = el("option", "", name);
          opt.value = name;
          select.appendChild(opt);
        }
        select.value = desired.includes(current) ? current : "all";
      }

      function renderChecks() {
        const body = $("checksBody");
        body.textContent = "";
        const svcFilter = $("serviceFilter").value;
        const statusFilter = $("statusFilter").value;
        const filtered = latestChecks.filter((row) => {
          if (svcFilter !== "all" && row.service !== svcFilter) return false;
          if (statusFilter !== "all" && row.status !== statusFilter) return false;
          return true;
        });
        if (!filtered.length) {
          const tr = el("tr");
          const td = el("td", "empty", "No matching probe results.");
          td.colSpan = 6;
          tr.appendChild(td);
          body.appendChild(tr);
          return;
        }
        for (const row of filtered.slice(0, 60)) {
          const tr = el("tr");
          tr.appendChild(el("td", "mono", formatTime(row.timestamp)));
          tr.appendChild(el("td", "", row.service));
          const statusTd = el("td");
          statusTd.appendChild(el("span", `badge ${row.status || "unknown"}`, row.status || "unknown"));
          tr.appendChild(statusTd);
          tr.appendChild(el("td", "mono", formatLatency(row.latency_ms)));
          tr.appendChild(el("td", "mono", String(row.consecutive_failures ?? 0)));
          const detailTd = el("td", "mono detail-cell", row.detail || "");
          detailTd.title = row.detail || "";
          tr.appendChild(detailTd);
          body.appendChild(tr);
        }
      }

      async function fetchStatus() {
        const dot = $("liveDot");
        const banner = $("errorBanner");
        try {
          const response = await fetch("/api/status", { cache: "no-store" });
          if (!response.ok) throw new Error(`HTTP ${response.status} from /api/status`);
          const data = await response.json();
          const services = data.services || {};
          const history = data.history || {};
          const checks = Array.isArray(history.checks) ? history.checks : [];
          const transitions = Array.isArray(history.transitions) ? history.transitions : [];
          latestChecks = checks;
          renderBanner(services);
          renderServices(services, checks);
          renderTransitions(transitions);
          syncServiceFilter(services);
          renderChecks();
          dot.classList.remove("error");
          banner.classList.remove("show");
          $("lastUpdated").textContent = `Live · updated ${new Date().toLocaleTimeString([], { hour12: false })}`;
        } catch (err) {
          dot.classList.add("error");
          banner.textContent = `Unable to fetch live status: ${err.message}`;
          banner.classList.add("show");
          $("lastUpdated").textContent = "Connection issue";
        }
      }

      function schedule() {
        if (timer) clearInterval(timer);
        if (autoRefresh) timer = setInterval(fetchStatus, POLL_MS);
      }

      $("refreshBtn").addEventListener("click", fetchStatus);
      $("toggleAuto").addEventListener("click", () => {
        autoRefresh = !autoRefresh;
        const btn = $("toggleAuto");
        btn.classList.toggle("active", autoRefresh);
        btn.textContent = `Auto-refresh: ${autoRefresh ? "ON (5s)" : "OFF"}`;
        schedule();
      });
      $("serviceFilter").addEventListener("change", renderChecks);
      $("statusFilter").addEventListener("change", renderChecks);
      fetchStatus();
      schedule();
    })();
  </script>
</body>
</html>
"""


def render_status_dashboard_html() -> bytes:
    """Return the encoded single-page HTML dashboard."""
    return DASHBOARD_HTML.encode("utf-8")
