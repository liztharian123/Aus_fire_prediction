"""
Bureau of Meteorology (BOM) live weather data service.
Fetches current observations from BOM's public JSON feeds.
Data is cached for 10 minutes to avoid excessive requests.
"""
import time
import httpx
from typing import Optional

# BOM JSON feed URL pattern:
# http://www.bom.gov.au/fwo/{product_id}/{product_id}.{wmo_id}.json
BOM_BASE = "https://www.bom.gov.au/fwo"

# Representative capital-city stations per state/territory
# Format: (product_id, wmo_id, station_name)
REGION_STATIONS = {
    "NSW": ("IDN60901", "94768", "Sydney (Observatory Hill)"),
    "VIC": ("IDV60901", "94866", "Melbourne (Olympic Park)"),
    "QLD": ("IDQ60901", "94576", "Brisbane"),
    "WA":  ("IDW60901", "94610", "Perth Airport"),
    "SA":  ("IDS60801", "94655", "Adelaide Airport"),
    "TAS": ("IDT60901", "94970", "Hobart (Ellerslie Road)"),
    "NT":  ("IDD60901", "94120", "Darwin Airport"),
    "ACT": ("IDN60801", "94926", "Canberra Airport"),
}

# Default drought factors per region (requires long-term KBDI data not in BOM obs)
REGION_DROUGHT_DEFAULTS = {
    "NSW": 5.0, "VIC": 4.0, "QLD": 4.0, "WA": 5.0,
    "SA": 5.0, "TAS": 3.0, "NT": 6.0, "ACT": 3.5,
}

# Simple in-memory cache: {region_id: (timestamp, data)}
_cache: dict = {}
CACHE_TTL = 600  # 10 minutes


async def fetch_bom_observation(region_id: str) -> Optional[dict]:
    """Fetch the latest weather observation for a region from BOM."""
    now = time.time()
    if region_id in _cache:
        ts, data = _cache[region_id]
        if now - ts < CACHE_TTL:
            return data

    station = REGION_STATIONS.get(region_id.upper())
    if not station:
        return None

    product_id, wmo_id, station_name = station
    url = f"{BOM_BASE}/{product_id}/{product_id}.{wmo_id}.json"

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://www.bom.gov.au",
            "Accept": "application/json, text/plain, */*",
        }
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            payload = resp.json()

        obs_list = payload.get("observations", {}).get("data", [])
        if not obs_list:
            return None

        # Most recent observation is first
        obs = obs_list[0]

        air_temp = obs.get("air_temp")
        rel_hum = obs.get("rel_hum")
        wind_kmh = obs.get("wind_spd_kmh")
        rain_raw = obs.get("rain_trace", "0")
        local_time = obs.get("local_date_time", "")

        # rain_trace can be "0.0", "-", "Trace" etc.
        try:
            rainfall_24h = float(rain_raw)
        except (ValueError, TypeError):
            rainfall_24h = 0.0

        # Skip if core fields are missing
        if air_temp is None or rel_hum is None or wind_kmh is None:
            return None

        data = {
            "temperature": float(air_temp),
            "humidity": float(rel_hum),
            "wind_speed": float(wind_kmh),
            "rainfall_24h": rainfall_24h,
            "station_name": station_name,
            "last_updated": local_time,
            "weather_source": "BOM live",
        }
        _cache[region_id] = (now, data)
        return data

    except Exception:
        # Return cached (stale) data if available, else None
        if region_id in _cache:
            return _cache[region_id][1]
        return None


def estimate_drought_factor(region_id: str, rainfall_24h: float) -> float:
    """
    Estimate drought factor from regional baseline adjusted by recent rainfall.
    Note: proper KBDI requires months of rainfall history — this is an approximation.
    """
    base = REGION_DROUGHT_DEFAULTS.get(region_id.upper(), 5.0)
    # Each 5mm of recent rain lowers drought factor by ~0.5, capped at ±2
    adjustment = min(2.0, rainfall_24h / 5.0 * 0.5)
    return round(max(0.0, min(10.0, base - adjustment)), 1)
