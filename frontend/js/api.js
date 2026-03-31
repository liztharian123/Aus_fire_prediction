/**
 * API module — all calls to the FastAPI backend.
 * Set API_BASE to your deployed Render URL in production.
 */
const API_BASE = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
  ? 'http://localhost:8003'
  : 'https://aus-fire-api.onrender.com';   // <-- Update after deploying to Render

const api = {
  async predict(data) {
    const res = await fetch(`${API_BASE}/api/v1/predict`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Prediction failed (${res.status})`);
    }
    return res.json();
  },

  async predictAustralia(data) {
    const res = await fetch(`${API_BASE}/api/v1/predict/australia`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Prediction failed (${res.status})`);
    }
    return res.json();
  },

  async getRegions() {
    const res = await fetch(`${API_BASE}/api/v1/regions`);
    if (!res.ok) throw new Error('Failed to load regions');
    return res.json();
  },

  async getHotspots(year = null) {
    const url = year ? `${API_BASE}/api/v1/hotspots?year=${year}` : `${API_BASE}/api/v1/hotspots`;
    const res = await fetch(url);
    if (!res.ok) throw new Error('Failed to load hotspots');
    return res.json();
  },

  async getLiveWeather(regionId) {
    const res = await fetch(`${API_BASE}/api/v1/weather/${regionId}`);
    if (!res.ok) throw new Error('BOM data unavailable');
    return res.json();
  },

  async health() {
    const res = await fetch(`${API_BASE}/health`);
    return res.json();
  },
};
