/**
 * PrithviNet — Frontend API Connector
 * Include in every HTML page: <script src="api.js"></script>
 * All functions return Promises.
 */

const API = "http://localhost:5000/api";

// ── Generic fetch helper ─────────────────────────────────────────────────────
async function apiFetch(path, options = {}) {
  try {
    const res = await fetch(API + path, {
      headers: { "Content-Type": "application/json" },
      ...options
    });
    if (!res.ok) throw new Error(`API ${path} → ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn("API error:", err.message);
    return null;
  }
}

// ── HOME PAGE ────────────────────────────────────────────────────────────────

/** Load metric cards (AQI, water, noise) for a region */
async function loadHomeMetrics(region) {
  const data = await apiFetch(`/home/metrics/${region}`);
  if (!data) return;

  // AQI card
  document.querySelector(".metric-value[data-field='aqi']")
    && (document.querySelector(".metric-value[data-field='aqi']").textContent = `AQI ${Math.round(data.air.aqi)}`);
  document.querySelector(".metric-status[data-field='aqi']")
    && (document.querySelector(".metric-status[data-field='aqi']").textContent = data.air.status);

  // Water
  document.querySelector(".metric-value[data-field='water']")
    && (document.querySelector(".metric-value[data-field='water']").textContent = `pH ${data.water.ph}`);

  // Noise
  document.querySelector(".metric-value[data-field='noise']")
    && (document.querySelector(".metric-value[data-field='noise']").textContent = `${data.noise.day} dB`);
}

/** Load AQI 24h forecast and update Chart.js chart */
async function loadAqiForecast(region, chartInstance) {
  const data = await apiFetch(`/home/predict/aqi/${region}`);
  if (!data || !chartInstance) return;

  chartInstance.data.labels = data.labels;
  chartInstance.data.datasets[0].data = data.predicted;
  if (chartInstance.data.datasets[1])
    chartInstance.data.datasets[1].data = data.upper;
  if (chartInstance.data.datasets[2])
    chartInstance.data.datasets[2].data = data.lower;
  chartInstance.update();
}

/** Load noise forecast and update Chart.js chart */
async function loadNoiseForecast(region, chartInstance) {
  const data = await apiFetch(`/home/predict/noise/${region}`);
  if (!data || !chartInstance) return;

  chartInstance.data.labels = data.labels;
  chartInstance.data.datasets[0].data = data.day;
  chartInstance.data.datasets[1].data = data.night;
  chartInstance.update();
}

/** Load map markers for a region */
async function loadMapData(region) {
  return await apiFetch(`/home/map/${region}`);
}

// ── MONITORING TEAM ───────────────────────────────────────────────────────────

/** Submit a monitoring data form */
async function submitMonitoringData(formData) {
  return await apiFetch("/monitoring/submit", {
    method: "POST",
    body: JSON.stringify(formData)
  });
}

/** Load recent submission log for a region */
async function loadMonitoringLog(region) {
  return await apiFetch(`/monitoring/log/${region}`);
}

/** Populate the log table in monitoring.html */
async function populateMonitoringLog(region) {
  const rows = await loadMonitoringLog(region);
  if (!rows) return;

  const tbody = document.getElementById("logTableBody");
  if (!tbody) return;

  tbody.innerHTML = "";
  rows.forEach(row => {
    const tr = document.createElement("tr");
    const statusClass = row.status === "verified" ? "status-verified" : "status-pending";
    tr.innerHTML = `
      <td>${row.date}</td>
      <td>${row.station_name}</td>
      <td><span class="status-badge ${statusClass}">${row.status}</span></td>
    `;
    tbody.appendChild(tr);
  });
}

/** Load monitoring stations for dropdown */
async function loadStations(region) {
  return await apiFetch(`/monitoring/stations/${region}`);
}

// ── INDUSTRY USER ─────────────────────────────────────────────────────────────

/** Submit an industry emission report */
async function submitIndustryData(formData) {
  return await apiFetch("/industry/submit", {
    method: "POST",
    body: JSON.stringify(formData)
  });
}

/** Load industry submission log */
async function loadIndustryLog(industryId) {
  return await apiFetch(`/industry/log/${industryId}`);
}

/** Populate log table in industry.html */
async function populateIndustryLog(industryId) {
  const rows = await loadIndustryLog(industryId);
  if (!rows) return;

  const tbody = document.getElementById("logTableBody");
  if (!tbody) return;

  tbody.innerHTML = "";
  rows.forEach(row => {
    const tr = document.createElement("tr");
    const statusClass = row.compliance_status === "approved"
      ? "status-verified" : "status-pending";
    tr.innerHTML = `
      <td>${row.date}</td>
      <td>${row.reporting_period}</td>
      <td><span class="status-badge ${statusClass}">${row.compliance_status}</span></td>
    `;
    tbody.appendChild(tr);
  });
}

// ── REGIONAL OFFICE ───────────────────────────────────────────────────────────

/** Load industry compliance list for regional page */
async function loadRegionalIndustries(region) {
  return await apiFetch(`/regional/industry-list/${region}`);
}

/** Load complaints for regional officer */
async function loadComplaints(region) {
  return await apiFetch(`/regional/complaints/${region}`);
}

/** Populate complaints card in regional.html */
async function populateComplaints(region) {
  const data = await loadComplaints(region);
  if (!data) return;

  const container = document.getElementById("complaintsContainer");
  if (!container) return;

  container.innerHTML = "";
  if (data.length === 0) {
    container.innerHTML = '<p style="color:var(--text-dim);font-size:0.88rem">No complaints yet.</p>';
    return;
  }

  data.forEach(c => {
    const div = document.createElement("div");
    div.style.cssText = `
      background: var(--teal-light); border: 1px solid var(--border);
      border-radius: 10px; padding: 12px; margin-bottom: 8px;
    `;
    const statusColor = c.status === "open" ? "#dc2626"
      : c.status === "in_review" ? "#ca8a04" : "#0d6e4a";
    div.innerHTML = `
      <div style="display:flex;justify-content:space-between;margin-bottom:6px">
        <span style="font-size:0.78rem;color:var(--text-dim)">${c.submitted_at.split(" ")[0]}</span>
        <span style="font-size:0.72rem;font-weight:700;color:${statusColor};
          background:${statusColor}18;padding:2px 10px;border-radius:12px;
          border:1px solid ${statusColor}44">${c.status.toUpperCase()}</span>
      </div>
      <p style="font-size:0.88rem;color:var(--text-body);line-height:1.5">${c.message}</p>
      <div style="margin-top:8px;display:flex;gap:6px">
        <button onclick="updateComplaintStatus(${c.id},'in_review')"
          style="background:#fef9c3;border:1px solid #fde047;color:#92400e;padding:3px 10px;border-radius:6px;font-size:0.72rem;font-weight:700;cursor:pointer">
          In Review
        </button>
        <button onclick="updateComplaintStatus(${c.id},'closed')"
          style="background:#d1fae5;border:1px solid #6ee7b7;color:#065f46;padding:3px 10px;border-radius:6px;font-size:0.72rem;font-weight:700;cursor:pointer">
          Close
        </button>
      </div>
    `;
    container.appendChild(div);
  });
}

async function updateComplaintStatus(id, status) {
  const res = await apiFetch("/regional/complaint/update", {
    method: "POST",
    body: JSON.stringify({ id, status })
  });
  if (res?.success) {
    // Refresh
    const region = document.getElementById("locationSelect")?.value || "Raipur";
    populateComplaints(region);
  }
}

/** Raise a campaign */
async function raiseCampaign(createdBy, region, title, description) {
  return await apiFetch("/regional/campaign", {
    method: "POST",
    body: JSON.stringify({ created_by: createdBy, region, title, description })
  });
}

/** Load weekly chart data for regional office */
async function loadRegionalWeeklyChart(region) {
  return await apiFetch(`/regional/weekly-chart/${region}`);
}

// ── SUPER ADMIN ───────────────────────────────────────────────────────────────

/** Get all-region summary stats */
async function loadAdminStats() {
  return await apiFetch("/admin/region-stats");
}

/** Compare two regions' weekly AQI */
async function loadRegionComparison(regionA, regionB) {
  return await apiFetch(`/admin/compare/${regionA}/${regionB}`);
}

/** Load violation log for super admin */
async function loadViolations() {
  return await apiFetch("/admin/violations");
}

/** Load industries for a region (super admin) */
async function loadAdminIndustries(region) {
  return await apiFetch(`/admin/industries/${region}`);
}

// ── ALERTS ────────────────────────────────────────────────────────────────────

/** Get unread alerts for a user */
async function loadAlerts(role, userId) {
  return await apiFetch(`/alerts/${role}/${userId}`);
}

/** Show alert badge count in navbar */
async function loadAlertBadge(role, userId) {
  const alerts = await loadAlerts(role, userId);
  if (!alerts) return;

  const badge = document.getElementById("alertBadge");
  if (badge) {
    badge.textContent = alerts.length;
    badge.style.display = alerts.length > 0 ? "inline-block" : "none";
  }
}

/** Render alerts panel */
async function renderAlertsPanel(role, userId, containerId) {
  const alerts = await loadAlerts(role, userId);
  const container = document.getElementById(containerId);
  if (!alerts || !container) return;

  container.innerHTML = "";
  if (alerts.length === 0) {
    container.innerHTML = '<p style="color:var(--text-dim);font-size:0.88rem;padding:1rem">No active alerts.</p>';
    return;
  }

  alerts.forEach(a => {
    const colors = {
      critical: { bg: "#fee2e2", border: "#fca5a5", text: "#991b1b" },
      warning:  { bg: "#fef9c3", border: "#fde047", text: "#92400e" },
      info:     { bg: "#d1fae5", border: "#6ee7b7", text: "#065f46" },
    };
    const c = colors[a.severity] || colors.info;
    const div = document.createElement("div");
    div.style.cssText = `
      background:${c.bg};border:1px solid ${c.border};border-left:3px solid ${c.text};
      border-radius:10px;padding:10px 14px;margin-bottom:8px;
    `;
    div.innerHTML = `
      <div style="display:flex;justify-content:space-between;margin-bottom:4px">
        <span style="font-size:0.72rem;font-weight:700;color:${c.text};letter-spacing:1px;text-transform:uppercase">
          ${a.alert_type.replace("_"," ")} — ${a.severity}
        </span>
        <span style="font-size:0.7rem;color:#6b7280">${a.created_at?.split(" ")[0]}</span>
      </div>
      <p style="font-size:0.85rem;color:#1e4535;line-height:1.5">${a.message}</p>
      <button onclick="resolveAlert(${a.id}, this)"
        style="margin-top:6px;background:#fff;border:1px solid #ccc;padding:2px 10px;
               border-radius:6px;font-size:0.72rem;font-weight:600;cursor:pointer;color:#374151">
        ✓ Resolve
      </button>
    `;
    container.appendChild(div);
  });
}

async function resolveAlert(id, btn) {
  const res = await apiFetch("/alerts/resolve", {
    method: "POST",
    body: JSON.stringify({ id })
  });
  if (res?.success) btn.closest("div[style]").remove();
}

// ── COMPLAINT (home page) ─────────────────────────────────────────────────────

async function submitComplaint(region, message) {
  return await apiFetch("/complaint", {
    method: "POST",
    body: JSON.stringify({ region, message })
  });
}