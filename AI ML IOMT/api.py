# api.py
# Run: uvicorn api:app --host 0.0.0.0 --port 8000

import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

RESULT_FILE = "latest_result.json"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

@app.get("/predict")
def predict():
    if not Path(RESULT_FILE).exists():
        raise HTTPException(status_code=503, detail="No result yet. Is predict.py running?")
    try:
        with open(RESULT_FILE, "r") as f:
            return json.load(f)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Result file is being written, retry.")

        #uvicorn api:app --host 0.0.0.0 --port 8000
        #http://192.168.1.39:8000/predict
#http://127.0.0.1:8000/predict