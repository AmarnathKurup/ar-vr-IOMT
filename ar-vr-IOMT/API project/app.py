from flask import Flask, request, jsonify, send_file
import datetime, json, csv
from flask_cors import CORS

app = Flask(__name__)
CORS(app)
publisher_running = True

@app.route('/api/v1/publisher/start', methods=['POST'])
def start_publisher():
    global publisher_running

    publisher_running = True

    return jsonify({
        "status": "running",
        "message": "Publisher Started"
    })

@app.route('/api/v1/publisher/stop', methods=['POST'])
def stop_publisher():
    global publisher_running

    publisher_running = False

    return jsonify({
        "status": "stopped",
        "message": "Publisher Stopped"
    })

@app.route('/api/v1/publisher/status', methods=['GET'])
def publisher_status():

    return jsonify({
        "status": "running" if publisher_running else "stopped"
    })

# ===============================
# EXPORT COMBINED DATA (IMPORTANT)
# ===============================

#JSON Export

@app.route('/api/v1/export/combined/json', methods=['GET'])
def export_combined_json():
    if not combined_store:
        return jsonify({"error": "No data"}), 400

    with open("combined_data.json", "w") as f:
        json.dump(combined_store, f, indent=4)

    return send_file("combined_data.json", as_attachment=True)


@app.route('/api/v1/export/max30100/json', methods=['GET'])
def export_max30100_json():
    if not max30100_store:
        return jsonify({"error": "No data"}), 400

    with open("max30100_data.json", "w") as f:
        json.dump(max30100_store, f, indent=4)

    return send_file("max30100_data.json", as_attachment=True)

@app.route('/api/v1/export/temp/json', methods=['GET'])
def export_temp_json():
    if not temp_store:
        return jsonify({"error": "No data"}), 400

    with open("temp_data.json", "w") as f:
        json.dump(temp_store, f, indent=4)

    return send_file("temp_data.json", as_attachment=True)


# CSV Export

@app.route('/api/v1/export/combined/csv', methods=['GET'])
def export_combined_csv():
    if not combined_store:
        return jsonify({"error": "No data"}), 400

    keys = combined_store[0].keys()

    with open("combined_data.csv", "w", newline='') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(combined_store)

    return send_file("combined_data.csv", as_attachment=True)


@app.route('/api/v1/export/temp/csv', methods=['GET'])
def export_temp_csv():
    if not temp_store:
        return jsonify({"error": "No data"}), 400

    keys = temp_store[0].keys()

    with open("temp_data.csv", "w", newline='') as f:
        writer = csv.DictWriter(f, fieldnames=keys) 
        writer.writeheader()
        writer.writerows(temp_store)

    return send_file("temp_data.csv", as_attachment=True)

@app.route('/api/v1/export/max30100/csv', methods=['GET'])
def export_max30100_csv():
    if not max30100_store:
        return jsonify({"error": "No data"}), 400

    keys = max30100_store[0].keys()

    with open("max30100_data.csv", "w", newline='') as f:
        writer = csv.DictWriter(f, fieldnames=keys) 
        writer.writeheader()
        writer.writerows(max30100_store)

    return send_file("max30100_data.csv", as_attachment=True)

# ===============================
# 3. TEMPERATURE API
# ===============================
temp_store = []

@app.route('/api/v1/temp', methods=['POST'])
def publish_temp():
    if not publisher_running:
        return jsonify({
            "message": "Publisher is paused"
        }), 403
    
    data = request.json
    data["timestamp"] = datetime.datetime.now().isoformat()
    temp_store.append(data)

    return jsonify({
        "message": "Temperature stored",
        "count": len(temp_store)
    })

@app.route('/api/v1/temp/latest', methods=['GET'])
def get_latest_temp():
    return jsonify(temp_store[-1] if temp_store else {})

@app.route('/api/v1/temp/all', methods=['GET'])
def get_all_temp():
    return jsonify(temp_store)

# ===============================
# 4. MAX30100 API (HR + SpO2)
# ===============================
max30100_store = []

@app.route('/api/v1/max30100', methods=['POST'])
def publish_max30100():
    if not publisher_running:
        return jsonify({
            "message": "Publisher is paused"
        }), 403

    data = request.json
    data["timestamp"] = datetime.datetime.now().isoformat()
    max30100_store.append(data)

    return jsonify({
        "message": "max30100 data stored",
        "count": len(max30100_store)
    })

@app.route('/api/v1/max30100/latest', methods=['GET'])
def get_latest_max30100():
    return jsonify(max30100_store[-1] if max30100_store else {})

@app.route('/api/v1/max30100/all', methods=['GET'])
def get_all_max30100():
    return jsonify(max30100_store)

# ===============================
# 5. COMBINED API
# ===============================
combined_store = []

@app.route('/api/v1/combined', methods=['POST'])
def receive_combined():
    if not publisher_running:
        return jsonify({
            "message": "Publisher is paused"
        }), 403
    
    data = request.json
    combined_store.append(data)

    return jsonify({
        "message": "Combined data stored",
        "count": len(combined_store)
    })

@app.route('/api/v1/combined/latest', methods=['GET'])
def get_latest_combined():
    return jsonify(combined_store[-1] if combined_store else {})

@app.route('/api/v1/combined/all', methods=['GET'])
def get_all_combined():
    return jsonify(combined_store)

# ===============================
# 6. OPTIONAL: HEALTH CHECK
# ===============================
@app.route('/')
def home():
    return jsonify({
        "status": "API Running",
        "endpoints Post requests": [
            "/api/v1/max30100",
            "/api/v1/temp",
            "/api/v1/combined",
            "/api/v1/publisher/start",
            "/api/v1/publisher/stop"
        ],
        "endpoints Get requests": [
            "/api/v1/max30100/latest",
            "/api/v1/temp/latest",
            "/api/v1/combined/latest",
            "/api/v1/max30100/all",
            "/api/v1/temp/all",
            "/api/v1/combined/all"
        ],
    })

# ===============================
# RUN SERVER
# ===============================
if __name__ == "__main__":
    app.run(debug=True , host='0.0.0.0' , port=5000)