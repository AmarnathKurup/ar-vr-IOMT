from flask import Flask, jsonify
from influxdb_client import InfluxDBClient

app = Flask(__name__)

# -----------------------------------
# CONFIGURATION (Matching your setup)
# -----------------------------------
INFLUX_URL = "http://localhost:8086"
INFLUX_TOKEN = "6t37-riKir88GhjG926JkCBWc2bo3UW-usiyA2TaNyU29FFSEDWvuvyPK3sIJtaUc1oE_EmcWmJhSERu_vcjwg=="
INFLUX_ORG = "DUK"
INFLUX_BUCKET = "HEALTH_MONITOR"

client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
query_api = client.query_api()

@app.route('/')
def home():
    return jsonify({
        "status": "AI Data Service Online",
        "endpoint": "/api/ai/input",
        "description": "Returns structured time-series data for AI model consumption"
    })

@app.route('/api/ai/input')
def get_ai_input():
    """
    Fetches the last 30 seconds of health data.
    This provides a 'window' of data for the AI to detect trends or anomalies.
    """
    query = f'''
    from(bucket: "{INFLUX_BUCKET}")
      |> range(start: -30s)
      |> filter(fn: (r) => r._measurement == "health_metrics")
      |> pivot(rowKey:["_time"], columnKey: ["_field"], valueColumn: "_value")
      |> sort(columns: ["_time"], desc: false)
    '''
    
    try:
        tables = query_api.query(org=INFLUX_ORG, query=query)
        dataset = []
        
        for table in tables:
            for record in table.records:
                dataset.append({
                    "hr": record.values.get("heart_rate"),
                    "spo2": record.values.get("spo2"),
                    "temp": record.values.get("temperature")
                })
        
        # We return a structured object that the AI model can directly convert to a DataFrame or Array
        return jsonify({
            "count": len(dataset),
            "window_seconds": 30,
            "features": ["heart_rate", "spo2", "temperature"],
            "data": dataset,
            "ready_for_prediction": len(dataset) > 5  # Ensure we have enough data points
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    print("=" * 50)
    print(" AI Data Service is starting on port 5001...")
    print("   Endpoint: http://localhost:5001/api/ai/input")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5001, debug=False)
