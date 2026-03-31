/**
 * Historical fire hotspot overlay on the Leaflet map.
 */
let hotspotLayer = null;
let hotspotVisible = false;

const SEVERITY_RADIUS = {
  low:           6,
  moderate:      8,
  high:          10,
  extreme:       14,
  catastrophic:  18,
};

function formatArea(ha) {
  if (ha >= 1000000) return (ha / 1000000).toFixed(1) + 'M ha';
  if (ha >= 1000) return (ha / 1000).toFixed(0) + 'K ha';
  return ha + ' ha';
}

function renderHotspots(map, hotspots) {
  if (hotspotLayer) {
    map.removeLayer(hotspotLayer);
  }
  hotspotLayer = L.layerGroup();

  hotspots.forEach(h => {
    const color = getRiskColor(h.severity);
    const radius = SEVERITY_RADIUS[h.severity] || 8;
    const marker = L.circleMarker([h.lat, h.lng], {
      radius,
      fillColor: color,
      color: '#fff',
      weight: 1,
      opacity: 0.9,
      fillOpacity: 0.75,
    }).bindPopup(`
      <div class="hotspot-popup">
        <strong>${h.name}</strong><br>
        Year: ${h.year}<br>
        Area: ${formatArea(h.area_ha)}<br>
        Severity: <span style="color:${color};font-weight:bold">${h.severity.toUpperCase()}</span>
      </div>
    `);
    hotspotLayer.addLayer(marker);
  });

  if (hotspotVisible) {
    hotspotLayer.addTo(map);
  }
}

async function loadHotspots(map, year = null) {
  try {
    const data = await api.getHotspots(year);
    renderHotspots(map, data);
  } catch (e) {
    console.warn('Could not load hotspots:', e.message);
  }
}

function toggleHotspots(map) {
  if (!hotspotLayer) return;
  hotspotVisible = !hotspotVisible;
  if (hotspotVisible) {
    hotspotLayer.addTo(map);
  } else {
    map.removeLayer(hotspotLayer);
  }
}
