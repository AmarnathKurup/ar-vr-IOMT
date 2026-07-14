# AR/VR-Enabled Smart Healthcare Monitoring Backend

A robust, high-performance backend system designed for real-time IoMT (Internet of Medical Things) sensor data monitoring, historical analysis, and AR/VR integration.

## Overview
This project serves as the central data hub for a smart healthcare ecosystem. it features a dual-ingestion pipeline that polls real-time sensor data from IoMT devices (like ESP32) while maintaining a high-fidelity simulation fallback to ensure 100% uptime for testing and development.

### Key Features
- **Real-Time Data Ingestion**: Background worker polling at 1Hz (1 reading per second).
- **Time-Series Storage**: Powered by **InfluxDB 2.x** for efficient handling of high-frequency health metrics.
- **Dual-Mode Operation**: Automatic fallback to simulated data if the hardware sensor API is unreachable.
- **Web Dashboard**: Modern, glassmorphic UI for real-time system monitoring.
- **AI-Ready Endpoints**: Specialized data windowing for machine learning and anomaly detection.
- **AR/VR Integration**: Low-latency JSON endpoints and local metadata caching for seamless Digital Twin synchronization.

---

## Tech Stack
- **Backend**: Python, Flask
- **Database**: InfluxDB 2.x (Time-Series)
- **Data Format**: JSON (Metadata & Real-time cache)
- **Concurrency**: Python Threading (Background Workers)
- **UI**: HTML5, Vanilla CSS (Modern Aesthetics)

---

## Project Structure
```text
ARVR_Healthcare_Backend/
├── app.py                # Main Flask server & background data worker
├── ai_service.py         # Dedicated service for AI model data consumption
├── health_data.json      # Local metadata & latest reading cache
├── .venv/                # Python virtual environment
└── README.md             # Project documentation
```

---

## Setup & Installation

### 1. Prerequisites
- Python 3.8+
- InfluxDB 2.x installed and running locally.

### 2. Database Configuration
1. Start your InfluxDB server.
2. Create an Organization (e.g., `DUK`) and a Bucket named `HEALTH_MONITOR`.
3. Generate an API Token and update the `INFLUX_TOKEN` in `app.py`.

### 3. Installation
```bash
# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install flask influxdb-client requests
```

### 4. Running the Application
```bash
python app.py
```
The server will start on `http://localhost:5000`.

---

## API Documentation

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/` | GET | Main System Dashboard (Web UI) |
| `/api/data` | GET | Returns the latest single reading for AR overlay |
| `/api/all-data` | GET | Returns historical data stream (last 1 hour) |
| `/api/ai/input` | GET | (Port 5001) Windowed data for AI model consumption |
| `/api/admin/influx-data` | GET | Protected endpoint for full historical audit |

---

## Security
The admin and historical audit endpoints are protected via Basic Authentication. 
- **Username**: `admin`
- **Password**: `healthcare_2026`

---

## Future Roadmap
- **VR Digital Twin**: Integration with Unity/Unreal Engine via WebSocket.
- **AI Diagnostics**: Integration of a LSTM model for predictive heart rate analysis.
- **Multi-Patient Support**: Scalable tagging for hospital-wide deployment.



*Developed for the AR/VR Smart Healthcare Monitoring Research Project.*