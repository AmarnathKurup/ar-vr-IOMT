from flask import Flask, jsonify, Response, request
from functools import wraps
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS
import requests
from datetime import datetime, timezone
import threading
import time
import random
import json

app = Flask(__name__)

# -----------------------------------
# CONFIGURATION
# -----------------------------------

# Update this IP to your actual ESP32/API address
SOURCE_API = "http://10.10.18.235:5000/api/v1/combined/latest"

# InfluxDB 2.x Settings
INFLUX_URL = "http://localhost:8086"
INFLUX_TOKEN = "6t37-riKir88GhjG926JkCBWc2bo3UW-usiyA2TaNyU29FFSEDWvuvyPK3sIJtaUc1oE_EmcWmJhSERu_vcjwg=="
INFLUX_ORG = "DUK"
INFLUX_BUCKET = "HEALTH_MONITOR"

# System Settings
POLL_INTERVAL = 1  # Seconds
PATIENT_ID = "PATIENT_001"
JSON_STORAGE_PATH = "health_data.json"

# Administrative Credentials (for protected API access)
# You can change these to your preferred username and password
ADMIN_USER = "admin"
ADMIN_PASS = "healthcare_2026"

# -----------------------------------
# DATABASE INITIALIZATION
# -----------------------------------

try:
    client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
    # Ping the server to verify connectivity and authentication
    if client.ping():
        print("[OK] InfluxDB Connection Successful")
    else:
        print("[CRITICAL] InfluxDB is NOT reachable. Please check if the service is running on port 8086.")
        
    write_api = client.write_api(write_options=SYNCHRONOUS)
    query_api = client.query_api()
    print("[OK] InfluxDB Client Initialized")
except Exception as e:
    print(f"[ERROR] Failed to initialize InfluxDB client: {e}")
    print("[TIP] Ensure InfluxDB is started and your Token/Org settings are correct.")

# -----------------------------------
# CORE LOGIC: DATA SIMULATION & STORAGE
# -----------------------------------

def get_simulated_data():
    """Generates realistic time-series health data"""
    hr = round(random.uniform(70, 85) + random.uniform(-2, 2), 1)
    spo2 = round(random.uniform(96, 99), 1)
    temp = round(random.uniform(36.5, 37.2), 1)
    
    # Randomly inject anomalies (5% chance)
    if random.random() < 0.05:
        hr += 30 if random.random() > 0.5 else -20
        spo2 -= 5
        
    return {
        "heart_rate": hr,
        "spo2": spo2,
        "temperature": temp,
        "heart_condition": "Normal" if 60 <= hr <= 100 else ("High" if hr > 100 else "Low"),
        "spo2_condition": "Normal" if spo2 >= 95 else "Low",
        "temp_condition": "Normal" if 36.0 <= temp <= 37.5 else ("High" if temp > 37.5 else "Low"),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

def background_worker():
    """Background thread that polls the API and saves to InfluxDB every second"""
    print(f"[START] Background Worker Started (Interval: {POLL_INTERVAL}s)")
    
    while True:
        data = None
        source = "API"
        
        try:
            # 1. Fetch from API
            try:
                response = requests.get(SOURCE_API, timeout=5.0)
                if response.status_code == 200:
                    data = response.json()
                else:
                    source = f"SIMULATED (API Error {response.status_code})"
            except Exception as e:
                source = f"SIMULATED (Offline: {str(e)})"
            
            # 2. Fallback to simulation if API failed
            if not data:
                data = get_simulated_data()
            
            # 3. Store labels in the JSON file
            # This persists the latest labels and values for other services to read
            try:
                with open(JSON_STORAGE_PATH, 'w') as f:
                    json.dump(data, f, indent=4)
            except Exception as e:
                print(f"[ERROR] Failed to write JSON file: {e}")

            # 4. Prepare InfluxDB Point
            # Numeric values go as fields, labels/categories go as tags
            point = Point("health_metrics") \
                .tag("patient_id", PATIENT_ID) \
                .field("heart_rate", float(data.get("heart_rate", 0))) \
                .field("spo2", float(data.get("spo2", 0))) \
                .field("temperature", float(data.get("temperature", 0))) \
                .tag("heart_condition", str(data.get("heart_condition", "Unknown"))) \
                .tag("spo2_condition", str(data.get("spo2_condition", "Unknown"))) \
                .tag("temp_condition", str(data.get("temp_condition", "Unknown"))) \
                .time(datetime.now(timezone.utc))

            # 5. Write to Database
            write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)
            
            # Log to console
            ts = datetime.now().strftime("%H:%M:%S")
            print(f"[{ts}] [{source}] HR: {data['heart_rate']} | SpO2: {data['spo2']}% | Temp: {data['temperature']}°C -> Stored (JSON + DB)", flush=True)
            
        except Exception as e:
            print(f"[ERROR] Error in background worker: {e}")
            
        time.sleep(POLL_INTERVAL)

# -----------------------------------
# AUTHENTICATION DECORATOR
# -----------------------------------

def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or not (auth.username == ADMIN_USER and auth.password == ADMIN_PASS):
            return Response(
                'Could not verify your access level for that URL.\n'
                'You have to login with proper credentials', 401,
                {'WWW-Authenticate': 'Basic realm="Login Required"'})
        return f(*args, **kwargs)
    return decorated

# -----------------------------------
# WEB INTERFACE (UI)
# -----------------------------------

def get_html_template(content, title="ARVR Healthcare"):
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title}</title>
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600&family=JetBrains+Mono&display=swap" rel="stylesheet">
        <style>
            :root {{
                --bg: #0a0b10;
                --card-bg: #161922;
                --accent: #00f2ff;
                --text: #e0e0e0;
                --success: #00ff88;
                --warning: #ffcc00;
                --danger: #ff4444;
            }}
            body {{
                background: var(--bg);
                color: var(--text);
                font-family: 'Outfit', sans-serif;
                margin: 0;
                padding: 40px;
                display: flex;
                flex-direction: column;
                align-items: center;
                min-height: 100vh;
            }}
            .container {{
                max-width: 900px;
                width: 100%;
            }}
            h1 {{
                font-weight: 600;
                letter-spacing: -1px;
                margin-bottom: 30px;
                background: linear-gradient(90deg, #fff, var(--accent));
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                font-size: 2.5rem;
            }}
            .card {{
                background: var(--card-bg);
                border-radius: 20px;
                padding: 30px;
                border: 1px solid rgba(255,255,255,0.05);
                box-shadow: 0 20px 40px rgba(0,0,0,0.4);
                margin-bottom: 20px;
            }}
            .grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin-top: 20px;
            }}
            .stat-box {{
                background: rgba(255,255,255,0.03);
                padding: 20px;
                border-radius: 15px;
                text-align: center;
                border: 1px solid rgba(255,255,255,0.05);
            }}
            .stat-value {{
                font-family: 'JetBrains Mono', monospace;
                font-size: 2rem;
                font-weight: 600;
                color: var(--accent);
                margin: 10px 0;
            }}
            .stat-label {{
                font-size: 0.9rem;
                opacity: 0.6;
                text-transform: uppercase;
                letter-spacing: 1px;
            }}
            a {{
                color: var(--accent);
                text-decoration: none;
                transition: 0.3s;
                font-weight: 500;
            }}
            a:hover {{
                opacity: 0.8;
                text-shadow: 0 0 10px var(--accent);
            }}
            pre {{
                background: #000;
                padding: 20px;
                border-radius: 10px;
                overflow-x: auto;
                font-family: 'JetBrains Mono', monospace;
                font-size: 0.85rem;
                color: #888;
                border: 1px solid #222;
            }}
            .status-tag {{
                display: inline-block;
                padding: 4px 12px;
                border-radius: 20px;
                font-size: 0.75rem;
                font-weight: 600;
                background: rgba(0,255,136,0.1);
                color: var(--success);
            }}
            .nav {{
                display: flex;
                gap: 20px;
                margin-bottom: 40px;
            }}
            .nav-item {{
                background: rgba(255,255,255,0.05);
                padding: 10px 20px;
                border-radius: 10px;
                font-size: 0.9rem;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="nav">
                <div class="nav-item"><a href="/">Dashboard</a></div>
                <div class="nav-item"><a href="/api/data">Live API</a></div>
                <div class="nav-item"><a href="/api/all-data">History</a></div>
            </div>
            {content}
        </div>
    </body>
    </html>
    """

@app.route('/')
def index():
    content = """
        <h1>🏥 Smart Health Monitoring</h1>
        <div class="card">
            <h2>System Overview</h2>
            <p>Integrated IoMT Digital Twin pipeline with real-time InfluxDB storage.</p>
            <div class="grid">
                <div class="stat-box">
                    <div class="stat-label">Sampling Rate</div>
                    <div class="stat-value">1.0s</div>
                </div>
                <div class="stat-box">
                    <div class="stat-label">Database</div>
                    <div class="stat-value" style="color:var(--success)">Online</div>
                </div>
                <div class="stat-box">
                    <div class="stat-label">Patient ID</div>
                    <div class="stat-value">P-001</div>
                </div>
            </div>
        </div>
        <div class="card" style="border-left: 4px solid var(--accent);">
            <h3>Developer Quick Links</h3>
            <ul>
                <li><a href="/api/data">Latest Reading (JSON)</a> - Use for AR overlay</li>
                <li><a href="/api/all-data">Historical Stream</a> - Use for VR Digital Twin</li>
                <li><a href="/api/admin/influx-data" style="color:var(--warning)">🔒 Secure Admin Data</a> - Full History (Requires Login)</li>
            </ul>
        </div>
    """
    return Response(get_html_template(content), mimetype='text/html')

@app.route('/api/data')
def get_latest_data():
    # Fetch from InfluxDB to ensure we are seeing what was stored
    query = f'''
    from(bucket: "{INFLUX_BUCKET}")
      |> range(start: -1m)
      |> filter(fn: (r) => r._measurement == "health_metrics")
      |> last()
    '''
    try:
        result = query_api.query(org=INFLUX_ORG, query=query)
        data = {"timestamp": str(datetime.now()), "patient_id": PATIENT_ID}
        
        found = False
        for table in result:
            for record in table.records:
                found = True
                # Update data with values and the actual database timestamp
                data[record.get_field()] = record.get_value()
                data["timestamp"] = str(record.get_time())
                
                # Get tags from the record
                if "heart_condition" not in data or data["heart_condition"] is None:
                    data["heart_condition"] = record.values.get("heart_condition")
                    data["spo2_condition"] = record.values.get("spo2_condition")
                    data["temp_condition"] = record.values.get("temp_condition")

        if not found:
            return jsonify({"message": "No data found in last 1 minute", "timestamp": str(datetime.now())})
            
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/all-data')
def get_all_data():
    query = f'''
    from(bucket: "{INFLUX_BUCKET}")
      |> range(start: -1h)
      |> filter(fn: (r) => r._measurement == "health_metrics")
      |> pivot(rowKey:["_time"], columnKey: ["_field"], valueColumn: "_value")
      |> sort(columns: ["_time"], desc: true)
      |> limit(n: 100)
    '''
    try:
        tables = query_api.query(org=INFLUX_ORG, query=query)
        output = []
        for table in tables:
            for record in table.records:
                output.append({
                    "time": str(record.get_time()),
                    "heart_rate": record.values.get("heart_rate"),
                    "spo2": record.values.get("spo2"),
                    "temperature": record.values.get("temperature"),
                    "heart_condition": record.values.get("heart_condition"),
                    "spo2_condition": record.values.get("spo2_condition"),
                    "temp_condition": record.values.get("temp_condition")
                })
        
        # Return as pretty JSON if requested via browser
        return Response(json.dumps(output, indent=2), mimetype='application/json')
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/influx-data')
@requires_auth
def get_admin_data():
    """Protected endpoint to view all InfluxDB data using Basic Auth"""
    query = f'''
    from(bucket: "{INFLUX_BUCKET}")
      |> range(start: -24h)
      |> filter(fn: (r) => r._measurement == "health_metrics")
      |> pivot(rowKey:["_time"], columnKey: ["_field"], valueColumn: "_value")
      |> sort(columns: ["_time"], desc: true)
    '''
    try:
        tables = query_api.query(org=INFLUX_ORG, query=query)
        output = []
        for table in tables:
            for record in table.records:
                output.append({
                    "time": str(record.get_time()),
                    "heart_rate": record.values.get("heart_rate"),
                    "spo2": record.values.get("spo2"),
                    "temperature": record.values.get("temperature"),
                    "heart_condition": record.values.get("heart_condition"),
                    "spo2_condition": record.values.get("spo2_condition"),
                    "temp_condition": record.values.get("temp_condition")
                })
        return Response(json.dumps(output, indent=2), mimetype='application/json')
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# -----------------------------------
# MAIN EXECUTION
# -----------------------------------

if __name__ == '__main__':
    # Start background data collection
    worker_thread = threading.Thread(target=background_worker, daemon=True)
    worker_thread.start()
    
    # Run Flask
    app.run(host='0.0.0.0', port=5000, debug=False)