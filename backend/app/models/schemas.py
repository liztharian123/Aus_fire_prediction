from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    temperature: float = Field(..., ge=0, le=55, description="Temperature in Celsius")
    humidity: float = Field(..., ge=0, le=100, description="Relative humidity (%)")
    wind_speed: float = Field(..., ge=0, le=150, description="Wind speed (km/h)")
    rainfall_7day: float = Field(..., ge=0, le=300, description="7-day rainfall total (mm)")
    drought_factor: float = Field(..., ge=0, le=10, description="Drought factor (0=no drought, 10=extreme)")
    vegetation_index: float = Field(..., ge=0, le=1, description="Vegetation index / NDVI proxy (0-1)")
    season: str = Field(..., description="Season: summer | autumn | winter | spring")
    region: str = Field(..., description="Australian state/territory code")

    model_config = {
        "json_schema_extra": {
            "example": {
                "temperature": 38.0,
                "humidity": 22.0,
                "wind_speed": 45.0,
                "rainfall_7day": 2.0,
                "drought_factor": 7.5,
                "vegetation_index": 0.3,
                "season": "summer",
                "region": "NSW",
            }
        }
    }


class PredictionResponse(BaseModel):
    risk_level: str
    risk_probability: Dict[str, float]
    ffdi_score: float
    danger_rating: str
    recommendations: List[str]
    confidence: float


class RegionSummary(BaseModel):
    region_id: str
    name: str
    risk_level: str
    ffdi_score: float
    center_lat: float
    center_lng: float
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    wind_speed: Optional[float] = None
    weather_source: str = "default"
    station_name: Optional[str] = None
    last_updated: Optional[str] = None


class RegionPrediction(BaseModel):
    region_id: str
    name: str
    risk_level: str
    ffdi_score: float
    danger_rating: str
    confidence: float
    risk_probability: Dict[str, float]


class AustraliaPredictionResponse(BaseModel):
    overall_risk_level: str
    regions: List[RegionPrediction]


class HotspotRecord(BaseModel):
    id: str
    lat: float
    lng: float
    year: int
    name: str
    area_ha: int
    severity: str
    region: str
