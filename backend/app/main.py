from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models.predictor import predictor
from app.routers import prediction, regions, history, weather


@asynccontextmanager
async def lifespan(app: FastAPI):
    predictor.load_model()
    yield


app = FastAPI(
    title="Australian Forest Fire Risk Prediction API",
    description="Predicts fire risk level using the McArthur FFDI and ML model trained on Australian climate data.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(prediction.router, prefix="/api/v1")
app.include_router(regions.router, prefix="/api/v1")
app.include_router(history.router, prefix="/api/v1")
app.include_router(weather.router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "model_loaded": predictor._loaded}
