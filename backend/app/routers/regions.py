import asyncio
from fastapi import APIRouter
from typing import List
from app.models.schemas import RegionSummary
from app.ml.ffdi import calculate_ffdi, ffdi_to_risk_level
from app.services.bom_service import fetch_bom_observation, estimate_drought_factor

router = APIRouter(tags=["regions"])

REGION_DEFAULTS = {
    "NSW": {"name": "New South Wales",        "lat": -32.0, "lng": 147.0, "temp": 28, "hum": 40, "wind": 20, "df": 5},
    "VIC": {"name": "Victoria",               "lat": -37.0, "lng": 144.0, "temp": 25, "hum": 45, "wind": 22, "df": 4},
    "QLD": {"name": "Queensland",             "lat": -22.0, "lng": 144.0, "temp": 30, "hum": 55, "wind": 16, "df": 4},
    "WA":  {"name": "Western Australia",      "lat": -26.0, "lng": 121.0, "temp": 28, "hum": 35, "wind": 18, "df": 5},
    "SA":  {"name": "South Australia",        "lat": -30.0, "lng": 136.0, "temp": 28, "hum": 38, "wind": 19, "df": 5},
    "TAS": {"name": "Tasmania",               "lat": -42.0, "lng": 146.5, "temp": 18, "hum": 62, "wind": 24, "df": 3},
    "NT":  {"name": "Northern Territory",     "lat": -19.0, "lng": 133.0, "temp": 32, "hum": 48, "wind": 14, "df": 6},
    "ACT": {"name": "Aust. Capital Territory","lat": -35.5, "lng": 149.0, "temp": 22, "hum": 50, "wind": 17, "df": 3},
}


async def build_region_summary(region_id: str) -> RegionSummary:
    info = REGION_DEFAULTS[region_id]
    obs = await fetch_bom_observation(region_id)

    if obs:
        temp = obs["temperature"]
        hum = obs["humidity"]
        wind = obs["wind_speed"]
        df = estimate_drought_factor(region_id, obs["rainfall_24h"])
        source = obs["weather_source"]
        station = obs["station_name"]
        updated = obs["last_updated"]
    else:
        temp = info["temp"]
        hum = info["hum"]
        wind = info["wind"]
        df = info["df"]
        source = "default"
        station = None
        updated = None

    ffdi = calculate_ffdi(temp, hum, wind, df)
    return RegionSummary(
        region_id=region_id,
        name=info["name"],
        risk_level=ffdi_to_risk_level(ffdi),
        ffdi_score=ffdi,
        center_lat=info["lat"],
        center_lng=info["lng"],
        temperature=temp,
        humidity=hum,
        wind_speed=wind,
        weather_source=source,
        station_name=station,
        last_updated=updated,
    )


@router.get("/regions", response_model=List[RegionSummary])
async def get_all_regions():
    """Get current fire risk summary for all Australian regions using live BOM data."""
    tasks = [build_region_summary(rid) for rid in REGION_DEFAULTS]
    return await asyncio.gather(*tasks)


@router.get("/regions/{region_id}", response_model=RegionSummary)
async def get_region(region_id: str):
    """Get fire risk summary for a specific region using live BOM data."""
    rid = region_id.upper()
    if rid not in REGION_DEFAULTS:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Region '{region_id}' not found")
    return await build_region_summary(rid)
