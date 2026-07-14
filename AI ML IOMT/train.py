# train.py
# Trains the LSTM Autoencoder on NORMAL vital sign sequences only.
# Saves: scaler.save, lstm_ae.pth, threshold.npy

import os
import pandas as pd
import numpy as np
import torch
import joblib
from sklearn.preprocessing import MinMaxScaler
from torch.utils.data import DataLoader, TensorDataset
from model import LSTMAE

# ───────────────────────────────────────────────
# CONFIG
# ───────────────────────────────────────────────
CSV_PATH  = "human_vital_signs_dataset_2024.csv"
SEQ_LEN   = 10
EPOCHS    = 50
BATCH_SIZE = 32
LR        = 0.001
HIDDEN    = 64

SAVE_DIR  = "."   # save artifacts in current directory (same place predict.py loads from)

# ───────────────────────────────────────────────
# 1. Load dataset
# ───────────────────────────────────────────────
df = pd.read_csv(CSV_PATH)
print(f"Total records: {len(df)}")

# ───────────────────────────────────────────────
# 2. Filter to NORMAL data only
#    An autoencoder learns what "normal" looks like.
#    Training on anomalies would confuse the threshold.
# ───────────────────────────────────────────────
df_normal = df[df['Risk Category'] == 'Low Risk'].copy()
print(f"Normal (Low Risk) records used for training: {len(df_normal)}")

if len(df_normal) < SEQ_LEN + 1:
    raise ValueError(
        f"Not enough normal records ({len(df_normal)}) to create sequences of length {SEQ_LEN}. "
        "Lower SEQ_LEN or add more Low Risk data."
    )

features = df_normal[['Heart Rate', 'Oxygen Saturation', 'Body Temperature']].values

# ───────────────────────────────────────────────
# 3. Normalize with MinMaxScaler
# ───────────────────────────────────────────────
scaler = MinMaxScaler()
features_scaled = scaler.fit_transform(features)

scaler_path = os.path.join(SAVE_DIR, "scaler.save")
joblib.dump(scaler, scaler_path)
print(f"Scaler saved → {scaler_path}")

# ───────────────────────────────────────────────
# 4. Create sliding-window sequences
# ───────────────────────────────────────────────
def create_sequences(data, seq_len):
    seqs = []
    for i in range(len(data) - seq_len):
        seqs.append(data[i : i + seq_len])
    return np.array(seqs)

X_np = create_sequences(features_scaled, SEQ_LEN)
X    = torch.tensor(X_np, dtype=torch.float32)
print(f"Training sequences shape: {X.shape}")  # (num_seqs, SEQ_LEN, 3)

dataset = TensorDataset(X)
loader  = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=True)

# ───────────────────────────────────────────────
# 5. Build model
# ───────────────────────────────────────────────
model     = LSTMAE(n_features=3, hidden_size=HIDDEN)
criterion = torch.nn.MSELoss()
optimizer = torch.optim.Adam(model.parameters(), lr=LR)

# ───────────────────────────────────────────────
# 6. Train
# ───────────────────────────────────────────────
print("\nTraining started...")
for epoch in range(1, EPOCHS + 1):
    model.train()
    total_loss = 0.0

    for (batch,) in loader:
        optimizer.zero_grad()
        output = model(batch)
        loss   = criterion(output, batch)
        loss.backward()
        optimizer.step()
        total_loss += loss.item()

    avg_loss = total_loss / len(loader)
    if epoch % 10 == 0 or epoch == 1:
        print(f"  Epoch {epoch:3d}/{EPOCHS}  |  Avg Loss: {avg_loss:.6f}")

print("Training complete ✔")

# ───────────────────────────────────────────────
# 7. Compute anomaly threshold
#    Threshold = mean reconstruction error + 3 * std
#    (any error above this is flagged as anomaly)
# ───────────────────────────────────────────────
model.eval()
with torch.no_grad():
    recon  = model(X)
    errors = torch.mean((recon - X) ** 2, dim=(1, 2)).numpy()

threshold = float(errors.mean() + 3 * errors.std())
print(f"\nReconstruction error stats on normal data:")
print(f"  Mean : {errors.mean():.6f}")
print(f"  Std  : {errors.std():.6f}")
print(f"  Threshold (mean + 3σ): {threshold:.6f}")

# ───────────────────────────────────────────────
# 8. Save model + threshold
# ───────────────────────────────────────────────
model_path     = os.path.join(SAVE_DIR, "lstm_ae.pth")
threshold_path = os.path.join(SAVE_DIR, "threshold.npy")

torch.save(model.state_dict(), model_path)
np.save(threshold_path, threshold)

print(f"\nModel saved     → {model_path}")
print(f"Threshold saved → {threshold_path}")
print("\nAll artifacts ready. You can now run predict.py or api.py.")




#xxxxxx







# print("# predict.py
# # Fetches 10 live readings from your friend's sensor API,
# # runs them through the trained LSTM Autoencoder, and prints the result.
# #
# # Run AFTER train.py has produced: scaler.save, lstm_ae.pth, threshold.npy

# import os
# import sys
# import requests
# import numpy as np
# import torch
# import joblib
# import time
# from model import LSTMAE

# # ───────────────────────────────────────────────
# # CONFIG — update IP/port to match your friend's API
# # ───────────────────────────────────────────────
# HR_TEMP_API = "http://192.168.1.39:5000/api/v1/combined/latest" # If your friend has separate endpoints use these instead:
# # HR_SPO2_API = "http://10.144.77.24:5000/api/v1/max30100/latest"
# # TEMP_API    = "http://10.144.77.24:5000/api/v1/temp/latest"

# SEQ_LEN      = 10      # must match what was used in train.py
# POLL_INTERVAL = 1.0    # seconds between readings

# # ───────────────────────────────────────────────
# # Load saved artifacts
# # ───────────────────────────────────────────────
# for fname in ["scaler.save", "lstm_ae.pth", "threshold.npy"]:
#     if not os.path.exists(fname):
#         print(f"❌ Missing file: {fname}  — run train.py first.")
#         sys.exit(1)

# scaler    = joblib.load("scaler.save")
# threshold = float(np.load("threshold.npy"))

# model = LSTMAE(n_features=3, hidden_size=64)
# model.load_state_dict(torch.load("lstm_ae.pth", map_location="cpu"))
# model.eval()

# print(f"Loaded model. Anomaly threshold = {threshold:.6f}")

# # ───────────────────────────────────────────────
# # Fetch one reading from the sensor API
# # ───────────────────────────────────────────────
# def fetch_reading():
#     """
#     Returns (hr, spo2, temp) as floats, or (None, None, None) on failure.
#     Adjust the JSON keys to match your friend's actual API response.
#     """
#     try:
#         res  = requests.get(HR_TEMP_API, timeout=3)
#         data = res.json()

#         hr   = data.get("heart_rate")   or data.get("hr")
#         spo2 = data.get("spo2")         or data.get("oxygen_saturation")
#         temp = data.get("temperature")  or data.get("body_temperature") or data.get("temp")

#         if hr is None or spo2 is None or temp is None:
#             print(f"  ⚠️  Unexpected JSON keys. Got: {list(data.keys())}")
#             return None, None, None

#         return float(hr), float(spo2), float(temp)

#     except requests.exceptions.ConnectionError:
#         print("  ❌ Cannot connect to sensor API. Is the server running?")
#         return None, None, None
#     except Exception as e:
#         print(f"  ❌ Error fetching data: {e}")
#         return None, None, None

# # ───────────────────────────────────────────────
# # Collect SEQ_LEN readings
# # ───────────────────────────────────────────────
# print(f"\nCollecting {SEQ_LEN} readings (one per second)...\n")

# readings = []

# while len(readings) < SEQ_LEN:
#     hr, spo2, temp = fetch_reading()

#     if hr is not None:
#         readings.append([hr, spo2, temp])
#         print(f"  [{len(readings):2d}/{SEQ_LEN}]  HR: {hr:.1f} bpm  |  SpO2: {spo2:.1f}%  |  Temp: {temp:.2f}°C")
#     else:
#         print(f"  Skipping bad reading...")

#     time.sleep(POLL_INTERVAL)

# # ───────────────────────────────────────────────
# # Run through model
# # ───────────────────────────────────────────────
# sample_np = np.array(readings)                           # (SEQ_LEN, 3)
# sample_scaled = scaler.transform(sample_np)              # normalize
# sample_tensor = torch.tensor(
#     sample_scaled.reshape(1, SEQ_LEN, 3), dtype=torch.float32
# )

# with torch.no_grad():
#     output = model(sample_tensor)
#     error  = torch.mean((output - sample_tensor) ** 2).item()

# # ───────────────────────────────────────────────
# # Decision logic
# # ───────────────────────────────────────────────
# last_spo2 = readings[-1][1]   # most recent SpO2 value

# if last_spo2 < 90:
#     alert = "CRITICAL"
#     reason = f"SpO2 critically low ({last_spo2:.1f}%)"
# elif error > threshold:
#     alert = "WARNING"
#     reason = f"Reconstruction error {error:.6f} exceeds threshold {threshold:.6f}"
# else:
#     alert = "NORMAL"
#     reason = "All vitals within normal range"

# # ───────────────────────────────────────────────
# # Output
# # ───────────────────────────────────────────────
# print("\n" + "=" * 40)
# print("         PREDICTION RESULT")
# print("=" * 40)
# print(f"  Alert Status         : {alert}")
# print(f"  Reason               : {reason}")
# print(f"  Reconstruction Error : {error:.6f}")
# print(f"  Threshold            : {threshold:.6f}")
# print(f"  Last HR              : {readings[-1][0]:.1f} bpm")
# print(f"  Last SpO2            : {readings[-1][1]:.1f} %")
# print(f"  Last Temperature     : {readings[-1][2]:.2f} °C")
# print("=" * 40)")

