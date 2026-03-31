from fastapi import APIRouter, HTTPException
from app.services.bom_service import fetch_bom_observation, estimate_drought_factor, REGION_STATIONS

router = APIRouter(tags=["weather"])


@router.get("/weather/{region_id}")
async def get_live_weather(region_id: str):
    """Return live BOM weather observation for a region, suitable for pre-filling the prediction form."""
    rid = region_id.upper()
    if rid not in REGION_STATIONS:
        raise HTTPException(status_code=404, detail=f"Region '{region_id}' not found")

    obs = await fetch_bom_observation(rid)
    if not obs:
        raise HTTPException(status_code=503, detail="BOM data temporarily unavailable")

    df = estimate_drought_factor(rid, obs["rainfall_24h"])
    return {
        "region_id": rid,
        "temperature": obs["temperature"],
        "humidity": obs["humidity"],
        "wind_speed": obs["wind_speed"],
        "rainfall_24h": obs["rainfall_24h"],
        "drought_factor": df,
        "station_name": obs["station_name"],
        "last_updated": obs["last_updated"],
        "weather_source": obs["weather_source"],
    }
