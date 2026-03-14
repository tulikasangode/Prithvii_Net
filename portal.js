// ===== FONT SIZE =====
let baseFontSize = 16;
function changeFontSize(delta) {
  baseFontSize = Math.min(20, Math.max(13, baseFontSize + delta));
  document.documentElement.style.setProperty('--font-size-base', baseFontSize + 'px');
}

// ===== TIMESTAMP =====
function updateTimestamp() {
  const el = document.getElementById('timestamp');
  if (!el) return;
  const now = new Date();
  el.textContent = now.toLocaleTimeString('en-IN', { hour12: false }) + ' IST';
}
updateTimestamp();
setInterval(updateTimestamp, 1000);

// ===== SCROLL REVEAL =====
const revealObserver = new IntersectionObserver((entries) => {
  entries.forEach((entry, i) => {
    if (entry.isIntersecting) {
      setTimeout(() => entry.target.classList.add('visible'), i * 100);
      revealObserver.unobserve(entry.target);
    }
  });
}, { threshold: 0.08 });

document.querySelectorAll('.reveal').forEach(el => revealObserver.observe(el));

// ===== LOG TABLE DATA =====
const monitoringLogs = [
  { date: '14 Mar 2026', region: 'M.G. Road', status: 'Verified' },
  { date: '14 Mar 2026', region: 'Indore Bypass', status: 'Pending' },
  { date: '14 Mar 2026', region: 'Sanctuary Corridor', status: 'Pending' },
  { date: '14 Mar 2026', region: 'Vijay Nagar', status: 'Verified' },
  { date: '13 Mar 2026', region: 'Airport Area', status: 'Verified' },
  { date: '13 Mar 2026', region: 'Bhawarkuan', status: 'Pending' },
  { date: '13 Mar 2026', region: 'Indore Bypass', status: 'Pending' },
  { date: '12 Mar 2026', region: 'Indore Bypass', status: 'Verified' },
  { date: '12 Mar 2026', region: 'Bhawarkuan', status: 'Verified' },
  { date: '12 Mar 2026', region: 'Indore', status: 'Pending' },
  { date: '11 Mar 2026', region: 'M.G. Road', status: 'Verified' },
  { date: '11 Mar 2026', region: 'Vijay Nagar', status: 'Verified' },
];

const industryLogs = [
  { date: '14 Mar 2026', region: 'Unit A – Bhawarkuan', status: 'Pending' },
  { date: '14 Mar 2026', region: 'Unit B – Dewas Naka', status: 'Verified' },
  { date: '13 Mar 2026', region: 'Unit C – Sanwer Road', status: 'Pending' },
  { date: '13 Mar 2026', region: 'Unit A – Bhawarkuan', status: 'Pending' },
  { date: '12 Mar 2026', region: 'Unit D – Pithampur', status: 'Verified' },
  { date: '12 Mar 2026', region: 'Unit B – Dewas Naka', status: 'Verified' },
  { date: '11 Mar 2026', region: 'Unit C – Sanwer Road', status: 'Pending' },
  { date: '10 Mar 2026', region: 'Unit A – Bhawarkuan', status: 'Verified' },
  { date: '10 Mar 2026', region: 'Unit D – Pithampur', status: 'Pending' },
];

function populateLog() {
  const tbody = document.getElementById('logTableBody');
  if (!tbody) return;

  const logs = (window.PORTAL_TYPE === 'industry') ? industryLogs : monitoringLogs;

  tbody.innerHTML = '';
  logs.forEach((log, i) => {
    const tr = document.createElement('tr');
    tr.style.animationDelay = (i * 50) + 'ms';
    tr.innerHTML = `
      <td>${log.date}</td>
      <td>${log.region}</td>
      <td>
        <span class="status-badge ${log.status === 'Verified' ? 'status-verified' : 'status-pending'}">
          ${log.status}
        </span>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

window.addEventListener('load', populateLog);

// ===== FORM SUBMIT =====
function submitData() {
  const inputs = document.querySelectorAll('.form-input, .form-select, .form-textarea');
  let hasData = false;
  inputs.forEach(inp => { if (inp.value && inp.value !== '--' && inp.value !== '') hasData = true; });

  const btn = document.querySelector('.submit-btn');
  btn.textContent = 'Submitting...';
  btn.style.opacity = '0.7';

  setTimeout(() => {
    btn.textContent = '✅ Submitted!';
    btn.style.background = 'linear-gradient(135deg, #15803d, #166534)';
    addNewLogEntry();
    setTimeout(() => {
      btn.textContent = 'Submit to Database';
      btn.style.opacity = '1';
      btn.style.background = '';
    }, 2000);
  }, 1200);
}

function addNewLogEntry() {
  const tbody = document.getElementById('logTableBody');
  if (!tbody) return;
  const now = new Date();
  const dateStr = now.toLocaleDateString('en-IN', { day:'2-digit', month:'short', year:'numeric' });

  const selects = document.querySelectorAll('.form-select');
  let region = 'Unknown Region';
  if (selects.length > 0 && selects[0].value) region = selects[0].value;

  const tr = document.createElement('tr');
  tr.style.background = 'rgba(74,222,128,0.07)';
  tr.innerHTML = `
    <td>${dateStr}</td>
    <td>${region}</td>
    <td><span class="status-badge status-pending">Pending</span></td>
  `;
  tbody.insertBefore(tr, tbody.firstChild);
  setTimeout(() => { tr.style.background = ''; }, 2000);
}

// ===== CLEAR FORM =====
function clearForm() {
  document.querySelectorAll('.form-input').forEach(inp => inp.value = '');
  document.querySelectorAll('.form-textarea').forEach(ta => ta.value = '');
}

// ===== AQI BAR =====
const aqiInput = document.querySelector('.form-input[max="500"]');
if (aqiInput) {
  aqiInput.addEventListener('input', () => {
    const val = Math.min(parseFloat(aqiInput.value) || 0, 500);
    const pct = (val / 500) * 100;
    const fill = document.getElementById('aqiFill');
    if (fill) fill.style.width = pct + '%';
  });
}
