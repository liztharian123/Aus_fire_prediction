/**
 * Leaflet map initialisation and Australian region GeoJSON rendering.
 */

const AU_CENTER = [-25.2744, 133.7751];
const AU_ZOOM = 4;

// Simplified Australian state boundaries as GeoJSON
// Coordinates are approximate bounding polygons for visualization
const AU_REGIONS_GEOJSON = {
  type: "FeatureCollection",
  features: [
    {
      type: "Feature",
      properties: { id: "NSW", name: "New South Wales" },
      geometry: {
        type: "Polygon",
        coordinates: [[[141,-29],[153.6,-28.2],[153.6,-37.5],[150.5,-37.5],[149,-37.5],[148,-36.9],[147,-36],[143.5,-35.5],[141,-34.5],[141,-29]]]
      }
    },
    {
      type: "Feature",
      properties: { id: "VIC", name: "Victoria" },
      geometry: {
        type: "Polygon",
        coordinates: [[[141,-34.5],[147,-36],[148,-36.9],[149,-37.5],[150.5,-37.5],[149.9,-37.9],[147.5,-38.8],[146,-39],[144,-38.7],[142,-38.7],[141,-38.5],[141,-34.5]]]
      }
    },
    {
      type: "Feature",
      properties: { id: "QLD", name: "Queensland" },
      geometry: {
        type: "Polygon",
        coordinates: [[[138,-26],[141,-26],[141,-29],[153.6,-28.2],[153.6,-27],[153,-25],[152,-24],[151,-22],[150,-19],[149,-17],[142,-10.7],[139,-17],[138,-20],[136,-16],[138,-26]]]
      }
    },
    {
      type: "Feature",
      properties: { id: "SA", name: "South Australia" },
      geometry: {
        type: "Polygon",
        coordinates: [[[129,-26],[138,-26],[136,-16],[131,-16],[129,-22],[129,-26]]]
      }
    },
    {
      type: "Feature",
      properties: { id: "SA", name: "South Australia (South)" },
      geometry: {
        type: "Polygon",
        coordinates: [[[129,-26],[138,-26],[141,-26],[141,-34.5],[129,-34.5],[129,-26]]]
      }
    },
    {
      type: "Feature",
      properties: { id: "WA", name: "Western Australia" },
      geometry: {
        type: "Polygon",
        coordinates: [[[113,-22],[114,-22],[115,-34],[117,-35],[119,-34.5],[122,-34],[123.5,-34.5],[126,-34],[129,-34],[129,-14],[123,-14],[121,-14],[118,-15],[116,-20],[113,-22]]]
      }
    },
    {
      type: "Feature",
      properties: { id: "NT", name: "Northern Territory" },
      geometry: {
        type: "Polygon",
        coordinates: [[[129,-14],[129,-26],[138,-26],[136,-16],[131,-16],[129,-14]]]
      }
    },
    {
      type: "Feature",
      properties: { id: "TAS", name: "Tasmania" },
      geometry: {
        type: "Polygon",
        coordinates: [[[144.5,-40.5],[148,-40],[148.5,-41.5],[148,-43.5],[147,-43.6],[145.5,-43.5],[144,-43],[143,-41],[144.5,-40.5]]]
      }
    },
    {
      type: "Feature",
      properties: { id: "ACT", name: "ACT" },
      geometry: {
        type: "Polygon",
        coordinates: [[[148.7,-35.1],[149.4,-35.1],[149.4,-35.9],[148.7,-35.9],[148.7,-35.1]]]
      }
    },
  ]
};

let mapInstance = null;
const regionLayers = {};
const regionRiskMap = {};
const regionMetaMap = {};

function initMap() {
  mapInstance = L.map('map', {
    center: AU_CENTER,
    zoom: AU_ZOOM,
    minZoom: 3,
    maxZoom: 12,
    zoomControl: true,
  });

  L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
    attribution: 'Tiles &copy; Esri &mdash; Source: Esri, Maxar, Earthstar Geographics',
    maxZoom: 19,
  }).addTo(mapInstance);

  // Place name labels on top of satellite imagery
  L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}', {
    attribution: '',
    maxZoom: 19,
    opacity: 0.8,
  }).addTo(mapInstance);

  renderRegions(mapInstance);
  loadInitialRegionRisks();
  loadHotspots(mapInstance);
  addMapControls(mapInstance);

  return mapInstance;
}

function getRegionStyle(riskLevel) {
  const color = getRiskColor(riskLevel || 'low');
  return {
    fillColor: color,
    weight: 1,
    opacity: 0.5,
    color: '#ffffff',
    fillOpacity: 0.18,
  };
}

function renderRegions(map) {
  // Group features by region id so SA's two polygons are one layer
  const grouped = {};
  AU_REGIONS_GEOJSON.features.forEach(f => {
    const id = f.properties.id;
    if (!grouped[id]) grouped[id] = { type: "FeatureCollection", features: [], id };
    grouped[id].features.push(f);
  });

  Object.values(grouped).forEach(group => {
    const layer = L.geoJSON(group, {
      style: () => getRegionStyle('low'),
      onEachFeature(feature, lyr) {
        const id = feature.properties.id;
        lyr.on('mouseover', (e) => {
          const risk = regionRiskMap[id] || 'unknown';
          const meta = regionMetaMap[id] || {};
          e.target.setStyle({ fillOpacity: 0.4, weight: 1.5, opacity: 0.8 });
          const tempStr = meta.temperature != null ? `${meta.temperature}°C` : '—';
          const humStr  = meta.humidity    != null ? `${meta.humidity}%`    : '—';
          const src     = meta.weather_source === 'BOM live' ? ' <span style="color:#4fc3f7">(live)</span>' : '';
          e.target.bindTooltip(
            `<strong>${feature.properties.name}</strong><br>Risk: ${(risk).toUpperCase()}<br>Temp: ${tempStr} &nbsp; Humidity: ${humStr}${src}`,
            { sticky: true }
          ).openTooltip();
        });
        lyr.on('mouseout', (e) => {
          e.target.setStyle(getRegionStyle(regionRiskMap[id] || 'low'));
          e.target.closeTooltip();
        });
        lyr.on('click', () => {
          const region = id;
          document.getElementById('region').value = region;
          applyRegionalDefaults(region);
        });
      }
    }).addTo(map);

    regionLayers[group.id] = layer;
  });
}

function updateRegionRisk(regionId, riskLevel) {
  regionRiskMap[regionId] = riskLevel;
  const layer = regionLayers[regionId];
  if (layer) {
    layer.setStyle(getRegionStyle(riskLevel));
  }
}

async function loadInitialRegionRisks() {
  try {
    const regions = await api.getRegions();
    regions.forEach(r => {
      updateRegionRisk(r.region_id, r.risk_level);
      regionMetaMap[r.region_id] = r;
    });
    renderRegionTable(regions);
  } catch (e) {
    console.warn('Could not load region risks:', e.message);
  }
}

function renderRegionTable(regions) {
  const tbody = document.querySelector('#region-table tbody');
  if (!tbody) return;
  tbody.innerHTML = regions.map(r => {
    const color = getRiskColor(r.risk_level);
    const live = r.weather_source === 'BOM live' ? ' <span title="Live BOM data" style="color:#4fc3f7">●</span>' : '';
    const temp = r.temperature != null ? `${r.temperature}°C` : '—';
    const hum  = r.humidity    != null ? `${r.humidity}%`    : '—';
    return `<tr>
      <td>${r.name}${live}</td>
      <td><span class="risk-pill" style="background:${color}">${r.risk_level.toUpperCase()}</span></td>
      <td>${r.ffdi_score.toFixed(1)}</td>
      <td>${temp}</td>
      <td>${hum}</td>
    </tr>`;
  }).join('');
}

function addMapControls(map) {
  // Hotspot toggle + year filter
  const ctrl = L.control({ position: 'topright' });
  ctrl.onAdd = () => {
    const div = L.DomUtil.create('div', 'map-control-box');
    div.innerHTML = `
      <label><input type="checkbox" id="toggle-hotspots"> Show Historical Fires</label><br>
      <select id="hotspot-year">
        <option value="">All Years</option>
        <option value="2019">2019 (Black Summer)</option>
        <option value="2009">2009 (Black Saturday)</option>
        <option value="2003">2003 (Canberra)</option>
        <option value="1983">1983 (Ash Wednesday)</option>
      </select>
    `;
    L.DomEvent.disableClickPropagation(div);
    return div;
  };
  ctrl.addTo(map);

  setTimeout(() => {
    document.getElementById('toggle-hotspots')?.addEventListener('change', () => toggleHotspots(map));
    document.getElementById('hotspot-year')?.addEventListener('change', (e) => {
      loadHotspots(map, e.target.value || null);
    });
  }, 500);
}
