/**
 * Prediction form — input handling, defaults, submission.
 */

// Regional seasonal defaults: [temp, humidity, windSpeed, rainfall7d, droughtFactor, vegIndex]
const REGIONAL_DEFAULTS = {
  AUS: { summer: [35, 35, 26, 4, 6.2, 0.35], winter: [17, 60, 17, 10, 3,   0.50] },
  NSW: { summer: [38, 22, 35, 2, 7.5, 0.25], winter: [15, 65, 15, 12, 2.5, 0.55] },
  VIC: { summer: [36, 25, 30, 3, 7,   0.25], winter: [12, 70, 18, 15, 2,   0.60] },
  QLD: { summer: [33, 55, 20, 8, 5,   0.50], winter: [26, 45, 14, 3,  4,   0.40] },
  WA:  { summer: [40, 18, 30, 1, 8,   0.20], winter: [18, 60, 20, 10, 3,   0.50] },
  SA:  { summer: [40, 20, 28, 1, 8,   0.20], winter: [14, 65, 18, 8,  2.5, 0.55] },
  TAS: { summer: [24, 50, 25, 5, 3.5, 0.60], winter: [10, 75, 20, 20, 1,   0.65] },
  NT:  { summer: [35, 60, 18, 8, 4,   0.55], winter: [30, 35, 14, 1,  7,   0.30] },
  ACT: { summer: [34, 28, 22, 3, 6.5, 0.35], winter: [10, 65, 14, 12, 2,   0.55] },
};

function getCurrentSeason() {
  const month = new Date().getMonth() + 1; // 1-12
  // Southern Hemisphere
  if ([12, 1, 2].includes(month)) return 'summer';
  if ([3, 4, 5].includes(month)) return 'autumn';
  if ([6, 7, 8].includes(month)) return 'winter';
  return 'spring';
}

function setFieldValue(id, value) {
  const el = document.getElementById(id);
  const slider = document.getElementById(id + '-slider');
  if (el) el.value = value;
  if (slider) slider.value = value;
}

function applyRegionalDefaults(region) {
  const season = document.getElementById('season').value || getCurrentSeason();
  const profile = REGIONAL_DEFAULTS[region.toUpperCase()];
  if (!profile) return;
  const vals = profile[season] || profile['summer'];
  const fields = ['temperature', 'humidity', 'wind-speed', 'rainfall', 'drought-factor', 'vegetation-index'];
  fields.forEach((id, i) => setFieldValue(id, vals[i]));
}

async function applyLiveBOMData(region) {
  const btn = document.getElementById('btn-live');
  if (btn) { btn.textContent = 'Loading…'; btn.disabled = true; }
  try {
    const obs = await api.getLiveWeather(region);
    setFieldValue('temperature', obs.temperature);
    setFieldValue('humidity', obs.humidity);
    setFieldValue('wind-speed', obs.wind_speed);
    setFieldValue('drought-factor', obs.drought_factor);
    // rainfall_24h → use as proxy for rainfall field
    setFieldValue('rainfall', Math.min(obs.rainfall_24h * 7, 300).toFixed(1));

    const note = document.getElementById('bom-source-note');
    if (note) {
      note.textContent = `Live data: ${obs.station_name} — ${obs.last_updated}`;
      note.style.display = 'block';
    }
  } catch (e) {
    alert('Could not fetch live BOM data. Using regional defaults instead.');
    applyRegionalDefaults(region);
  } finally {
    if (btn) { btn.textContent = 'Load Live BOM Data'; btn.disabled = false; }
  }
}

function syncSlider(inputId, sliderId) {
  const input = document.getElementById(inputId);
  const slider = document.getElementById(sliderId);
  if (!input || !slider) return;
  input.addEventListener('input', () => { slider.value = input.value; });
  slider.addEventListener('input', () => { input.value = slider.value; });
}

function initForm(map) {
  // Set season default
  document.getElementById('season').value = getCurrentSeason();

  // Sync all sliders
  syncSlider('temperature', 'temperature-slider');
  syncSlider('humidity', 'humidity-slider');
  syncSlider('wind-speed', 'wind-speed-slider');
  syncSlider('drought-factor', 'drought-factor-slider');
  syncSlider('vegetation-index', 'vegetation-index-slider');

  // Disable Live BOM button for All Australia (no single station)
  const regionSelect = document.getElementById('region');
  const btnLive = document.getElementById('btn-live');
  function updateLiveBtnState() {
    if (regionSelect.value === 'AUS') {
      btnLive.disabled = true;
      btnLive.title = 'Live BOM data is not available for All Australia — select a specific state';
    } else {
      btnLive.disabled = false;
      btnLive.title = 'Load current live weather from BOM for selected region';
    }
  }
  regionSelect?.addEventListener('change', () => {
    updateLiveBtnState();
    const card = document.getElementById('result-card');
    card.innerHTML = '<p style="color:var(--text-muted);font-size:0.82rem">Fill in the weather conditions above and click <strong>Predict Risk</strong>.</p>';
    card.style.borderColor = '';
    card.classList.remove('visible');
    document.getElementById('bom-source-note').style.display = 'none';
  });
  updateLiveBtnState();

  // Regional defaults button
  document.getElementById('btn-defaults')?.addEventListener('click', () => {
    const region = document.getElementById('region').value;
    applyRegionalDefaults(region);
  });

  // Live BOM data button
  btnLive?.addEventListener('click', () => {
    const region = document.getElementById('region').value;
    applyLiveBOMData(region);
  });

  // Form submission
  document.getElementById('prediction-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = {
      temperature:      parseFloat(document.getElementById('temperature').value),
      humidity:         parseFloat(document.getElementById('humidity').value),
      wind_speed:       parseFloat(document.getElementById('wind-speed').value),
      rainfall_7day:    parseFloat(document.getElementById('rainfall').value),
      drought_factor:   parseFloat(document.getElementById('drought-factor').value),
      vegetation_index: parseFloat(document.getElementById('vegetation-index').value),
      season:           document.getElementById('season').value,
      region:           document.getElementById('region').value,
    };

    showSpinner(true);
    try {
      if (data.region === 'AUS') {
        const prediction = await api.predictAustralia(data);
        renderAustraliaResultCard(prediction);
        prediction.regions.forEach(r => updateRegionRisk(r.region_id, r.risk_level));
      } else {
        const prediction = await api.predict(data);
        renderResultCard(prediction);
        updateRegionRisk(data.region, prediction.risk_level);
      }
    } catch (err) {
      showError(err.message);
    } finally {
      showSpinner(false);
    }
  });
}
