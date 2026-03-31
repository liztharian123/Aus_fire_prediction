import json
import os
from typing import List, Optional
from fastapi import APIRouter, Query
from app.models.schemas import HotspotRecord

router = APIRouter(tags=["history"])

HOTSPOTS_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "historical_hotspots.json")

_hotspots_cache = None


def _load_hotspots():
    global _hotspots_cache
    if _hotspots_cache is None:
        with open(HOTSPOTS_PATH) as f:
            _hotspots_cache = json.load(f)["hotspots"]
    return _hotspots_cache


@router.get("/hotspots", response_model=List[HotspotRecord])
async def get_hotspots(year: Optional[int] = Query(None, description="Filter by year")):
    """Get historical fire hotspot locations, optionally filtered by year."""
    hotspots = _load_hotspots()
    if year:
        hotspots = [h for h in hotspots if h["year"] == year]
    return hotspots
