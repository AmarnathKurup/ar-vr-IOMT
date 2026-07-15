# AR-VR Enabled Smart IoMT Healthcare Monitoring and Emergency Response System

## Overview

This project is an AI-powered Internet of Medical Things (IoMT) healthcare monitoring system integrated with Augmented Reality (AR) and Virtual Reality (VR). The system simulates patient vital signs, predicts patient health conditions using a Deep Learning model (LSTM Autoencoder), stores the prediction results, and exposes REST APIs that can be consumed by the VR application.

## Project Structure

```
AR-VR-IOMT-MAIN/
│────AR-VR-IOMT
      ├── API Project/          # Backend Flask REST API
      ├── Simulator/            # Sensor Simulator & Frontend
├── AI ML IOMT/           # Machine Learning Module
├── ARVR_Healthcare_Backend/  
├── XR_IOMT/                   # Unity VR Project (Future Integration)
└── requirements.txt
```

---

# Features

- IoMT Sensor Data Simulation
- Temperature, Heart Rate and SpO₂ Monitoring
- REST API for Sensor Data
- LSTM Autoencoder-based Health Prediction
- Patient Condition Prediction
- Predicted Severity Level
- Confidence Score
- JSON API for VR Integration
- Publisher Start/Stop Control
- Data Export (CSV & JSON)

---

# Prerequisites

- Python 3.10+
- Virtual Environment (Recommended)
- Git

---

# Installation

Clone the repository

```bash
git clone <repository-url>
cd AR-VR-IOMT-MAIN
```

Create a virtual environment

```bash
python -m venv arvrenv
```

Activate the environment

### Windows

```bash
arvrenv\Scripts\activate
```

### Linux / macOS

```bash
source arvrenv/bin/activate
```

Install all required libraries

```bash
pip install -r requirements.txt
```

---

# Running the Project

The project consists of three independent modules.

---

## 1. Backend API

Open a terminal.

Navigate to the API folder.

```bash
cd ar-vr-iomt
cd API project
```

Run

```bash
python app.py
```

Backend runs on

```
http://127.0.0.1:5000
```

Available APIs include

```
/api/v1/temp/latest
/api/v1/max30100/latest
/api/v1/combined/latest
/api/v1/publisher/start
/api/v1/publisher/stop
```

---

## 2. Sensor Simulator (Frontend)

Open another terminal.

Navigate to the Simulator folder.

```bash
cd.. #go back to the ar-vr-iomt folder then below command
cd Simulator
```

Run

```bash
python app.py
```

Simulator runs on

```
http://127.0.0.1:5050
```

Open the above URL in your browser.

### Important

- Select **Combined Sensor**.
- Click **Start**.
- Sensor data will begin flowing to the Backend API.

---

## 3. AI/ML Prediction Module

Open another terminal.

Navigate to

```bash
cd "AI ML IOMT"
```

Run

```bash
python predict.py
```

The model continuously reads the latest sensor data from

```
http://127.0.0.1:5000/api/v1/combined/latest
```

The LSTM Autoencoder collects **10 consecutive sensor readings**, predicts the patient's condition, and stores the latest prediction in

```
latest_result.json
```

---

## 4. ML Prediction API

Open another terminal.

Navigate to

```bash
cd "AI ML IOMT"
```

Run

```bash
uvicorn api:app --host 0.0.0.0 --port 8000
```

Open

```
http://127.0.0.1:8000/predict
```

This API returns the latest prediction in JSON format.

The endpoint can be consumed directly by the VR application.

---

# ML Prediction Output

The prediction API returns

- Heart Rate
- SpO₂
- Temperature
- Patient Condition
- Predicted Severity Level
- Confidence Score
- Anomaly Score
- Threshold
- Severity Ratio
- Explanation
- Timestamp

---

# Workflow

```
Simulator
      │
      ▼
Backend API
      │
      ▼
LSTM Autoencoder
      │
      ▼
latest_result.json
      │
      ▼
Prediction API
      │
      ▼
Unity VR
```

---

# Technologies Used

- Python
- Flask
- FastAPI
- PyTorch
- NumPy
- Scikit-Learn
- Joblib
- Requests
- HTML
- JavaScript
- Unity (VR)

---

# Future Improvements

- Sliding Window Prediction
- Voice Command Integration
- Hand Gesture Recognition
- Unity VR Integration
- InfluxDB Integration
- Real-Time Patient Monitoring Dashboard

---

# Authors
AMARNATH KURUP . S
Digital University of Kerala

M.Sc. Computer Science (Artificial Intelligence)

Mini Project – AR/VR Enabled Smart IoMT Healthcare Monitoring and Emergency Response System
