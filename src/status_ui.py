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
  <script>
    try {
      const saved = localStorage.getItem("color-scheme");
      if (saved === "light" || saved === "dark") {
        document.querySelector('meta[name="color-scheme"]').content = saved;
      }
    } catch (_) {}
  </script>
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none'%3E%3Cpath d='M12 2L4 5.2v6.1c0 5.1 3.4 9.7 8 10.9 4.6-1.2 8-5.8 8-10.9V5.2L12 2z' fill='%230f172a'/%3E%3Cpath d='M4.5 12h2.8l1.6-3.8 2.1 7.2 1.7-3.4h1.3' stroke='%23ffffff' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'/%3E%3Crect x='14' y='8' width='4.5' height='2.2' rx='0.6' fill='%23ffffff'/%3E%3Crect x='14' y='11.2' width='4.5' height='2.2' rx='0.6' fill='%233b82f6'/%3E%3Crect x='14' y='14.4' width='4.5' height='2.2' rx='0.6' fill='%23ffffff'/%3E%3C/svg%3E">
  <title>Server Health Check — System Status</title>
  <style>
    :root {
      color-scheme: light dark;
      --bg: light-dark(#f6f8fa, #0d1117);
      --surface: light-dark(#ffffff, #161b22);
      --surface-subtle: light-dark(#f3f4f6, #1c2128);
      --surface-hover: light-dark(#f0f3f6, #21262d);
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

    :root:has(> head > meta[name="color-scheme"][content="dark"]) {
      color-scheme: dark;
    }

    :root:has(> head > meta[name="color-scheme"][content="light"]) {
      color-scheme: light;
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
      max-width: 1120px;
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
      flex-wrap: wrap;
    }

    .brand-logo {
      width: 26px;
      height: 26px;
      flex-shrink: 0;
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
      font-family: var(--mono);
    }

    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--ok);
    }

    .dot.stale { background: var(--warn); }
    .dot.error { background: var(--err); }

    .actions {
      display: flex;
      align-items: center;
      gap: 6px;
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

    .btn-sm {
      padding: 3px 8px;
      font-size: 11px;
    }

    .container {
      padding-top: 20px;
      padding-bottom: 40px;
      display: flex;
      flex-direction: column;
      gap: 18px;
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
      font-size: 12px;
      color: var(--muted);
      font-family: var(--mono);
    }

    .alert-banner {
      display: none;
      padding: 10px 14px;
      border-radius: 6px;
      border: 1px solid var(--err);
      background: var(--err-bg);
      color: var(--err);
      font-size: 13px;
    }

    .alert-banner.warn {
      border-color: var(--warn);
      background: var(--warn-bg);
      color: var(--warn);
    }

    .alert-banner.show { display: block; }

    .section {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 6px;
      overflow: hidden;
    }

    .section.incidents { border-color: var(--err); }

    .section-head {
      padding: 10px 16px;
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
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }

    .section-meta {
      font-size: 12px;
      color: var(--muted);
      font-family: var(--mono);
    }

    .incident-row {
      padding: 12px 16px;
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }

    .incident-row:last-child { border-bottom: 0; }

    .incident-main {
      display: flex;
      flex-direction: column;
      gap: 3px;
      min-width: 0;
    }

    .incident-title {
      display: flex;
      align-items: center;
      gap: 8px;
      font-weight: 600;
      flex-wrap: wrap;
    }

    .incident-detail {
      font-family: var(--mono);
      font-size: 12px;
      color: var(--muted);
    }

    .incident-actions {
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .cmd-pill {
      font-family: var(--mono);
      font-size: 11px;
      padding: 4px 8px;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: var(--surface-subtle);
      color: var(--text);
      max-width: 340px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .service-list {
      display: flex;
      flex-direction: column;
    }

    .service-row {
      padding: 13px 16px;
      border-bottom: 1px solid var(--border);
      display: grid;
      grid-template-columns: minmax(210px, 1.5fr) auto minmax(250px, auto) auto;
      align-items: center;
      gap: 16px;
      cursor: pointer;
    }

    .service-row:hover { background: var(--surface-hover); }
    .service-row.selected {
      background: var(--info-bg);
      box-shadow: inset 3px 0 0 var(--info);
    }
    .service-row:last-child { border-bottom: 0; }

    .svc-header {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .svc-name {
      font-weight: 600;
      font-size: 14px;
    }

    .type-tag {
      font-family: var(--mono);
      font-size: 11px;
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 4px;
      padding: 0 5px;
      text-transform: uppercase;
    }

    .svc-target {
      font-family: var(--mono);
      font-size: 12px;
      color: var(--muted);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .svc-detail {
      font-size: 12px;
      color: var(--muted);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .uptime-col {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      gap: 4px;
    }

    .uptime-bars {
      display: inline-flex;
      align-items: center;
      gap: 3px;
      height: 20px;
    }

    .bar {
      width: 5px;
      height: 16px;
      border-radius: 2px;
      background: var(--neutral-bg);
    }

    .bar.healthy { background: var(--ok); }
    .bar.degraded { background: var(--warn); }
    .bar.suspect { background: var(--suspect); }
    .bar.unhealthy { background: var(--err); }
    .bar.starting { background: var(--info); }

    .budget-wrap {
      width: 100%;
      display: flex;
      align-items: center;
      gap: 6px;
      font-family: var(--mono);
      font-size: 11px;
      color: var(--muted);
    }

    .budget-track {
      flex: 1;
      height: 4px;
      border-radius: 99px;
      background: var(--neutral-bg);
      overflow: hidden;
      min-width: 72px;
    }

    .budget-fill { height: 100%; background: var(--ok); }
    .budget-fill.warn { background: var(--warn); }
    .budget-fill.over { background: var(--err); }

    .svc-metrics {
      display: grid;
      grid-template-columns: repeat(4, auto);
      gap: 12px;
      font-family: var(--mono);
      font-size: 12px;
      color: var(--muted);
      text-align: right;
    }

    .svc-metrics .m-label {
      display: block;
      font-size: 10px;
      text-transform: uppercase;
      color: var(--muted);
    }

    .svc-metrics strong {
      color: var(--text);
      font-weight: 600;
    }

    .svc-end {
      display: inline-flex;
      align-items: center;
      gap: 8px;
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

    .filter-chip {
      display: none;
      align-items: center;
      gap: 6px;
      font-size: 12px;
      font-family: var(--mono);
      padding: 2px 8px;
      border-radius: 999px;
      background: var(--info-bg);
      color: var(--info);
    }

    .filter-chip.show { display: inline-flex; }

    .filter-chip button {
      border: 0;
      background: none;
      color: inherit;
      cursor: pointer;
      font-weight: 700;
      padding: 0 2px;
    }

    .timeline {
      max-height: 240px;
      overflow-y: auto;
    }

    .event-row {
      padding: 9px 16px;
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
      flex-wrap: wrap;
      align-items: center;
    }

    select, input[type="search"] {
      font-family: inherit;
      font-size: 12px;
      padding: 4px 8px;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
    }

    input[type="search"] { min-width: 170px; }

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

    dialog {
      border: 1px solid var(--border);
      border-radius: 8px;
      background: var(--surface);
      color: var(--text);
      padding: 0;
      width: min(560px, 92vw);
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.28);
    }

    dialog::backdrop {
      background: rgba(0, 0, 0, 0.45);
    }

    .dlg-head {
      padding: 12px 16px;
      background: var(--surface-subtle);
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }

    .dlg-head h3 {
      margin: 0;
      font-size: 15px;
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }

    .dlg-body {
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }

    .dlg-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 10px;
    }

    .dlg-stat {
      padding: 8px 10px;
      border: 1px solid var(--border);
      border-radius: 6px;
      font-family: var(--mono);
    }

    .dlg-stat span {
      display: block;
      font-size: 10px;
      color: var(--muted);
      text-transform: uppercase;
    }

    .dlg-stat strong { font-size: 13px; }

    .dlg-code-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 8px 10px;
      border: 1px solid var(--border);
      border-radius: 6px;
      background: var(--surface-subtle);
      font-family: var(--mono);
      font-size: 12px;
    }

    .dlg-code-row code {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    footer {
      font-size: 12px;
      color: var(--muted);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      padding-top: 6px;
      border-top: 1px solid var(--border);
    }

    footer a {
      color: var(--text);
      text-decoration: none;
      font-weight: 500;
    }

    footer a:hover { text-decoration: underline; }

    @media (max-width: 860px) {
      .service-row {
        grid-template-columns: 1fr auto;
      }
      .uptime-col, .svc-metrics {
        grid-column: 1 / -1;
        justify-content: flex-start;
        text-align: left;
      }
      .event-row {
        grid-template-columns: 90px 1fr auto;
      }
      .event-detail { grid-column: 1 / -1; }
      .dlg-grid { grid-template-columns: repeat(2, 1fr); }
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
        <svg class="brand-logo" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path d="M12 2L4 5.2v6.1c0 5.1 3.4 9.7 8 10.9 4.6-1.2 8-5.8 8-10.9V5.2L12 2z" fill="#0f172a" stroke="#334155" stroke-width="0.8"/>
          <path d="M4.5 12h2.8l1.6-3.8 2.1 7.2 1.7-3.4h1.3" stroke="#ffffff" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
          <rect x="14" y="8" width="4.5" height="2.2" rx="0.6" fill="#ffffff"/>
          <rect x="14" y="11.2" width="4.5" height="2.2" rx="0.6" fill="#3b82f6"/>
          <rect x="14" y="14.4" width="4.5" height="2.2" rx="0.6" fill="#ffffff"/>
        </svg>
        <h1>Server Health Check</h1>
        <span class="live-meta">
          <span id="liveDot" class="dot" aria-hidden="true"></span>
          <span id="lastUpdated">Connecting…</span>
        </span>
      </div>
      <div class="actions">
        <button id="toggleAuto" class="btn active" type="button">Auto: ON (5s)</button>
        <button id="refreshBtn" class="btn" type="button" title="Shortcut: r">Refresh</button>
        <button id="notifyBtn" class="btn" type="button" title="Browser notification on outage">Alerts: OFF</button>
        <button id="themeBtn" class="btn" type="button" title="Switch light / dark / system theme">Theme</button>
        <a class="btn" href="/api/status" target="_blank" rel="noopener">JSON</a>
        <a class="btn" href="http://127.0.0.1:9091/alerts" target="_blank" rel="noopener">Prometheus</a>
        <a class="btn" href="http://127.0.0.1:3000" target="_blank" rel="noopener">Grafana</a>
      </div>
    </div>
  </header>

  <main class="container">
    <div id="errorBanner" class="alert-banner" role="alert"></div>
    <div id="staleBanner" class="alert-banner warn" role="status"></div>

    <section id="statusBanner" class="status-banner" aria-live="polite">
      <h2 id="bannerTitle" class="banner-title">Loading system status…</h2>
      <div id="bannerSummary" class="banner-summary">—</div>
    </section>

    <section id="incidentsSection" class="section incidents" hidden>
      <div class="section-head">
        <h2>Active Incidents &amp; Diagnostics</h2>
        <span id="incidentCount" class="section-meta">0 active</span>
      </div>
      <div id="incidentsList"></div>
    </section>

    <section class="section">
      <div class="section-head">
        <h2>
          Monitored Services
          <span id="drilldownChip" class="filter-chip">
            <span id="drilldownLabel"></span>
            <button id="clearDrilldown" type="button" title="Clear service filter">&times;</button>
          </span>
        </h2>
        <span id="serviceMeta" class="section-meta">0 services · click row to filter</span>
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
          <input id="searchInput" type="search" placeholder="Search (shortcut: /)…" aria-label="Search probe log">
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
          <button id="exportCsvBtn" class="btn" type="button">Export CSV</button>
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
      <span>Maintained by <a href="https://github.com/Attrivishal/server-health-check" target="_blank" rel="noopener">Vishal Attri</a> · live <code>/api/status</code> data only</span>
      <span class="section-meta">Shortcuts: <code>/</code> search · <code>r</code> refresh · <code>Esc</code> clear</span>
    </footer>
  </main>

  <dialog id="inspectorDialog" closedby="any" aria-labelledby="inspectorTitle">
    <div class="dlg-head">
      <h3 id="inspectorTitle">Service Inspector</h3>
      <form method="dialog">
        <button class="btn btn-sm" type="submit">Close</button>
      </form>
    </div>
    <div id="inspectorBody" class="dlg-body"></div>
  </dialog>

  <script>
    (() => {
      const POLL_SEC = 5;
      let countdown = POLL_SEC;
      let autoRefresh = true;
      let notifyEnabled = false;
      let selectedService = null;
      let latestServices = {};
      let latestChecks = [];
      let latestTransitions = [];
      let lastFilteredChecks = [];
      let previousStatuses = null;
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

      function formatDuration(ms) {
        if (!Number.isFinite(ms) || ms < 0) return "0s";
        const totalSec = Math.floor(ms / 1000);
        const h = Math.floor(totalSec / 3600);
        const m = Math.floor((totalSec % 3600) / 60);
        const s = totalSec % 60;
        if (h > 0) return `${h}h ${m}m`;
        if (m > 0) return `${m}m ${s}s`;
        return `${s}s`;
      }

      function formatLatency(value) {
        if (typeof value !== "number" || !Number.isFinite(value)) return "—";
        return `${value.toFixed(value >= 100 ? 0 : 1)} ms`;
      }

      function percentile(sorted, p) {
        if (!sorted.length) return null;
        const idx = Math.min(sorted.length - 1, Math.ceil((p / 100) * sorted.length) - 1);
        return sorted[Math.max(0, idx)];
      }

      function debugCommand(svc) {
        if (!svc || !svc.target) return "";
        if (svc.type === "tcp") {
          const [host, port] = String(svc.target).split(":");
          return `nc -zv ${host} ${port || 80}`;
        }
        return `curl -i --max-time 5 ${svc.target}`;
      }

      function copyWithFeedback(btn, text) {
        if (!navigator.clipboard) return;
        navigator.clipboard.writeText(text).then(() => {
          const prev = btn.textContent;
          btn.textContent = "Copied";
          setTimeout(() => { btn.textContent = prev; }, 1400);
        }).catch(() => {});
      }

      function updateThemeButton() {
        const meta = document.querySelector('meta[name="color-scheme"]');
        const mode = meta ? meta.content : "light dark";
        const sysDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
        const resolved = mode === "light dark" ? (sysDark ? "dark" : "light") : mode;
        $("themeBtn").textContent = mode === "light dark" ? `Theme: Auto (${resolved})` : `Theme: ${mode}`;
      }

      function toggleTheme() {
        const meta = document.querySelector('meta[name="color-scheme"]');
        const sysDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
        const current = meta.content === "light dark" ? (sysDark ? "dark" : "light") : meta.content;
        const target = current === "dark" ? "light" : "dark";
        const sysResolved = sysDark ? "dark" : "light";
        if (target === sysResolved) {
          meta.content = "light dark";
          try { localStorage.removeItem("color-scheme"); } catch (_) {}
        } else {
          meta.content = target;
          try { localStorage.setItem("color-scheme", target); } catch (_) {}
        }
        updateThemeButton();
      }

      function maybeNotifyOutages(services) {
        if (!notifyEnabled || !("Notification" in window) || Notification.permission !== "granted") {
          previousStatuses = Object.fromEntries(Object.entries(services).map(([k, v]) => [k, v.status]));
          return;
        }
        if (previousStatuses) {
          for (const [name, state] of Object.entries(services)) {
            const prev = previousStatuses[name];
            if (prev && prev !== state.status && ["unhealthy", "degraded"].includes(state.status)) {
              new Notification(`Server Health Check: ${name}`, {
                body: `Status changed from ${prev} to ${state.status}`,
              });
            }
          }
        }
        previousStatuses = Object.fromEntries(Object.entries(services).map(([k, v]) => [k, v.status]));
      }

      function openInspector(name) {
        const state = latestServices[name];
        if (!state) return;
        const svcChecks = latestChecks.filter((c) => c.service === name);
        const samples = svcChecks
          .map((c) => c.latency_ms)
          .filter((v) => typeof v === "number" && Number.isFinite(v))
          .sort((a, b) => a - b);
        const okCount = svcChecks.filter((c) => c.status === "healthy" || c.status === "degraded").length;
        const uptime = svcChecks.length ? `${((okCount / svcChecks.length) * 100).toFixed(1)}%` : "—";

        const title = $("inspectorTitle");
        title.textContent = "";
        title.append(el("span", "", name), el("span", `badge ${state.status || "unknown"}`, state.status || "unknown"));

        const body = $("inspectorBody");
        body.textContent = "";

        const metaLine = el(
          "div",
          "section-meta",
          `${state.type ? state.type.toUpperCase() + " · " : ""}${state.target || "target unknown"} · ever_healthy: ${state.ever_healthy ? "true" : "false"} · grace: ${state.startup_grace_seconds ?? 0}s`
        );
        body.appendChild(metaLine);

        const grid = el("div", "dlg-grid");
        const addStat = (label, val) => {
          const box = el("div", "dlg-stat");
          box.append(el("span", "", label), el("strong", "", val));
          grid.appendChild(box);
        };
        addStat("Uptime", uptime);
        addStat("p50", samples.length ? formatLatency(percentile(samples, 50)) : "—");
        addStat("p95", samples.length ? formatLatency(percentile(samples, 95)) : "—");
        addStat("Max", samples.length ? formatLatency(samples[samples.length - 1]) : "—");
        body.appendChild(grid);

        const promql = `monitor_service_status{service="${name}"}`;
        const promRow = el("div", "dlg-code-row");
        promRow.appendChild(el("code", "", promql));
        const copyProm = el("button", "btn btn-sm", "Copy PromQL");
        copyProm.type = "button";
        copyProm.addEventListener("click", () => copyWithFeedback(copyProm, promql));
        promRow.appendChild(copyProm);
        body.appendChild(promRow);

        const cmd = debugCommand(state);
        if (cmd) {
          const cmdRow = el("div", "dlg-code-row");
          cmdRow.appendChild(el("code", "", cmd));
          const copyCmd = el("button", "btn btn-sm", "Copy probe");
          copyCmd.type = "button";
          copyCmd.addEventListener("click", () => copyWithFeedback(copyCmd, cmd));
          cmdRow.appendChild(copyCmd);
          body.appendChild(cmdRow);
        }

        $("inspectorDialog").showModal();
      }

      function checkStaleness(checks, thresholds) {
        const banner = $("staleBanner");
        const dot = $("liveDot");
        const interval = (thresholds && Number(thresholds.check_interval_seconds)) || 9;
        if (!checks.length) {
          banner.classList.remove("show");
          dot.classList.remove("stale");
          return;
        }
        const latestTs = new Date(checks[0].timestamp).getTime();
        if (Number.isNaN(latestTs)) return;
        const ageSec = Math.floor((Date.now() - latestTs) / 1000);
        if (ageSec > interval * 2 + 5) {
          banner.textContent =
            `Monitor telemetry may be stale: last completed probe was ${ageSec}s ago (expected every ${interval}s).`;
          banner.classList.add("show");
          dot.classList.add("stale");
        } else {
          banner.classList.remove("show");
          dot.classList.remove("stale");
        }
      }

      function renderBanner(services, thresholds) {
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
        const cfgText = thresholds
          ? ` · interval ${thresholds.check_interval_seconds}s · fail after ${thresholds.max_consecutive_failures}`
          : "";
        $("bannerSummary").textContent =
          `${counts.healthy}/${entries.length} healthy · ${counts.degraded} degraded · ${counts.failing} failing${cfgText}`;
      }

      function renderIncidents(services, checks, transitions) {
        const section = $("incidentsSection");
        const list = $("incidentsList");
        list.textContent = "";
        const activeNames = Object.keys(services)
          .sort()
          .filter((n) => ["unhealthy", "suspect", "degraded"].includes(services[n].status));
        if (!activeNames.length) {
          section.hidden = true;
          return;
        }
        section.hidden = false;
        $("incidentCount").textContent = `${activeNames.length} active`;
        for (const name of activeNames) {
          const svc = services[name];
          const latestCheck = checks.find((c) => c.service === name);
          const lastTransition = transitions.find((t) => t.service === name);
          const sinceMs = lastTransition ? Date.now() - new Date(lastTransition.timestamp).getTime() : NaN;
          const row = el("div", "incident-row");
          const main = el("div", "incident-main");
          const title = el("div", "incident-title");
          title.appendChild(el("span", `badge ${svc.status}`, svc.status));
          title.appendChild(el("span", "", name));
          if (!Number.isNaN(sinceMs)) {
            title.appendChild(
              el("span", "section-meta", `for ${formatDuration(sinceMs)} (since ${formatTime(lastTransition.timestamp)})`)
            );
          }
          const detailText = latestCheck ? latestCheck.detail : (lastTransition ? lastTransition.detail : "");
          const thresholdInfo = svc.max_latency_ms ? ` · target <= ${svc.max_latency_ms} ms` : "";
          main.append(
            title,
            el("div", "incident-detail", `${detailText}${thresholdInfo} · consecutive failures: ${svc.consecutive_failures ?? 0}`)
          );

          const actions = el("div", "incident-actions");
          const cmd = debugCommand(svc);
          if (cmd) {
            actions.appendChild(el("code", "cmd-pill", cmd));
            const copyBtn = el("button", "btn btn-sm", "Copy probe cmd");
            copyBtn.type = "button";
            copyBtn.addEventListener("click", () => copyWithFeedback(copyBtn, cmd));
            actions.appendChild(copyBtn);
          }
          row.append(main, actions);
          list.appendChild(row);
        }
      }

      function setDrilldown(name) {
        selectedService = selectedService === name ? null : name;
        const chip = $("drilldownChip");
        if (selectedService) {
          $("drilldownLabel").textContent = `filter: ${selectedService}`;
          chip.classList.add("show");
          $("serviceFilter").value = selectedService;
        } else {
          chip.classList.remove("show");
          $("serviceFilter").value = "all";
        }
        renderTransitions();
        renderChecks();
      }

      function renderServices(services, checks) {
        const list = $("serviceList");
        list.textContent = "";
        const names = Object.keys(services).sort();
        $("serviceMeta").textContent =
          `${names.length} service${names.length === 1 ? "" : "s"} · ${checks.length} recent probes · click row to filter`;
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
          const sorted = [...samples].sort((a, b) => a - b);
          const p95 = percentile(sorted, 95);
          const okCount = svcChecks.filter((r) => r.status === "healthy" || r.status === "degraded").length;
          const uptimePct = svcChecks.length ? ((okCount / svcChecks.length) * 100).toFixed(1) : "—";

          const row = el("div", `service-row${selectedService === name ? " selected" : ""}`);
          row.addEventListener("click", () => {
            setDrilldown(name);
            renderServices(services, checks);
          });

          const info = el("div");
          info.style.minWidth = "0";
          const hdr = el("div", "svc-header");
          hdr.appendChild(el("span", "svc-name", name));
          if (state.type) hdr.appendChild(el("span", "type-tag", state.type));
          info.appendChild(hdr);
          if (state.target) info.appendChild(el("div", "svc-target", state.target));
          info.appendChild(el("div", "svc-detail", latest ? latest.detail : "Waiting for first probe…"));

          const uptimeCol = el("div", "uptime-col");
          const bars = el("div", "uptime-bars");
          bars.title = "Last 20 probes (oldest to newest)";
          const pad = Math.max(0, 20 - recent20.length);
          for (let i = 0; i < pad; i++) bars.appendChild(el("span", "bar"));
          for (const c of recent20) {
            const bar = el("span", `bar ${c.status || "unknown"}`);
            bar.title = `${formatTime(c.timestamp)} · ${c.status} · ${formatLatency(c.latency_ms)}`;
            bars.appendChild(bar);
          }
          uptimeCol.appendChild(bars);

          if (state.max_latency_ms && latest && typeof latest.latency_ms === "number") {
            const pct = Math.min(100, Math.round((latest.latency_ms / state.max_latency_ms) * 100));
            const wrap = el("div", "budget-wrap");
            const track = el("div", "budget-track");
            const fillClass = pct >= 100 ? "over" : pct >= 75 ? "warn" : "";
            const fill = el("div", `budget-fill ${fillClass}`);
            fill.style.width = `${pct}%`;
            track.appendChild(fill);
            wrap.append(track, el("span", "", `${pct}% of ${state.max_latency_ms}ms`));
            uptimeCol.appendChild(wrap);
          }

          const metrics = el("div", "svc-metrics");
          const addMetric = (label, val) => {
            const cell = el("div");
            cell.appendChild(el("span", "m-label", label));
            cell.appendChild(el("strong", "", val));
            metrics.appendChild(cell);
          };
          addMetric("Uptime", uptimePct === "—" ? "—" : `${uptimePct}%`);
          addMetric("Latest", latest ? formatLatency(latest.latency_ms) : "—");
          addMetric("p95", p95 !== null ? formatLatency(p95) : "—");
          addMetric("Fails", String(state.consecutive_failures ?? 0));

          const end = el("div", "svc-end");
          const inspectBtn = el("button", "btn btn-sm", "Inspect");
          inspectBtn.type = "button";
          inspectBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            openInspector(name);
          });
          end.append(
            el("span", `badge ${state.status || "unknown"}`, state.status || "unknown"),
            inspectBtn
          );

          row.append(info, uptimeCol, metrics, end);
          list.appendChild(row);
        }
      }

      function renderTransitions() {
        const list = $("transitionList");
        list.textContent = "";
        const rows = selectedService
          ? latestTransitions.filter((t) => t.service === selectedService)
          : latestTransitions;
        $("transitionCount").textContent = `${rows.length} event${rows.length === 1 ? "" : "s"}`;
        if (!rows.length) {
          list.appendChild(el("div", "empty", "No matching state transitions recorded yet."));
          return;
        }
        for (const row of rows.slice(0, 40)) {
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
        const query = $("searchInput").value.trim().toLowerCase();
        const filtered = latestChecks.filter((row) => {
          if (svcFilter !== "all" && row.service !== svcFilter) return false;
          if (statusFilter !== "all" && row.status !== statusFilter) return false;
          if (query) {
            const hay = `${row.service} ${row.status} ${row.detail}`.toLowerCase();
            if (!hay.includes(query)) return false;
          }
          return true;
        });
        lastFilteredChecks = filtered;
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

      function exportCsv() {
        const header = ["timestamp", "service", "status", "latency_ms", "consecutive_failures", "detail"];
        const lines = [header.join(",")];
        for (const r of lastFilteredChecks) {
          const vals = header.map((k) => `"${String(r[k] ?? "").replace(/"/g, '""')}"`);
          lines.push(vals.join(","));
        }
        const blob = new Blob([lines.join("\\n")], { type: "text/csv;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "server-health-probes.csv";
        a.click();
        URL.revokeObjectURL(url);
      }

      async function fetchStatus() {
        const dot = $("liveDot");
        const banner = $("errorBanner");
        countdown = POLL_SEC;
        try {
          const response = await fetch("/api/status", { cache: "no-store" });
          if (!response.ok) throw new Error(`HTTP ${response.status} from /api/status`);
          const data = await response.json();
          const services = data.services || {};
          const thresholds = data.thresholds || null;
          const history = data.history || {};
          const checks = Array.isArray(history.checks) ? history.checks : [];
          const transitions = Array.isArray(history.transitions) ? history.transitions : [];
          latestServices = services;
          latestChecks = checks;
          latestTransitions = transitions;
          maybeNotifyOutages(services);
          syncServiceFilter(services);
          checkStaleness(checks, thresholds);
          renderBanner(services, thresholds);
          renderIncidents(services, checks, transitions);
          renderServices(services, checks);
          renderTransitions();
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

      setInterval(() => {
        if (!autoRefresh) return;
        countdown -= 1;
        if (countdown <= 0) {
          fetchStatus();
        } else {
          $("toggleAuto").textContent = `Auto: ON (${countdown}s)`;
        }
      }, 1000);

      $("refreshBtn").addEventListener("click", fetchStatus);
      $("toggleAuto").addEventListener("click", () => {
        autoRefresh = !autoRefresh;
        const btn = $("toggleAuto");
        btn.classList.toggle("active", autoRefresh);
        if (autoRefresh) {
          countdown = POLL_SEC;
          btn.textContent = `Auto: ON (${countdown}s)`;
        } else {
          btn.textContent = "Auto: OFF";
        }
      });

      $("notifyBtn").addEventListener("click", () => {
        if (!("Notification" in window)) return;
        if (notifyEnabled) {
          notifyEnabled = false;
          $("notifyBtn").classList.remove("active");
          $("notifyBtn").textContent = "Alerts: OFF";
          return;
        }
        Notification.requestPermission().then((perm) => {
          notifyEnabled = perm === "granted";
          $("notifyBtn").classList.toggle("active", notifyEnabled);
          $("notifyBtn").textContent = notifyEnabled ? "Alerts: ON" : "Alerts: Blocked";
        }).catch(() => {});
      });

      $("themeBtn").addEventListener("click", toggleTheme);
      window.addEventListener("storage", (e) => {
        if (e.key === "color-scheme") {
          const meta = document.querySelector('meta[name="color-scheme"]');
          meta.content = e.newValue === "light" || e.newValue === "dark" ? e.newValue : "light dark";
          updateThemeButton();
        }
      });

      const dlg = $("inspectorDialog");
      if (!("closedBy" in HTMLDialogElement.prototype)) {
        dlg.addEventListener("click", (event) => {
          if (event.target !== dlg) return;
          const rect = dlg.getBoundingClientRect();
          const inside = (
            rect.top <= event.clientY &&
            event.clientY <= rect.top + rect.height &&
            rect.left <= event.clientX &&
            event.clientX <= rect.left + rect.width
          );
          if (!inside) dlg.close();
        });
      }

      document.addEventListener("keydown", (e) => {
        if (dlg.open) return;
        const tag = document.activeElement ? document.activeElement.tagName : "";
        if (e.key === "/" && tag !== "INPUT" && tag !== "SELECT") {
          e.preventDefault();
          $("searchInput").focus();
        } else if (e.key === "r" && tag !== "INPUT" && tag !== "SELECT" && !e.metaKey && !e.ctrlKey) {
          fetchStatus();
        } else if (e.key === "Escape" && selectedService) {
          setDrilldown(selectedService);
          renderServices(latestServices, latestChecks);
        }
      });

      $("clearDrilldown").addEventListener("click", () => {
        setDrilldown(selectedService);
        renderServices(latestServices, latestChecks);
      });
      $("serviceFilter").addEventListener("change", () => {
        const val = $("serviceFilter").value;
        selectedService = val === "all" ? null : val;
        $("drilldownChip").classList.toggle("show", Boolean(selectedService));
        if (selectedService) $("drilldownLabel").textContent = `filter: ${selectedService}`;
        renderServices(latestServices, latestChecks);
        renderTransitions();
        renderChecks();
      });
      $("statusFilter").addEventListener("change", renderChecks);
      $("searchInput").addEventListener("input", renderChecks);
      $("exportCsvBtn").addEventListener("click", exportCsv);

      updateThemeButton();
      fetchStatus();
    })();
  </script>
</body>
</html>
"""


def render_status_dashboard_html() -> bytes:
    """Return the encoded single-page HTML dashboard."""
    return DASHBOARD_HTML.encode("utf-8")
