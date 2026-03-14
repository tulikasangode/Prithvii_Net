# PrithviNet — Backend Setup Guide

## Folder Structure

```
prithvinet/
├── index.html
├── monitoring.html
├── industry.html
├── regional.html
├── superadmin.html
├── style.css
├── script.js
├── portal.css
├── portal.js
├── api.js              ← copy here from backend folder
├── bgvid.mp4
└── backend/
    ├── app.py
    ├── predict.py
    ├── init_db.py
    ├── requirements.txt
    └── prithvinet.db   ← auto-created when you run init_db.py
```

---

## Step 1 — Install Python dependencies

```bash
cd backend
pip install -r requirements.txt
```

---

## Step 2 — Create & seed the database

```bash
python init_db.py
```

This creates `prithvinet.db` with:
- All tables (monitoring_data, industry_data, alerts, complaints, campaigns, etc.)
- 90 days of realistic historical monitoring data for all 6 Chhattisgarh regions
- 90 days of weekly industry emission reports
- Sample alerts and complaints

---

## Step 3 — Start the Flask server

```bash
python app.py
```

Server runs at **http://localhost:5000**

---

## Step 4 — Wire api.js into your HTML pages

Add this line **before your closing `</body>` tag** in every HTML page:

```html
<script src="api.js"></script>
```

---

## Step 5 — Update each page to call the API

### Home page (index.html / script.js)

In `script.js`, after creating your Chart.js charts, add:

```js
// After map init and chart creation:
const currentRegion = document.getElementById('locationSelect')?.value || 'Raipur';

// Load real metrics into cards
loadHomeMetrics(currentRegion);

// Load real forecast into charts (pass your chart instances)
loadAqiForecast(currentRegion, aqiChartInstance);
loadNoiseForecast(currentRegion, noiseChartInstance);

// Update when location changes
document.getElementById('locationSelect').addEventListener('change', (e) => {
  loadHomeMetrics(e.target.value);
  loadAqiForecast(e.target.value, aqiChartInstance);
  loadNoiseForecast(e.target.value, noiseChartInstance);
  changeLocation(e.target.value); // your existing map function
});
```

Add `data-field` attributes to your metric value elements:
```html
<div class="metric-value" data-field="aqi">AQI 142</div>
<div class="metric-status" data-field="aqi">Moderate</div>
<div class="metric-value" data-field="water">pH 7.1</div>
<div class="metric-value" data-field="noise">48 dB</div>
```

Wire the complaint box submit button:
```js
document.querySelector('.complaint-submit').addEventListener('click', async () => {
  const msg = document.querySelector('.complaint-textarea').value;
  const region = document.getElementById('locationSelect')?.value || 'Raipur';
  if (!msg.trim()) return;
  const res = await submitComplaint(region, msg);
  if (res?.success) alert('Complaint submitted!');
});
```

---

### Monitoring Team page (monitoring.html / portal.js)

In `portal.js`, update `populateLog()`:
```js
async function populateLog() {
  await populateMonitoringLog('Raipur'); // or get from logged-in user's region
}
```

Update `submitData()` to call real API:
```js
async function submitData() {
  const formData = {
    station_id: document.querySelector('.form-select').value,
    region: 'Raipur',
    user_id: 'MT-001',
    aqi: parseFloat(document.querySelector('input[placeholder="0"]').value),
    no2: /* your input */,
    so2: /* your input */,
    ph: /* your input */,
    noise_day: parseFloat(document.querySelector('input[placeholder="30"]').value),
    // ... all fields
  };
  const res = await submitMonitoringData(formData);
  if (res?.success) {
    // refresh log
    await populateMonitoringLog('Raipur');
  }
}
```

---

### Industry page (industry.html)

Same pattern — call `submitIndustryData(formData)` on submit,
and `populateIndustryLog('IND-001')` on load.

---

### Regional Office page (regional.html)

On page load:
```js
populateComplaints('Raipur');  // shows complaint card
```

Add a complaints card div in regional.html right panel:
```html
<div class="station-card reveal">
  <div class="station-title">📬 Citizen Complaints</div>
  <div id="complaintsContainer"></div>
</div>
```

For the "Raise Campaign" button:
```js
document.querySelector('.campaign-btn').onclick = async () => {
  const title = prompt('Campaign title:');
  if (!title) return;
  await raiseCampaign('RO-RYP', 'Raipur', title, 'Special campaign notice');
  alert('Campaign raised! Alert sent to monitoring teams.');
};
```

For compliance table — load from API:
```js
const industries = await loadRegionalIndustries('Raipur');
// Then populate your comp-table tbody with real data
```

---

### Super Admin page (superadmin.html)

On page load:
```js
const stats = await loadAdminStats();
// Update stat cards with stats['Raipur'].avg_aqi etc.

// For compare chart — your existing updateCompareChart() becomes:
async function updateCompareChart() {
  const keyA = document.getElementById('cmpA').value;
  const keyB = document.getElementById('cmpB').value;
  const data = await loadRegionComparison(keyA, keyB);
  // Update chart with data[keyA] and data[keyB]
}

// Violations log:
const violations = await loadViolations();
// Populate vio-table tbody
```

---

## Weekly Compliance Check (Cron Job)

Set up a weekly cron job to automatically fire alerts for missing reports:

```bash
# Linux/Mac crontab (every Monday at 8am)
0 8 * * 1 curl -X POST http://localhost:5000/api/admin/run-compliance-check
```

Or run manually:
```bash
curl -X POST http://localhost:5000/api/admin/run-compliance-check
```

---

## API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/api/home/metrics/<region>` | GET | AQI, water, noise for metric cards |
| `/api/home/map/<region>` | GET | Station data for heatmap |
| `/api/home/predict/aqi/<region>` | GET | 24h AQI forecast |
| `/api/home/predict/noise/<region>` | GET | 4-week noise forecast |
| `/api/monitoring/submit` | POST | Submit monitoring reading |
| `/api/monitoring/log/<region>` | GET | Recent submission log |
| `/api/monitoring/stations/<region>` | GET | Stations list |
| `/api/industry/submit` | POST | Submit industry report |
| `/api/industry/log/<id>` | GET | Industry submission history |
| `/api/regional/industry-list/<region>` | GET | Industry compliance table |
| `/api/regional/complaints/<region>` | GET | Citizen complaints |
| `/api/regional/campaign` | POST | Raise campaign → alert to monitoring |
| `/api/admin/region-stats` | GET | All-region summary |
| `/api/admin/compare/<a>/<b>` | GET | Region AQI comparison |
| `/api/admin/violations` | GET | Active violations |
| `/api/alerts/<role>/<user_id>` | GET | Unread alerts |
| `/api/alerts/resolve` | POST | Mark alert resolved |
| `/api/complaint` | POST | Submit citizen complaint |
| `/api/admin/run-compliance-check` | POST | Check missing industry reports |

---

## Database Tables

| Table | Purpose |
|---|---|
| `monitoring_data` | All field readings by monitoring teams |
| `industry_data` | Weekly emission reports by industries |
| `alerts` | All system alerts (limit breaches, missing reports, campaigns) |
| `complaints` | Citizen complaints → regional office |
| `campaigns` | Monitoring campaigns raised by regional officers |
| `users` | All user accounts with roles |
| `monitoring_stations` | Station registry with coordinates |
| `industries` | Industry registry |
| `prescribed_limits` | Configurable limit thresholds |

---

## Weather API (for home page weather card)

Use **OpenWeatherMap free tier**:

1. Sign up at https://openweathermap.org/api → get a free API key
2. In `script.js`, add:

```js
async function loadWeather(city = 'Raipur') {
  const key = 'YOUR_API_KEY_HERE';
  const res = await fetch(
    `https://api.openweathermap.org/data/2.5/weather?q=${city},IN&units=metric&appid=${key}`
  );
  const data = await res.json();
  document.querySelector('.metric-value[data-field="weather"]').textContent =
    `${Math.round(data.main.temp)}°C`;
  document.querySelector('.metric-status[data-field="weather"]').textContent =
    data.weather[0].main;
}
loadWeather('Raipur');
```
