# api.py
# ---------------------------------------------------------
# AI Prediction API
#
# Run:
#     uvicorn api:app --host 0.0.0.0 --port 8000
#
# Test:
#     http://127.0.0.1:8000/
#     http://127.0.0.1:8000/api/v1/ml/latest
# ---------------------------------------------------------

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

RESULT_FILE = Path("latest_result.json")

app = FastAPI(
    title="AI Prediction API",
    version="1.0.0",
    description="API for serving the latest AI health prediction."
)

# ---------------------------------------------------------
# CORS
# ---------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------
# Health Check
# ---------------------------------------------------------

@app.get("/")
def home():
    return {
        "status": "AI Prediction API Running",
        "version": "1.0",
        "available_endpoints": [
            "/api/v1/ml/latest"
        ]
    }

# ---------------------------------------------------------
# Latest ML Prediction
# ---------------------------------------------------------

@app.get("/api/v1/ml/latest")
def get_latest_prediction():

    if not RESULT_FILE.exists():
        raise HTTPException(
            status_code=503,
            detail="Prediction not available. Run predict.py first."
        )

    try:

        with open(RESULT_FILE, "r") as f:
            prediction = json.load(f)

        return prediction

    except json.JSONDecodeError:

        raise HTTPException(
            status_code=500,
            detail="Prediction file is currently being updated. Please retry."
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

# ---------------------------------------------------------
# Run
# ---------------------------------------------------------
#
# uvicorn api:app --host 0.0.0.0 --port 8000
#
# Open:
#
# http://127.0.0.1:8000/
#
# http://127.0.0.1:8000/api/v1/ml/latest
#