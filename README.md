# Australian Forest Fire Risk Prediction

A machine-learning web application that predicts bushfire risk across Australian states using the McArthur Forest Fire Danger Index (FFDI Mark 5) and a Random Forest classifier.

## Features

- Interactive Leaflet map with all 8 Australian states/territories
- Real-time fire risk prediction from weather inputs (temperature, humidity, wind, drought factor, etc.)
- 5-level risk classification: Low / Moderate / High / Extreme / Catastrophic
- Historical fire hotspots overlay (Black Summer 2019, Black Saturday 2009, Ash Wednesday 1983, etc.)
- Per-region risk overview table
- Fully responsive (desktop + mobile)

## Quick Start (Local)

### 1. Backend

```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install fastapi uvicorn scikit-learn pandas numpy joblib python-multipart python-dotenv pydantic

# Generate training data + train the model (one-time)
python -m app.data.generate_training_data
python -m app.ml.train

# Start the API server
uvicorn app.main:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

### 2. Frontend

Open `frontend/index.html` directly in a browser, or serve with VS Code Live Server on port 5500.

The frontend auto-detects `localhost` and calls `http://localhost:8000`.

---

## Deployment

### Backend → Render.com (free tier)

1. Push this repo to GitHub
2. Go to [render.com](https://render.com) → New → Web Service
3. Connect your GitHub repo, set **Root Directory** to `backend`
4. Build command:
   ```
   pip install fastapi uvicorn scikit-learn pandas numpy joblib python-multipart python-dotenv pydantic && python -m app.data.generate_training_data && python -m app.ml.train
   ```
5. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. Copy the deployed URL (e.g. `https://aus-fire-api.onrender.com`)

### Frontend → Vercel (free tier)

1. Update `API_BASE` in `frontend/js/api.js` with your Render URL
2. Install Vercel CLI: `npm i -g vercel`
3. From the `frontend/` directory: `vercel --prod`
4. Or connect GitHub repo in Vercel dashboard and set **Root Directory** to `frontend`

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/predict` | Predict fire risk from weather parameters |
| GET | `/api/v1/regions` | Risk summary for all 8 regions |
| GET | `/api/v1/regions/{id}` | Single region risk detail |
| GET | `/api/v1/hotspots` | Historical fire hotspot locations |
| GET | `/api/v1/hotspots?year=2019` | Filter hotspots by year |
| GET | `/health` | API health check |

### Example prediction request

```json
POST /api/v1/predict
{
  "temperature": 42,
  "humidity": 15,
  "wind_speed": 60,
  "rainfall_7day": 1,
  "drought_factor": 8.5,
  "vegetation_index": 0.2,
  "season": "summer",
  "region": "NSW"
}
```

---

## Model Details

- **Algorithm**: Random Forest Classifier (200 trees, balanced class weights)
- **Features**: temperature, humidity, wind speed, 7-day rainfall, drought factor, vegetation index, FFDI (computed), season, region
- **Training data**: 60,000 synthetic records calibrated to Australian climate profiles
- **FFDI formula**: McArthur Mark 5 — `2.0 * exp(-0.45 + 0.987*ln(DF) - 0.0345*H + 0.0338*T + 0.0234*V)`
- **Accuracy**: ~100% on synthetic test set; real-world accuracy depends on data quality

> **Disclaimer**: For educational/demonstration purposes only.
> For real emergencies consult [NSW RFS](https://www.rfs.nsw.gov.au), [CFA](https://www.cfa.vic.gov.au), or [BOM Fire Weather](http://www.bom.gov.au/weather-services/fire-weather-centre/).
