/**
 * Visualization helpers — risk colours, result card rendering.
 */

const RISK_COLORS = {
  low:           '#00c86e',
  moderate:      '#f5d800',
  high:          '#ff8c00',
  extreme:       '#e82020',
  catastrophic:  '#ff007f',
};

const RISK_LABELS = {
  low:           'LOW',
  moderate:      'MODERATE',
  high:          'HIGH',
  extreme:       'EXTREME',
  catastrophic:  'CATASTROPHIC',
};

function getRiskColor(level) {
  return RISK_COLORS[level?.toLowerCase()] || '#888';
}

function renderResultCard(prediction) {
  const card = document.getElementById('result-card');
  const level = prediction.risk_level.toLowerCase();
  const color = getRiskColor(level);
  const label = RISK_LABELS[level] || level.toUpperCase();
  const pulse = (level === 'extreme' || level === 'catastrophic') ? 'pulse-badge' : '';

  const probRows = Object.entries(prediction.risk_probability)
    .map(([lv, prob]) => {
      const pct = Math.round(prob * 100);
      const c = getRiskColor(lv);
      return `
        <div class="prob-row">
          <span class="prob-label">${lv.charAt(0).toUpperCase() + lv.slice(1)}</span>
          <div class="prob-bar-track">
            <div class="prob-bar" style="width:${pct}%;background:${c}"></div>
          </div>
          <span class="prob-pct">${pct}%</span>
        </div>`;
    }).join('');

  const recs = prediction.recommendations
    .map(r => `<li>${r}</li>`)
    .join('');

  card.innerHTML = `
    <div class="result-header">
      <div class="risk-badge ${pulse}" style="background:${color}">
        ${label}
      </div>
      <div class="result-meta">
        <span>FFDI <strong>${prediction.ffdi_score.toFixed(1)}</strong></span>
        <span>${prediction.danger_rating}</span>
        <span>Confidence <strong>${(prediction.confidence * 100).toFixed(0)}%</strong></span>
      </div>
    </div>
    <div class="prob-section">
      <h4>Risk Probability Breakdown</h4>
      ${probRows}
    </div>
    <div class="recommendations">
      <h4>Recommendations</h4>
      <ul>${recs}</ul>
    </div>
  `;
  card.style.borderColor = color;
  card.classList.add('visible');
}

function renderAustraliaResultCard(prediction) {
  const card = document.getElementById('result-card');
  const overallLevel = prediction.overall_risk_level.toLowerCase();
  const overallColor = getRiskColor(overallLevel);
  const overallLabel = RISK_LABELS[overallLevel] || overallLevel.toUpperCase();
  const pulse = (overallLevel === 'extreme' || overallLevel === 'catastrophic') ? 'pulse-badge' : '';

  const rows = prediction.regions.map(r => {
    const color = getRiskColor(r.risk_level);
    const label = RISK_LABELS[r.risk_level] || r.risk_level.toUpperCase();
    return `
      <tr>
        <td><strong>${r.region_id}</strong> <span style="color:var(--text-muted);font-size:0.72rem">${r.name}</span></td>
        <td><span style="color:${color};font-weight:600">${label}</span></td>
        <td>${r.ffdi_score.toFixed(1)}</td>
        <td>${(r.confidence * 100).toFixed(0)}%</td>
      </tr>`;
  }).join('');

  card.innerHTML = `
    <div class="result-header">
      <div class="risk-badge ${pulse}" style="background:${overallColor}">
        ${overallLabel}
      </div>
      <div class="result-meta">
        <span style="color:var(--text-muted)">Worst case across all territories</span>
      </div>
    </div>
    <h4 style="margin-bottom:8px;font-size:0.82rem;color:var(--text-muted)">Per-Territory Breakdown</h4>
    <table style="width:100%;border-collapse:collapse;font-size:0.78rem">
      <thead>
        <tr style="color:var(--text-muted);border-bottom:1px solid var(--panel-border)">
          <th style="text-align:left;padding:4px 6px">Territory</th>
          <th style="text-align:left;padding:4px 6px">Risk</th>
          <th style="text-align:left;padding:4px 6px">FFDI</th>
          <th style="text-align:left;padding:4px 6px">Confidence</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;
  card.style.borderColor = overallColor;
  card.classList.add('visible');
}

function showSpinner(show) {
  document.getElementById('spinner').style.display = show ? 'block' : 'none';
  document.getElementById('result-card').classList.toggle('hidden', show);
}

function showError(msg) {
  const card = document.getElementById('result-card');
  card.innerHTML = `<div class="error-msg">Error: ${msg}</div>`;
  card.style.borderColor = '#e82020';
  card.classList.add('visible');
}
