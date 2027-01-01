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
  <title>Server Health Check — Live Status Console</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #0b0f17;
      --bg-elev: #111827;
      --bg-card: #131b2b;
      --bg-hover: #1a2438;
      --border: #1f2a3f;
      --border-strong: #2d3c57;
      --text: #e6edf7;
      --muted: #8b9ab5;
      --dim: #62708a;
      --accent: #38bdf8;
      --healthy: #22c55e;
      --healthy-bg: rgba(34, 197, 94, 0.12);
      --degraded: #f59e0b;
      --degraded-bg: rgba(245, 158, 11, 0.13);
      --suspect: #fb923c;
      --suspect-bg: rgba(251, 146, 60, 0.13);
      --unhealthy: #ef4444;
      --unhealthy-bg: rgba(239, 68, 68, 0.14);
      --starting: #38bdf8;
      --starting-bg: rgba(56, 189, 248, 0.13);
      --unknown: #94a3b8;
      --unknown-bg: rgba(148, 163, 184, 0.12);
      --radius: 14px;
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, Helvetica, Arial, sans-serif;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      font-family: var(--sans);
      background:
        radial-gradient(900px 420px at 15% -10%, rgba(56, 189, 248, 0.11), transparent 60%),
        radial-gradient(800px 400px at 90% -15%, rgba(34, 197, 94, 0.08), transparent 60%),
        var(--bg);
      color: var(--text);
      min-height: 100vh;
      line-height: 1.45;
    }

    .wrap {
      max-width: 1320px;
      margin: 0 auto;
      padding: 20px 24px 48px;
    }

    header {
      position: sticky;
      top: 0;
      z-index: 20;
      backdrop-filter: blur(12px);
      background: rgba(11, 15, 23, 0.84);
      border-bottom: 1px solid var(--border);
    }

    .header-inner {
      max-width: 1320px;
      margin: 0 auto;
      padding: 14px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
    }

    .brand-mark {
      width: 34px;
      height: 34px;
      border-radius: 10px;
      background: linear-gradient(135deg, rgba(56, 189, 248, 0.25), rgba(34, 197, 94, 0.2));
      border: 1px solid rgba(56, 189, 248, 0.35);
      display: grid;
      place-items: center;
    }

    .brand h1 {
      margin: 0;
      font-size: 16px;
      font-weight: 650;
      letter-spacing: -0.01em;
    }

    .brand-sub {
      font-size: 12px;
      color: var(--muted);
      display: flex;
      align-items: center;
      gap: 8px;
      margin-top: 1px;
    }

    .live-dot {
      width: 8px;
      height: 8px;
      border-radius: 999px;
      background: var(--healthy);
      box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.7);
      animation: pulse 2s infinite;
    }

    .live-dot.error {
      background: var(--unhealthy);
      animation: none;
    }

    @keyframes pulse {
      0% { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.65); }
      70% { box-shadow: 0 0 0 7px rgba(34, 197, 94, 0); }
      100% { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0); }
    }

    .controls {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .chip-link, button, select {
      font-family: inherit;
      font-size: 12.5px;
      font-weight: 500;
      color: var(--text);
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 7px 11px;
      text-decoration: none;
      cursor: pointer;
      transition: background 140ms ease, border-color 140ms ease;
    }

    .chip-link:hover, button:hover, select:hover {
      background: var(--bg-hover);
      border-color: var(--border-strong);
    }

    button.active {
      border-color: rgba(56, 189, 248, 0.55);
      background: rgba(56, 189, 248, 0.12);
      color: var(--accent);
    }

    .error-banner {
      display: none;
      margin-bottom: 16px;
      padding: 12px 14px;
      border-radius: 10px;
      border: 1px solid rgba(239, 68, 68, 0.4);
      background: var(--unhealthy-bg);
      color: #fecaca;
      font-size: 13px;
    }

    .error-banner.show { display: block; }

    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 22px;
    }

    .kpi {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 18px;
      transition: border-color 140ms ease;
    }

    .kpi:hover { border-color: var(--border-strong); }

    .kpi-label {
      font-size: 11.5px;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--muted);
      margin-bottom: 8px;
    }

    .kpi-value {
      font-size: 28px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      letter-spacing: -0.02em;
      line-height: 1;
    }

    .kpi-value.healthy { color: var(--healthy); }
    .kpi-value.degraded { color: var(--degraded); }
    .kpi-value.unhealthy { color: var(--unhealthy); }
    .kpi-value.starting { color: var(--starting); }

    .section-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin: 22px 0 12px;
      flex-wrap: wrap;
    }

    .section-head h2 {
      margin: 0;
      font-size: 14px;
      font-weight: 600;
      letter-spacing: -0.01em;
      color: var(--text);
    }

    .section-meta {
      font-size: 12px;
      color: var(--muted);
    }

    .service-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
      gap: 14px;
    }

    .card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      transition: transform 140ms ease, border-color 140ms ease;
    }

    .card:hover {
      transform: translateY(-1px);
      border-color: var(--border-strong);
    }

    .card-top {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 10px;
    }

    .svc-name {
      font-size: 15px;
      font-weight: 650;
      letter-spacing: -0.01em;
      word-break: break-word;
    }

    .svc-detail {
      font-size: 12px;
      color: var(--muted);
      font-family: var(--mono);
      margin-top: 2px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 100%;
    }

    .pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 3px 9px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      white-space: nowrap;
    }

    .pill::before {
      content: "";
      width: 6px;
      height: 6px;
      border-radius: 999px;
      background: currentColor;
    }

    .pill.healthy, .pill.ready, .pill.recovered { color: var(--healthy); background: var(--healthy-bg); }
    .pill.degraded { color: var(--degraded); background: var(--degraded-bg); }
    .pill.suspect { color: var(--suspect); background: var(--suspect-bg); }
    .pill.unhealthy { color: var(--unhealthy); background: var(--unhealthy-bg); }
    .pill.starting { color: var(--starting); background: var(--starting-bg); }
    .pill.unknown { color: var(--unknown); background: var(--unknown-bg); }

    .card-metrics {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
      padding: 10px 12px;
      background: rgba(11, 15, 23, 0.55);
      border: 1px solid rgba(31, 42, 63, 0.8);
      border-radius: 10px;
    }

    .metric-label {
      font-size: 10.5px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--dim);
    }

    .metric-val {
      font-family: var(--mono);
      font-size: 13.5px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
      margin-top: 2px;
    }

    .spark-wrap {
      height: 36px;
      width: 100%;
    }

    .spark-wrap svg {
      width: 100%;
      height: 100%;
      display: block;
    }

    .card-foot {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 11.5px;
      color: var(--dim);
      font-family: var(--mono);
    }

    .lower-grid {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1.55fr);
      gap: 14px;
      margin-top: 22px;
    }

    .panel {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }

    .panel-head {
      padding: 14px 18px;
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
    }

    .panel-head h2 {
      margin: 0;
      font-size: 14px;
      font-weight: 600;
    }

    .timeline {
      padding: 10px 18px;
      max-height: 410px;
      overflow-y: auto;
    }

    .event-row {
      display: grid;
      grid-template-columns: auto 1fr auto;
      gap: 10px;
      align-items: center;
      padding: 10px 0;
      border-bottom: 1px solid rgba(31, 42, 63, 0.7);
    }

    .event-row:last-child { border-bottom: none; }

    .event-body { min-width: 0; }

    .event-title {
      font-size: 13px;
      font-weight: 600;
    }

    .event-detail {
      font-size: 11.5px;
      color: var(--muted);
      font-family: var(--mono);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .event-time {
      font-size: 11px;
      color: var(--dim);
      font-family: var(--mono);
      white-space: nowrap;
    }

    .table-wrap {
      overflow-x: auto;
      max-height: 410px;
      overflow-y: auto;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12.5px;
    }

    thead th {
      position: sticky;
      top: 0;
      background: var(--bg-elev);
      color: var(--muted);
      text-align: left;
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      padding: 10px 14px;
      border-bottom: 1px solid var(--border);
      white-space: nowrap;
    }

    tbody td {
      padding: 9px 14px;
      border-bottom: 1px solid rgba(31, 42, 63, 0.6);
      font-variant-numeric: tabular-nums;
      vertical-align: middle;
    }

    tbody tr:hover { background: rgba(26, 36, 56, 0.5); }

    .mono { font-family: var(--mono); }

    .detail-cell {
      max-width: 260px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      color: var(--muted);
      font-size: 11.5px;
    }

    .empty {
      padding: 28px 18px;
      text-align: center;
      color: var(--muted);
      font-size: 13px;
    }

    .filters {
      display: flex;
      gap: 6px;
      align-items: center;
      flex-wrap: wrap;
    }

    footer {
      margin-top: 26px;
      text-align: center;
      font-size: 11.5px;
      color: var(--dim);
    }

    @media (max-width: 1020px) {
      .kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .lower-grid { grid-template-columns: 1fr; }
    }

    @media (max-width: 640px) {
      .wrap { padding: 14px 14px 36px; }
      .header-inner { padding: 12px 14px; }
      .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }

    /* UI refinement layer — presentation only */
    :root {
      --bg: #080d18;
      --bg-elev: #101827;
      --bg-card: #111c2d;
      --bg-hover: #18263b;
      --border: #24334b;
      --border-strong: #3a506f;
      --text: #edf4ff;
      --muted: #9aabc4;
      --dim: #71829e;
      --accent: #67c8ff;
      --radius: 16px;
    }

    body {
      background:
        radial-gradient(ellipse 70% 42% at 50% -18%, rgba(48, 111, 190, .22), transparent 72%),
        linear-gradient(180deg, #0b1220 0%, var(--bg) 48%);
      letter-spacing: .005em;
    }

    header {
      background: rgba(8, 13, 24, .82);
      border-bottom-color: rgba(111, 145, 190, .18);
      box-shadow: 0 10px 35px rgba(0, 0, 0, .16);
    }

    .header-inner { min-height: 76px; }
    .brand { gap: 14px; }

    .brand-mark {
      width: 42px;
      height: 42px;
      border-radius: 13px;
      background: linear-gradient(145deg, rgba(56, 189, 248, .2), rgba(59, 130, 246, .08));
      border-color: rgba(103, 200, 255, .38);
      box-shadow: inset 0 1px rgba(255,255,255,.08), 0 5px 18px rgba(18, 105, 180, .12);
    }

    .brand h1 { font-size: 17px; letter-spacing: -.025em; }
    .brand-sub { margin-top: 4px; }
    .controls { gap: 9px; }

    .chip-link, button, select {
      min-height: 36px;
      padding: 8px 12px;
      background: rgba(19, 31, 49, .88);
      border-color: rgba(104, 132, 171, .24);
      border-radius: 10px;
    }

    button:focus-visible, select:focus-visible, a:focus-visible {
      outline: 2px solid var(--accent);
      outline-offset: 3px;
    }

    #refreshBtn {
      background: #173b5b;
      border-color: #285b83;
      color: #dff4ff;
    }

    #refreshBtn:hover { background: #1d4a70; }

    .wrap {
      max-width: 1440px;
      padding-top: 28px;
    }

    .kpi-grid {
      gap: 14px;
      margin-bottom: 28px;
    }

    .kpi {
      position: relative;
      overflow: hidden;
      min-height: 112px;
      padding: 19px 20px;
      background: linear-gradient(145deg, rgba(20, 33, 53, .98), rgba(14, 24, 40, .98));
      border-color: rgba(104, 132, 171, .2);
      box-shadow: 0 8px 24px rgba(0,0,0,.12);
    }

    .kpi::after {
      content: "";
      position: absolute;
      inset: 0 0 auto;
      height: 2px;
      background: linear-gradient(90deg, rgba(103,200,255,.55), transparent 78%);
      opacity: .65;
    }

    .kpi-label {
      font-size: 10.5px;
      letter-spacing: .095em;
    }

    .kpi-value {
      font-size: 32px;
      letter-spacing: -.04em;
    }

    .section-head { margin: 30px 0 15px; }

    .section-head h2, .panel-head h2 {
      font-size: 15px;
      letter-spacing: -.015em;
    }

    .section-meta { font-size: 12px; }

    .service-grid {
      grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
      gap: 15px;
    }

    .card {
      position: relative;
      gap: 14px;
      padding: 18px;
      background: linear-gradient(155deg, rgba(19, 31, 50, .98), rgba(14, 23, 38, .98));
      border-color: rgba(104, 132, 171, .2);
      box-shadow: 0 8px 24px rgba(0,0,0,.13);
    }

    .card:hover {
      transform: translateY(-2px);
      border-color: rgba(103, 200, 255, .42);
      box-shadow: 0 14px 30px rgba(0,0,0,.2);
    }

    .svc-name { font-size: 15.5px; }
    .svc-detail { margin-top: 5px; color: #8295b1; }
    .pill { padding: 5px 10px; font-size: 10px; letter-spacing: .065em; }

    .card-metrics {
      padding: 12px 13px;
      background: rgba(5, 11, 21, .42);
      border-color: rgba(104, 132, 171, .16);
      border-radius: 12px;
    }

    .metric-label { font-size: 9.5px; letter-spacing: .085em; }
    .metric-val { font-size: 14px; margin-top: 5px; }
    .spark-wrap { height: 42px; }
    .card-foot { padding-top: 2px; font-size: 10.5px; }

    .lower-grid {
      gap: 16px;
      margin-top: 28px;
    }

    .panel {
      background: rgba(16, 26, 43, .94);
      border-color: rgba(104, 132, 171, .2);
      box-shadow: 0 10px 28px rgba(0,0,0,.14);
    }

    .panel-head {
      padding: 16px 19px;
      background: rgba(255,255,255,.012);
    }

    .timeline { padding: 10px 19px; }
    .event-row { padding: 12px 0; }
    .event-title { font-size: 13.5px; }
    .table-wrap { max-height: 440px; }
    table { font-size: 12.5px; }

    thead th {
      padding: 12px 15px;
      background: #121e30;
    }

    tbody td { padding: 11px 15px; }
    tbody tr { transition: background 120ms ease; }
    tbody tr:hover { background: rgba(73, 113, 166, .1); }
    .empty { padding: 34px 18px; color: #91a2bc; }

    footer {
      margin-top: 30px;
      padding-top: 17px;
      border-top: 1px solid rgba(104,132,171,.14);
    }

    @media (max-width: 1020px) {
      .header-inner { align-items: flex-start; }
      .controls { justify-content: flex-start; }
    }

    @media (max-width: 640px) {
      .wrap { padding: 18px 14px 32px; }
      .header-inner { gap: 13px; }
      .controls { width: 100%; }
      .controls > * {
        flex: 1 1 auto;
        text-align: center;
      }
      .kpi-grid { gap: 10px; }
      .kpi { min-height: 100px; padding: 15px; }
      .kpi-value { font-size: 27px; }
      .service-grid { grid-template-columns: 1fr; }
      .lower-grid { margin-top: 22px; }
      .panel-head { align-items: flex-start; }
      .filters { width: 100%; }
      .filters select { flex: 1 1 130px; min-width: 0; }
    }

    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after {
        scroll-behavior: auto !important;
        animation-duration: .01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: .01ms !important;
      }
    }
  </style>
</head>
<body>
  <header>
    <div class="header-inner">
      <div class="brand">
        <div class="brand-mark" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline>
          </svg>
        </div>
        <div>
          <h1>Server Health Check</h1>
          <div class="brand-sub">
            <span id="liveDot" class="live-dot"></span>
            <span id="lastUpdated">Connecting to /api/status...</span>
          </div>
        </div>
      </div>
      <div class="controls">
        <button id="toggleAuto" class="active" type="button">Auto-refresh: ON (5s)</button>
        <button id="refreshBtn" type="button">Refresh</button>
        <a class="chip-link" href="/api/status" target="_blank" rel="noopener">Raw JSON</a>
        <a class="chip-link" href="http://127.0.0.1:9091/alerts" target="_blank" rel="noopener">Prometheus Alerts</a>
        <a class="chip-link" href="http://127.0.0.1:3000" target="_blank" rel="noopener">Grafana</a>
      </div>
    </div>
  </header>
  <main class="wrap">
    <div id="errorBanner" class="error-banner" role="alert"></div>
    <section class="kpi-grid" aria-label="Summary metrics">
      <div class="kpi"><div class="kpi-label">Monitored Services</div><div id="kpiTotal" class="kpi-value">—</div></div>
      <div class="kpi"><div class="kpi-label">Healthy</div><div id="kpiHealthy" class="kpi-value healthy">—</div></div>
      <div class="kpi"><div class="kpi-label">Degraded (Slow)</div><div id="kpiDegraded" class="kpi-value degraded">—</div></div>
      <div class="kpi"><div class="kpi-label">Suspect / Unhealthy</div><div id="kpiFailing" class="kpi-value unhealthy">—</div></div>
      <div class="kpi"><div class="kpi-label">Starting / Unknown</div><div id="kpiStarting" class="kpi-value starting">—</div></div>
    </section>
    <div class="section-head">
      <h2>Live Service Status</h2>
      <div id="serviceMeta" class="section-meta">Waiting for live probe data from /api/status</div>
    </div>
    <section id="serviceGrid" class="service-grid">
      <div class="empty">Loading live service state...</div>
    </section>
    <section class="lower-grid">
      <div class="panel">
        <div class="panel-head">
          <h2>State Transitions</h2>
          <span id="transitionCount" class="section-meta">0 events</span>
        </div>
        <div id="transitionList" class="timeline">
          <div class="empty">No state transitions recorded yet.</div>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head">
          <h2>Recent Probe Log</h2>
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
        <div class="table-wrap">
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
      </div>
    </section>
    <footer>
      Data source: live <code>/api/status</code> response only — zero placeholder or mock records.
    </footer>
  </main>
  <script>
    (() => {
      const POLL_MS = 5000;
      const COLOR_BY_STATUS = {
        healthy: "#22c55e",
        degraded: "#f59e0b",
        suspect: "#fb923c",
        unhealthy: "#ef4444",
        starting: "#38bdf8",
        unknown: "#94a3b8",
      };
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
      function buildSparkline(values, color) {
        const ns = "http://www.w3.org/2000/svg";
        const svg = document.createElementNS(ns, "svg");
        svg.setAttribute("viewBox", "0 0 220 36");
        svg.setAttribute("preserveAspectRatio", "none");
        if (!values.length) {
          const line = document.createElementNS(ns, "line");
          line.setAttribute("x1", "0");
          line.setAttribute("y1", "18");
          line.setAttribute("x2", "220");
          line.setAttribute("y2", "18");
          line.setAttribute("stroke", "#243149");
          line.setAttribute("stroke-dasharray", "3 4");
          svg.appendChild(line);
          return svg;
        }
        const min = Math.min(...values);
        const max = Math.max(...values);
        const span = Math.max(max - min, 1);
        const step = values.length > 1 ? 220 / (values.length - 1) : 220;
        const pts = values.map((v, i) => {
          const x = values.length > 1 ? i * step : 110;
          const y = 32 - ((v - min) / span) * 26;
          return `${x.toFixed(1)},${y.toFixed(1)}`;
        });
        if (values.length > 1) {
          const area = document.createElementNS(ns, "polygon");
          area.setAttribute("points", `0,36 ${pts.join(" ")} 220,36`);
          area.setAttribute("fill", color);
          area.setAttribute("fill-opacity", "0.14");
          svg.appendChild(area);
          const poly = document.createElementNS(ns, "polyline");
          poly.setAttribute("points", pts.join(" "));
          poly.setAttribute("fill", "none");
          poly.setAttribute("stroke", color);
          poly.setAttribute("stroke-width", "2");
          poly.setAttribute("stroke-linejoin", "round");
          poly.setAttribute("stroke-linecap", "round");
          svg.appendChild(poly);
        } else {
          const dot = document.createElementNS(ns, "circle");
          dot.setAttribute("cx", "110");
          dot.setAttribute("cy", "18");
          dot.setAttribute("r", "3.5");
          dot.setAttribute("fill", color);
          svg.appendChild(dot);
        }
        return svg;
      }
      function renderKPIs(services) {
        const entries = Object.values(services);
        const counts = { healthy: 0, degraded: 0, failing: 0, starting: 0 };
        for (const s of entries) {
          if (s.status === "healthy") counts.healthy++;
          else if (s.status === "degraded") counts.degraded++;
          else if (s.status === "suspect" || s.status === "unhealthy") counts.failing++;
          else counts.starting++;
        }
        $("kpiTotal").textContent = String(entries.length);
        $("kpiHealthy").textContent = String(counts.healthy);
        $("kpiDegraded").textContent = String(counts.degraded);
        $("kpiFailing").textContent = String(counts.failing);
        $("kpiStarting").textContent = String(counts.starting);
      }
      function renderServices(services, checks) {
        const grid = $("serviceGrid");
        grid.textContent = "";
        const names = Object.keys(services).sort();
        $("serviceMeta").textContent = `${names.length} service${names.length === 1 ? "" : "s"} · ${checks.length} recent probe${checks.length === 1 ? "" : "s"}`;
        if (!names.length) {
          grid.appendChild(el("div", "empty", "No services reported yet by /api/status."));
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
          const samples = svcChecks
            .slice(0, 20)
            .reverse()
            .map((r) => r.latency_ms)
            .filter((v) => typeof v === "number" && Number.isFinite(v));
          const avg = samples.length
            ? samples.reduce((a, b) => a + b, 0) / samples.length
            : null;
          const card = el("article", "card");
          const top = el("div", "card-top");
          const titleWrap = el("div");
          titleWrap.style.minWidth = "0";
          titleWrap.appendChild(el("div", "svc-name", name));
          titleWrap.appendChild(
            el("div", "svc-detail", latest ? latest.detail : "Waiting for first probe...")
          );
          const pill = el("span", `pill ${state.status || "unknown"}`, state.status || "unknown");
          top.appendChild(titleWrap);
          top.appendChild(pill);
          card.appendChild(top);
          const metrics = el("div", "card-metrics");
          const m1 = el("div");
          m1.appendChild(el("div", "metric-label", "Latest"));
          m1.appendChild(el("div", "metric-val", latest ? formatLatency(latest.latency_ms) : "—"));
          const m2 = el("div");
          m2.appendChild(el("div", "metric-label", "Avg (20)"));
          m2.appendChild(el("div", "metric-val", avg !== null ? formatLatency(avg) : "—"));
          const m3 = el("div");
          m3.appendChild(el("div", "metric-label", "Fails"));
          m3.appendChild(el("div", "metric-val", String(state.consecutive_failures ?? 0)));
          metrics.append(m1, m2, m3);
          card.appendChild(metrics);
          const sparkWrap = el("div", "spark-wrap");
          const color = COLOR_BY_STATUS[state.status] || COLOR_BY_STATUS.unknown;
          sparkWrap.appendChild(buildSparkline(samples, color));
          card.appendChild(sparkWrap);
          const foot = el("div", "card-foot");
          foot.appendChild(el("span", "", `ever_healthy: ${state.ever_healthy ? "true" : "false"}`));
          foot.appendChild(el("span", "", latest ? formatTime(latest.timestamp) : "—"));
          card.appendChild(foot);
          grid.appendChild(card);
        }
      }
      function renderTransitions(transitions) {
        const list = $("transitionList");
        list.textContent = "";
        $("transitionCount").textContent = `${transitions.length} event${transitions.length === 1 ? "" : "s"}`;
        if (!transitions.length) {
          list.appendChild(el("div", "empty", "No state transitions recorded yet."));
          return;
        }
        for (const row of transitions.slice(0, 40)) {
          const item = el("div", "event-row");
          const pill = el("span", `pill ${row.event || row.status || "unknown"}`, row.event || "event");
          const body = el("div", "event-body");
          body.appendChild(el("div", "event-title", row.service));
          body.appendChild(el("div", "event-detail", row.detail || row.status || ""));
          const time = el("div", "event-time", formatTime(row.timestamp));
          item.append(pill, body, time);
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
          statusTd.appendChild(el("span", `pill ${row.status || "unknown"}`, row.status || "unknown"));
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
          if (!response.ok) {
            throw new Error(`HTTP ${response.status} from /api/status`);
          }
          const data = await response.json();
          const services = data.services || {};
          const history = data.history || {};
          const checks = Array.isArray(history.checks) ? history.checks : [];
          const transitions = Array.isArray(history.transitions) ? history.transitions : [];
          latestChecks = checks;
          renderKPIs(services);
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
