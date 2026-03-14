// ===== FONT SIZE =====
let baseFontSize = 16;
function changeFontSize(delta) {
  baseFontSize = Math.min(20, Math.max(13, baseFontSize + delta));
  document.documentElement.style.setProperty('--font-size-base', baseFontSize + 'px');
}

// ===== NAVBAR SCROLL =====
window.addEventListener('scroll', () => {
  const nav = document.getElementById('navbar');
  nav.classList.toggle('scrolled', window.scrollY > 60);
  updateActiveNavLink();
});

function updateActiveNavLink() {
  const links = document.querySelectorAll('.nav-link');
  const sections = ['home', 'dashboard', 'faqs', 'contact'];
  let current = '';
  sections.forEach(id => {
    const el = document.getElementById(id);
    if (el && window.scrollY >= el.offsetTop - 100) current = id;
  });
  links.forEach(l => {
    l.classList.remove('active');
    if (l.getAttribute('href') === '#' + current) l.classList.add('active');
  });
}

// ===== LOGIN DROPDOWN =====
function toggleLoginMenu() {
  document.getElementById('loginDropdown').classList.toggle('open');
}

document.addEventListener('click', (e) => {
  const wrapper = document.querySelector('.login-wrapper');
  if (!wrapper.contains(e.target)) {
    document.getElementById('loginDropdown').classList.remove('open');
  }
});

// ===== LOGIN MODAL =====
function openLoginModal(role) {
  document.getElementById('modalRole').textContent = role;
  document.getElementById('loginDropdown').classList.remove('open');
  const overlay = document.getElementById('modalOverlay');
  const modal = document.getElementById('loginModal');
  overlay.classList.add('open');
  setTimeout(() => { modal.classList.add('open'); }, 10);
  document.getElementById('modalSubmit').onclick = () => handleLogin(role);
}

function closeLoginModal() {
  const modal = document.getElementById('loginModal');
  const overlay = document.getElementById('modalOverlay');
  modal.classList.remove('open');
  setTimeout(() => { overlay.classList.remove('open'); }, 350);
}

function handleLogin(role) {
  const pageMap = {
    'Super Admin': 'superadmin.html',
    'Regional Office': 'regional.html',
    'Monitoring Team': 'monitoring.html',
    'Industry User': 'industry.html'
  };
  const target = pageMap[role];
  if (target) window.location.href = target;
}

// ===== FAQ TOGGLE =====
function toggleFaq(el) {
  el.classList.toggle('open');
  el.nextElementSibling.classList.toggle('open');
}

// ===== SCROLL REVEAL =====
const revealObserver = new IntersectionObserver((entries) => {
  entries.forEach((entry, i) => {
    if (entry.isIntersecting) {
      setTimeout(() => entry.target.classList.add('visible'), i * 80);
      revealObserver.unobserve(entry.target);
    }
  });
}, { threshold: 0.1 });

document.querySelectorAll('.reveal').forEach(el => revealObserver.observe(el));

// ===== LEAFLET MAP WITH CANVAS HEATMAP =====
const locationData = {
  raipur:   { lat: 21.2514, lng: 81.6296, zoom: 12 },
  bhilai:   { lat: 21.2090, lng: 81.4285, zoom: 12 },
  korba:    { lat: 22.3595, lng: 82.7501, zoom: 12 },
  bilaspur: { lat: 22.0796, lng: 82.1391, zoom: 12 },
  raigarh:  { lat: 21.8974, lng: 83.3960, zoom: 12 },
  durg:     { lat: 21.1904, lng: 81.2849, zoom: 12 },
};

const locationZones = {
  raipur: [
    { lat: 21.2514, lng: 81.6296, name: 'Raipur City Centre', aqi: 138, status: 'Moderate' },
    { lat: 21.2600, lng: 81.6400, name: 'Telibandha', aqi: 95, status: 'Good' },
    { lat: 21.2350, lng: 81.6150, name: 'Pandri', aqi: 162, status: 'Unhealthy' },
    { lat: 21.2700, lng: 81.6500, name: 'Shankar Nagar', aqi: 80, status: 'Good' },
    { lat: 21.2450, lng: 81.6480, name: 'Amanaka', aqi: 148, status: 'Moderate' },
  ],
  bhilai: [
    { lat: 21.2090, lng: 81.4285, name: 'Bhilai Steel Plant', aqi: 185, status: 'Unhealthy' },
    { lat: 21.2200, lng: 81.4400, name: 'Sector 6', aqi: 112, status: 'Moderate' },
    { lat: 21.1950, lng: 81.4150, name: 'Durg Road', aqi: 90, status: 'Good' },
  ],
  korba: [
    { lat: 22.3595, lng: 82.7501, name: 'Korba Industrial', aqi: 210, status: 'Unhealthy' },
    { lat: 22.3700, lng: 82.7600, name: 'NTPC Area', aqi: 175, status: 'Unhealthy' },
    { lat: 22.3450, lng: 82.7350, name: 'Korba Town', aqi: 130, status: 'Moderate' },
  ],
  bilaspur: [
    { lat: 22.0796, lng: 82.1391, name: 'Bilaspur Central', aqi: 118, status: 'Moderate' },
    { lat: 22.0900, lng: 82.1500, name: 'Vyapar Vihar', aqi: 85, status: 'Good' },
  ],
  raigarh: [
    { lat: 21.8974, lng: 83.3960, name: 'Raigarh Industrial', aqi: 168, status: 'Unhealthy' },
    { lat: 21.9100, lng: 83.4100, name: 'Raigarh Town', aqi: 102, status: 'Moderate' },
  ],
  durg: [
    { lat: 21.1904, lng: 81.2849, name: 'Durg Central', aqi: 108, status: 'Moderate' },
    { lat: 21.2000, lng: 81.2950, name: 'Bhilai-Durg', aqi: 88, status: 'Good' },
  ],
};

let leafletMap = null;
let heatLayer = null;
let markersLayer = null;

window.addEventListener('load', () => {
  initMap('raipur');
});

function initMap(locKey) {
  const loc = locationData[locKey];
  if (!leafletMap) {
    leafletMap = L.map('map', { zoomControl: true, scrollWheelZoom: false }).setView([loc.lat, loc.lng], loc.zoom);
    L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
      attribution: '© OpenStreetMap © CARTO', subdomains: 'abcd', maxZoom: 18
    }).addTo(leafletMap);

    const legend = L.control({ position: 'bottomright' });
    legend.onAdd = () => {
      const div = L.DomUtil.create('div');
      div.innerHTML = `<div style="background:rgba(255,255,255,0.95);border:1px solid rgba(13,110,74,0.2);border-radius:8px;padding:8px 12px;font-family:'Exo 2',sans-serif;font-size:0.7rem;color:#1e4535;box-shadow:0 2px 8px rgba(0,0,0,0.1)">
        <div style="font-weight:700;color:#0d6e4a;margin-bottom:5px;letter-spacing:1px">AQI LEGEND</div>
        <div style="display:flex;align-items:center;gap:6px;margin-bottom:3px"><span style="width:11px;height:11px;background:#0d6e4a;border-radius:50%;display:inline-block"></span>Good (0–100)</div>
        <div style="display:flex;align-items:center;gap:6px;margin-bottom:3px"><span style="width:11px;height:11px;background:#ca8a04;border-radius:50%;display:inline-block"></span>Moderate (100–150)</div>
        <div style="display:flex;align-items:center;gap:6px"><span style="width:11px;height:11px;background:#dc2626;border-radius:50%;display:inline-block"></span>Unhealthy (150+)</div>
      </div>`;
      return div;
    };
    legend.addTo(leafletMap);
  } else {
    leafletMap.setView([loc.lat, loc.lng], loc.zoom);
  }
  renderHeatAndMarkers(locKey);
}

function renderHeatAndMarkers(locKey) {
  const loc = locationData[locKey];
  const zones = locationZones[locKey];

  // Remove old markers
  if (markersLayer) { markersLayer.forEach(m => leafletMap.removeLayer(m)); }
  markersLayer = [];

  zones.forEach(z => {
    const color = z.aqi > 150 ? '#dc2626' : z.aqi > 100 ? '#ca8a04' : '#0d6e4a';
    const m = L.circleMarker([z.lat, z.lng], {
      radius: 9, fillColor: color, color: '#fff', weight: 2, opacity: 1, fillOpacity: 0.9
    }).addTo(leafletMap).bindPopup(`
      <div style="font-family:'Exo 2',sans-serif;min-width:150px;padding:8px">
        <strong style="color:#0d6e4a">${z.name}</strong><br/>
        AQI: <strong style="color:${color}">${z.aqi}</strong><br/>
        Status: <strong style="color:${color}">${z.status}</strong>
      </div>
    `);
    markersLayer.push(m);
  });

  // Canvas heatmap
  if (heatLayer) { leafletMap.removeLayer(heatLayer); }

  const heatPoints = zones.map(z => ({ lat: z.lat, lng: z.lng, intensity: Math.min(z.aqi / 220, 1) }));

  heatLayer = L.Layer.extend({
    _pts: heatPoints,
    onAdd(map) {
      this._map = map;
      const pane = map.getPane('overlayPane');
      this._canvas = L.DomUtil.create('canvas', '', pane);
      this._canvas.style.cssText = 'pointer-events:none;position:absolute;z-index:200;';
      map.on('moveend zoomend resize', this._redraw, this);
      this._redraw();
    },
    onRemove(map) {
      L.DomUtil.remove(this._canvas);
      map.off('moveend zoomend resize', this._redraw, this);
    },
    _redraw() {
      const map = this._map;
      const canvas = this._canvas;
      const topLeft = map.latLngToLayerPoint(map.getBounds().getNorthWest());
      const size = map.getSize();
      canvas.width = size.x; canvas.height = size.y;
      L.DomUtil.setPosition(canvas, topLeft);
      const ctx = canvas.getContext('2d');
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      this._pts.forEach(pt => {
        const p = map.latLngToLayerPoint([pt.lat, pt.lng]);
        const x = p.x - topLeft.x, y = p.y - topLeft.y;
        const r = 55 * pt.intensity + 22;
        const g = ctx.createRadialGradient(x, y, 0, x, y, r);
        const a = pt.intensity * 0.5;
        if (pt.intensity > 0.7) {
          g.addColorStop(0, `rgba(220,38,38,${a})`); g.addColorStop(0.45, `rgba(249,115,22,${a*0.6})`); g.addColorStop(1, 'rgba(220,38,38,0)');
        } else if (pt.intensity > 0.45) {
          g.addColorStop(0, `rgba(202,138,4,${a})`); g.addColorStop(0.5, `rgba(202,138,4,${a*0.5})`); g.addColorStop(1, 'rgba(202,138,4,0)');
        } else {
          g.addColorStop(0, `rgba(13,110,74,${a})`); g.addColorStop(0.5, `rgba(13,110,74,${a*0.4})`); g.addColorStop(1, 'rgba(13,110,74,0)');
        }
        ctx.beginPath(); ctx.fillStyle = g; ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
      });
    }
  });

  heatLayer = new heatLayer();
  heatLayer._pts = heatPoints;
  heatLayer.addTo(leafletMap);
}

function changeLocation(val) {
  initMap(val);
}

// ===== CHARTS =====
window.addEventListener('load', () => {
  const hours = Array.from({length: 24}, (_, i) => ((new Date().getHours() + i) % 24) + ':00');
  const aqiData = [142,138,130,125,122,128,135,148,160,168,172,175,170,162,155,148,140,132,125,120,118,122,130,138];

  // AQI Chart
  new Chart(document.getElementById('aqiChart').getContext('2d'), {
    type: 'line',
    data: {
      labels: hours,
      datasets: [
        {
          label: 'AQI',
          data: aqiData,
          borderColor: '#0d6e4a',
          backgroundColor: 'rgba(13,110,74,0.08)',
          borderWidth: 2.5,
          pointRadius: 3,
          pointBackgroundColor: '#0d6e4a',
          pointBorderColor: '#fff',
          tension: 0.4,
          fill: true
        },
        {
          label: 'Upper Bound',
          data: aqiData.map(v => v + 18),
          borderColor: 'rgba(13,110,74,0.25)',
          borderWidth: 1,
          borderDash: [4,4],
          pointRadius: 0,
          tension: 0.4,
          fill: false
        },
        {
          label: 'Lower Bound',
          data: aqiData.map(v => v - 15),
          borderColor: 'rgba(13,110,74,0.25)',
          borderWidth: 1,
          borderDash: [4,4],
          pointRadius: 0,
          tension: 0.4,
          fill: '-1',
          backgroundColor: 'rgba(13,110,74,0.04)'
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      aspectRatio: 2.2,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#fff',
          titleColor: '#0d6e4a',
          bodyColor: '#3a6b54',
          borderColor: 'rgba(13,110,74,0.3)',
          borderWidth: 1
        }
      },
      scales: {
        x: {
          grid: { color: 'rgba(13,110,74,0.08)' },
          ticks: { color: '#5a8a72', font: { size: 10 }, maxTicksLimit: 8 }
        },
        y: {
          grid: { color: 'rgba(13,110,74,0.08)' },
          ticks: { color: '#5a8a72', font: { size: 10 } },
          min: 80, max: 220
        }
      }
    }
  });

  // Noise Chart
  const weekLabels = ['Wk1 Day','Wk1 Night','Wk2 Day','Wk2 Night','Wk3 Day','Wk3 Night','Wk4 Day','Wk4 Night'];
  new Chart(document.getElementById('noiseChart').getContext('2d'), {
    type: 'bar',
    data: {
      labels: weekLabels,
      datasets: [
        {
          label: 'Day (dB)',
          data: [52,0,48,0,55,0,50,0],
          backgroundColor: 'rgba(13,110,74,0.65)',
          borderColor: '#0d6e4a',
          borderWidth: 1.5,
          borderRadius: 5
        },
        {
          label: 'Night (dB)',
          data: [0,33,0,30,0,38,0,29],
          backgroundColor: 'rgba(29,184,122,0.35)',
          borderColor: '#1db87a',
          borderWidth: 1.5,
          borderRadius: 5
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      aspectRatio: 2.2,
      plugins: {
        legend: { labels: { color: '#3a6b54', font: { size: 10 }, boxWidth: 12 } },
        tooltip: {
          backgroundColor: '#fff',
          titleColor: '#0d6e4a',
          bodyColor: '#3a6b54',
          borderColor: 'rgba(13,110,74,0.3)',
          borderWidth: 1
        }
      },
      scales: {
        x: { grid: { color: 'rgba(13,110,74,0.08)' }, ticks: { color: '#5a8a72', font: { size: 9 } } },
        y: { grid: { color: 'rgba(13,110,74,0.08)' }, ticks: { color: '#5a8a72', font: { size: 10 } }, min: 0, max: 80 }
      }
    }
  });
});