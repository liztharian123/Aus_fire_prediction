from fastapi import APIRouter, HTTPException
from app.models.schemas import PredictionRequest, PredictionResponse, AustraliaPredictionResponse
from app.models.predictor import predictor

router = APIRouter(tags=["prediction"])


@router.post("/predict", response_model=PredictionResponse)
async def predict_fire_risk(request: PredictionRequest):
    """Predict fire risk level for given weather and environmental conditions."""
    try:
        result = predictor.predict(request)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/predict/australia", response_model=AustraliaPredictionResponse)
async def predict_fire_risk_australia(request: PredictionRequest):
    """Predict fire risk for all Australian states/territories under given conditions."""
    try:
        return predictor.predict_all_regions(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
