# predict.py
# AI-Driven LSTM Autoencoder Health Anomaly Detection System
#
# Architecture:
#   Real-time healthcare anomaly detection using LSTM Autoencoder
#   reconstruction error as the sole basis for condition classification
#   and explanation generation. Only minimal emergency DEAD detection
#   is retained outside the model.
#
# Conditions:
#   NORMAL   — reconstruction error <= learned threshold
#   CRITICAL — reconstruction error >  learned threshold
#   DEAD     — all vital signs are zero or null (bypasses model)
#
# Run AFTER:
#   python train.py
#
# Required files:
#   scaler.save
#   lstm_ae.pth
#   threshold.npy

import json
import os
import sys
import time
from datetime import datetime

import joblib
import numpy as np
import requests
import torch

from model import LSTMAE

# =============================================================================
# CONFIGURATION
# =============================================================================

HR_TEMP_API   = "http://10.10.18.235:5000/api/v1/combined/latest"

SEQ_LEN       = 10       # sequence window length
POLL_INTERVAL = 1.0      # seconds between sensor reads
LOOP_PAUSE    = 2.0      # seconds between full inference cycles

RESULT_FILE   = "latest_result.json"

# =============================================================================
# REQUIRED FILE CHECK
# =============================================================================

for fname in ["scaler.save", "lstm_ae.pth", "threshold.npy"]:
    if not os.path.exists(fname):
        print(f"❌ Missing file: {fname}")
        print("Run train.py first.")
        sys.exit(1)

# =============================================================================
# LOAD TRAINED ARTIFACTS
# =============================================================================

scaler    = joblib.load("scaler.save")
threshold = float(np.load("threshold.npy"))

model = LSTMAE(n_features=3, hidden_size=64)
model.load_state_dict(torch.load("lstm_ae.pth", map_location="cpu"))
model.eval()

print("================================================")
print("✔ LSTM Autoencoder loaded successfully")
print(f"✔ Learned threshold = {threshold:.6f}")
print(f"✔ Output file       = {RESULT_FILE}")
print("✔ AI anomaly monitoring started")
print("================================================\n")

# =============================================================================
# SENSOR FETCH
# =============================================================================

def fetch_reading():
    """
    Fetch one sensor reading from the hardware API.

    Returns:
        (hr, spo2, temp) as floats, or (None, None, None) on failure.
    """
    try:
        response = requests.get(HR_TEMP_API, timeout=3)
        data     = response.json()

        hr   = data.get("heart_rate")   or data.get("hr")
        spo2 = data.get("spo2")         or data.get("oxygen_saturation")
        temp = (data.get("temperature") or data.get("body_temperature")
                or data.get("temp"))

        if hr is None or spo2 is None or temp is None:
            print("⚠  Invalid API response:", data)
            return None, None, None

        return float(hr), float(spo2), float(temp)

    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to sensor API")
        return None, None, None

    except Exception as e:
        print(f"❌ API Error: {e}")
        return None, None, None

# =============================================================================
# DEAD / FLATLINE DETECTION
#
#   The only condition that bypasses the LSTM entirely.
#   Triggered when every monitored vital sign is absent (zero or null),
#   meaning no physiological signal exists to reconstruct.
# =============================================================================

def is_dead(hr, spo2, temp) -> bool:
    """Return True when all vital signs are zero or null."""
    def absent(v):
        return v is None or float(v) == 0.0
    return absent(hr) and absent(spo2) and absent(temp)


def build_dead_result(cycle: int) -> dict:
    return {
        "heart_rate":       0.0,
        "spo2":             0.0,
        "temperature":      0.0,
        "anomaly_score":    0.0,
        "threshold":        round(threshold, 6),
        "severity_ratio":   0.0,
        "anomaly_detected": True,
        "condition":        "DEAD",
        "flatline":         True,
        "reason": (
            "No physiological activity detected across all monitored "
            "vital signs. Cardiac, respiratory, and thermal signals are "
            "entirely absent."
        ),
        "model":     "LSTM Autoencoder",
        "timestamp": datetime.now().isoformat(),
        "cycle":     cycle,
    }

# =============================================================================
# LSTM INFERENCE
#
#   Normalise the reading window via the trained scaler, pass it through
#   the LSTM Autoencoder, and return the mean squared reconstruction error.
# =============================================================================

def run_inference(readings: list):
    """
    Run a forward pass of the LSTM Autoencoder on the reading window.

    Args:
        readings: list of SEQ_LEN [hr, spo2, temp] samples.

    Returns:
        error           — scalar mean squared reconstruction error
        reconstructed   — numpy array (SEQ_LEN, 3) of model output
        sample_scaled   — numpy array (SEQ_LEN, 3) of scaled input
    """
    sample_np     = np.array(readings, dtype=np.float32)
    sample_scaled = scaler.transform(sample_np)
    sample_tensor = torch.tensor(
        sample_scaled.reshape(1, SEQ_LEN, 3),
        dtype=torch.float32,
    )

    with torch.no_grad():
        output = model(sample_tensor)
        error  = float(
            torch.mean((output - sample_tensor) ** 2).item()
        )

    reconstructed = output.squeeze(0).numpy()
    return error, reconstructed, sample_scaled

# =============================================================================
# AI-DRIVEN CONDITION CLASSIFICATION
#
#   Derived entirely from the LSTM reconstruction error relative to the
#   learned threshold. No manually defined medical ranges are used.
#
#   NORMAL   — sequence falls within the autoencoder's learned
#              representation of normal physiological behaviour.
#   CRITICAL — sequence deviates beyond the learned normal boundary,
#              indicating temporal anomaly in the vital sign pattern.
# =============================================================================

def classify_condition(error: float, thresh: float) -> str:
    if error <= thresh:
        return "NORMAL"
    return "CRITICAL"

# =============================================================================
# AI-DRIVEN EXPLANATION GENERATION
#
#   Explanation is derived solely from quantitative reconstruction
#   behaviour: the magnitude of error relative to threshold, and the
#   per-timestep reconstruction profile across the window.
#
#   No feature-specific or medically hard-coded rules are applied.
# =============================================================================

def generate_reason(
    error:           float,
    thresh:          float,
    condition:       str,
    sample_scaled:   np.ndarray,
    reconstructed:   np.ndarray,
) -> str:
    """
    Generate an explanation grounded entirely in LSTM reconstruction
    behaviour.

    Args:
        error:          scalar mean-squared reconstruction error.
        thresh:         learned anomaly threshold.
        condition:      classified condition label.
        sample_scaled:  scaled input array (SEQ_LEN, 3).
        reconstructed:  model output array (SEQ_LEN, 3).

    Returns:
        Human-readable explanation string.
    """
    if condition == "NORMAL":
        return (
            "Vital sequence matches learned healthy temporal patterns. "
            f"Reconstruction error ({error:.6f}) is within the learned "
            f"normal boundary (threshold={thresh:.6f})."
        )

    # ── CRITICAL: characterise the reconstruction divergence ──────────────

    ratio = error / thresh

    # per-timestep mean squared error across all three channels
    step_errors = np.mean((reconstructed - sample_scaled) ** 2, axis=1)

    peak_step  = int(np.argmax(step_errors)) + 1          # 1-indexed
    peak_err   = float(step_errors[peak_step - 1])
    early_mean = float(step_errors[:SEQ_LEN // 2].mean())
    late_mean  = float(step_errors[SEQ_LEN // 2:].mean())

    # describe the temporal shape of the anomaly
    if late_mean > early_mean * 1.5:
        trajectory = "escalating toward the end of the observation window"
    elif early_mean > late_mean * 1.5:
        trajectory = "most pronounced at the start of the observation window"
    else:
        trajectory = "distributed across the full observation window"

    return (
        f"LSTM Autoencoder detected abnormal temporal physiological "
        f"behaviour exceeding learned reconstruction boundaries by "
        f"{ratio:.2f}×. "
        f"Reconstruction divergence is {trajectory}, peaking at "
        f"timestep {peak_step}/{SEQ_LEN} "
        f"(step error={peak_err:.6f}, total error={error:.6f}, "
        f"threshold={thresh:.6f})."
    )

# =============================================================================
# RESULT SERIALISATION
# =============================================================================

def save_result(result: dict):
    """Atomic write via temp-file swap to prevent partial reads."""
    tmp = RESULT_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(result, f, indent=2)
    os.replace(tmp, RESULT_FILE)

# =============================================================================
# MAIN INFERENCE LOOP
# =============================================================================

cycle = 0

while True:

    cycle += 1
    print(f"================ Cycle {cycle} ================")

    # ── Pre-check: single reading to detect DEAD before building window ───
    hr_pre, spo2_pre, temp_pre = fetch_reading()

    if is_dead(hr_pre, spo2_pre, temp_pre):
        print("💀 DEAD — All vital signs absent")
        save_result(build_dead_result(cycle))
        print("\n================================================")
        print("Condition        : DEAD")
        print("Reason           : No physiological activity detected")
        print("================================================\n")
        time.sleep(LOOP_PAUSE)
        continue

    # ── Collect SEQ_LEN-length sensor window ──────────────────────────────
    readings = [[hr_pre, spo2_pre, temp_pre]]
    print(
        f"[{len(readings):02d}/{SEQ_LEN}] "
        f"HR={hr_pre:.1f} bpm | "
        f"SpO2={spo2_pre:.1f}% | "
        f"TEMP={temp_pre:.2f}°C"
    )

    while len(readings) < SEQ_LEN:

        hr, spo2, temp = fetch_reading()

        if hr is None:
            print("Skipping invalid reading...")
            time.sleep(POLL_INTERVAL)
            continue

        if is_dead(hr, spo2, temp):
            print("💀 DEAD detected mid-window — aborting cycle")
            break

        readings.append([hr, spo2, temp])
        print(
            f"[{len(readings):02d}/{SEQ_LEN}] "
            f"HR={hr:.1f} bpm | "
            f"SpO2={spo2:.1f}% | "
            f"TEMP={temp:.2f}°C"
        )
        time.sleep(POLL_INTERVAL)

    # ── Handle incomplete window caused by mid-cycle DEAD ─────────────────
    if len(readings) < SEQ_LEN:
        last = readings[-1]
        if is_dead(last[0], last[1], last[2]):
            save_result(build_dead_result(cycle))
            print("\n================================================")
            print("Condition        : DEAD")
            print("Reason           : Vital signs lost mid-window")
            print("================================================\n")
            time.sleep(LOOP_PAUSE)
            continue
        # pad with last known reading to complete the window
        while len(readings) < SEQ_LEN:
            readings.append(readings[-1])

    # ── LSTM Autoencoder inference ─────────────────────────────────────────
    error, reconstructed, sample_scaled = run_inference(readings)

    anomaly_detected = bool(error > threshold)
    severity_ratio   = round(error / threshold, 6)

    # ── Condition: purely model-driven ────────────────────────────────────
    condition = classify_condition(error, threshold)

    # ── Explanation: derived from reconstruction behaviour only ───────────
    reason = generate_reason(
        error, threshold, condition, sample_scaled, reconstructed
    )

    # ── Last-step vitals for API response ─────────────────────────────────
    last_hr, last_spo2, last_temp = readings[-1]

    # ── Build result payload ──────────────────────────────────────────────
    result = {
        "heart_rate":       round(last_hr,    2),
        "spo2":             round(last_spo2,   2),
        "temperature":      round(last_temp,   2),
        "anomaly_score":    round(error,       6),
        "threshold":        round(threshold,   6),
        "severity_ratio":   severity_ratio,
        "anomaly_detected": anomaly_detected,
        "condition":        condition,
        "flatline":         False,
        "reason":           reason,
        "model":            "LSTM Autoencoder",
        "timestamp":        datetime.now().isoformat(),
        "cycle":            cycle,
    }

    save_result(result)

    # ── Console summary ───────────────────────────────────────────────────
    print("\n================================================")
    print(f"Condition        : {condition}")
    print(f"Anomaly Score    : {error:.6f}")
    print(f"Threshold        : {threshold:.6f}")
    print(f"Severity Ratio   : {severity_ratio:.6f}")
    print(f"Reason           : {reason}")
    print("================================================\n")
    print(f"✔ Result saved to {RESULT_FILE}\n")

    time.sleep(LOOP_PAUSE)


# # predict.py
# # AI-Driven LSTM Health Anomaly Detection System
# #
# # Continuously fetches live sensor readings,
# # performs anomaly detection using an LSTM Autoencoder,
# # and stores results in latest_result.json
# #
# # Run AFTER:
# #   python train.py
# #
# # Required files:
# #   scaler.save
# #   lstm_ae.pth
# #   threshold.npy

# import json
# import os
# import sys
# import time
# from datetime import datetime

# import joblib
# import numpy as np
# import requests
# import torch

# from model import LSTMAE

# # =========================================================
# # CONFIGURATION
# # =========================================================

# HR_TEMP_API   = "http://10.10.18.235:5000/api/v1/combined/latest"

# SEQ_LEN       = 10
# POLL_INTERVAL = 1.0
# LOOP_PAUSE    = 2.0

# RESULT_FILE   = "latest_result.json"

# # =========================================================
# # CHECK REQUIRED FILES
# # =========================================================

# required_files = [
#     "scaler.save",
#     "lstm_ae.pth",
#     "threshold.npy"
# ]

# for fname in required_files:
#     if not os.path.exists(fname):
#         print(f"❌ Missing file: {fname}")
#         print("Run train.py first.")
#         sys.exit(1)

# # =========================================================
# # LOAD TRAINED ARTIFACTS
# # =========================================================

# scaler = joblib.load("scaler.save")

# threshold = float(np.load("threshold.npy"))

# model = LSTMAE(
#     n_features=3,
#     hidden_size=64
# )

# model.load_state_dict(
#     torch.load(
#         "lstm_ae.pth",
#         map_location="cpu"
#     )
# )

# model.eval()

# print("================================================")
# print("✔ LSTM Autoencoder loaded successfully")
# print(f"✔ Threshold = {threshold:.6f}")
# print(f"✔ Output file = {RESULT_FILE}")
# print("✔ AI anomaly monitoring started")
# print("================================================\n")

# # =========================================================
# # FETCH SENSOR READING
# # =========================================================

# def fetch_reading():
#     """
#     Fetch one sensor reading from API.

#     Returns:
#         hr, spo2, temp
#     """

#     try:
#         response = requests.get(
#             HR_TEMP_API,
#             timeout=3
#         )

#         data = response.json()

#         hr = (
#             data.get("heart_rate")
#             or data.get("hr")
#         )

#         spo2 = (
#             data.get("spo2")
#             or data.get("oxygen_saturation")
#         )

#         temp = (
#             data.get("temperature")
#             or data.get("body_temperature")
#             or data.get("temp")
#         )

#         if hr is None or spo2 is None or temp is None:
#             print("⚠ Invalid API response")
#             print(data)
#             return None, None, None

#         return (
#             float(hr),
#             float(spo2),
#             float(temp)
#         )

#     except requests.exceptions.ConnectionError:
#         print("❌ Cannot connect to sensor API")
#         return None, None, None

#     except Exception as e:
#         print(f"❌ API Error: {e}")
#         return None, None, None

# # =========================================================
# # SAVE RESULT
# # =========================================================

# def save_result(result: dict):

#     tmp_file = RESULT_FILE + ".tmp"

#     with open(tmp_file, "w") as f:
#         json.dump(result, f, indent=2)

#     os.replace(tmp_file, RESULT_FILE)

# # =========================================================
# # FLATLINE DETECTION
# # =========================================================

# def is_flatline(hr, spo2, temp):
#     """
#     Returns True if all sensor values are null, zero, or missing —
#     indicating the subject has no vital signs.
#     """
#     def dead_value(v):
#         return v is None or v == 0 or v == 0.0

#     return dead_value(hr) and dead_value(spo2) and dead_value(temp)


# def build_flatline_result(cycle):
#     return {
#         "heart_rate": 0.0,
#         "spo2": 0.0,
#         "temperature": 0.0,
#         "anomaly_score": 0.0,
#         "threshold": round(threshold, 6),
#         "severity_ratio": 0.0,
#         "anomaly_detected": True,
#         "condition": "FLATLINE",
#         "flatline": True,
#         "reason": "ALL VITAL SIGNS ABSENT — NO CARDIAC ACTIVITY, NO OXYGEN SATURATION, NO BODY TEMPERATURE DETECTED. SUBJECT IS NO LONGER ALIVE.",
#         "model": "LSTM Autoencoder",
#         "timestamp": datetime.now().isoformat(),
#         "cycle": cycle
#     }

# # =========================================================
# # MAIN LOOP
# # =========================================================

# cycle = 0

# while True:

#     cycle += 1

#     print(f"================ Cycle {cycle} ================")

#     # =====================================================
#     # QUICK FLATLINE PRE-CHECK (single reading)
#     # =====================================================

#     hr_pre, spo2_pre, temp_pre = fetch_reading()

#     if is_flatline(hr_pre, spo2_pre, temp_pre):
#         print("💀 FLATLINE DETECTED — All vitals are zero/null")
#         print("💀 SUBJECT IS NO LONGER ALIVE")
#         flatline_result = build_flatline_result(cycle)
#         save_result(flatline_result)
#         print("\n================================================")
#         print("Condition        : FLATLINE")
#         print("Reason           : ALL VITAL SIGNS ABSENT")
#         print("================================================\n")
#         time.sleep(LOOP_PAUSE)
#         continue

#     # =====================================================
#     # COLLECT SENSOR WINDOW
#     # =====================================================

#     readings = []

#     # seed with the pre-check reading
#     readings.append([hr_pre, spo2_pre, temp_pre])
#     print(
#         f"[{len(readings):02d}/{SEQ_LEN}] "
#         f"HR={hr_pre:.1f} bpm | "
#         f"SpO2={spo2_pre:.1f}% | "
#         f"TEMP={temp_pre:.2f}°C"
#     )

#     while len(readings) < SEQ_LEN:

#         hr, spo2, temp = fetch_reading()

#         if hr is not None:

#             # flatline check on each subsequent reading too
#             if is_flatline(hr, spo2, temp):
#                 print("💀 FLATLINE DETECTED MID-WINDOW — all vitals dropped to zero")
#                 break

#             readings.append([hr, spo2, temp])

#             print(
#                 f"[{len(readings):02d}/{SEQ_LEN}] "
#                 f"HR={hr:.1f} bpm | "
#                 f"SpO2={spo2:.1f}% | "
#                 f"TEMP={temp:.2f}°C"
#             )

#         else:
#             print("Skipping invalid reading...")

#         time.sleep(POLL_INTERVAL)

#     # =====================================================
#     # FLATLINE DURING WINDOW COLLECTION
#     # =====================================================

#     if len(readings) < SEQ_LEN:
#         last = readings[-1] if readings else [0, 0, 0]
#         if is_flatline(last[0], last[1], last[2]):
#             print("💀 FLATLINE CONFIRMED — Saving FLATLINE result")
#             flatline_result = build_flatline_result(cycle)
#             save_result(flatline_result)
#             print("\n================================================")
#             print("Condition        : FLATLINE")
#             print("Reason           : ALL VITAL SIGNS ABSENT")
#             print("================================================\n")
#             time.sleep(LOOP_PAUSE)
#             continue
#         # pad with last known reading if window is short
#         while len(readings) < SEQ_LEN:
#             readings.append(readings[-1])

#     # =====================================================
#     # PREPARE INPUT
#     # =====================================================

#     sample_np = np.array(readings)

#     sample_scaled = scaler.transform(sample_np)

#     sample_tensor = torch.tensor(
#         sample_scaled.reshape(1, SEQ_LEN, 3),
#         dtype=torch.float32
#     )

#     # =====================================================
#     # RUN MODEL
#     # =====================================================

#     with torch.no_grad():

#         reconstructed = model(sample_tensor)

#         error = float(
#             torch.mean(
#                 (reconstructed - sample_tensor) ** 2
#             ).item()
#         )

#     anomaly_detected = bool(error > threshold)

#     # =====================================================
#     # LAST SENSOR VALUES
#     # =====================================================

#     last_hr   = readings[-1][0]
#     last_spo2 = readings[-1][1]
#     last_temp = readings[-1][2]

#     # =====================================================
#     # AI-BASED SEVERITY SCORING
#     # =====================================================

#     severity_ratio = error / threshold

#     if severity_ratio < 1.0:

#         condition = "NORMAL"

#     elif severity_ratio < 2.5:

#         condition = "WARNING"

#     elif severity_ratio < 5.0:

#         condition = "HIGH RISK"

#     else:

#         condition = "CRITICAL"

#     # =====================================================
#     # AI-BASED EXPLANATION GENERATION
#     # =====================================================

#     deviations = []

#     # heart rate deviation
#     if abs(last_hr - 75) > 25:
#         deviations.append("abnormal heart rate")

#     # oxygen deviation
#     if abs(last_spo2 - 98) > 5:
#         deviations.append("oxygen instability")

#     # temperature deviation
#     if abs(last_temp - 37.0) > 1.5:
#         deviations.append("temperature anomaly")

#     # explanation
#     if len(deviations) == 0:

#         reason = (
#             f"LSTM detected temporal anomaly "
#             f"(score={error:.6f})"
#         )

#     else:

#         reason = (
#             "LSTM detected pattern anomaly involving: "
#             + ", ".join(deviations)
#         )

#     # =====================================================
#     # BUILD RESULT
#     # =====================================================

#     result = {

#         "heart_rate": round(last_hr, 2),

#         "spo2": round(last_spo2, 2),

#         "temperature": round(last_temp, 2),

#         "anomaly_score": round(error, 6),

#         "threshold": round(threshold, 6),

#         "severity_ratio": round(severity_ratio, 2),

#         "anomaly_detected": anomaly_detected,

#         "condition": condition,

#         "flatline": False,

#         "reason": reason,

#         "model": "LSTM Autoencoder",

#         "timestamp": datetime.now().isoformat(),

#         "cycle": cycle
#     }

#     # =====================================================
#     # SAVE OUTPUT
#     # =====================================================

#     save_result(result)

#     # =====================================================
#     # CONSOLE OUTPUT
#     # =====================================================

#     print("\n================================================")
#     print(f"Condition        : {condition}")
#     print(f"Anomaly Score    : {error:.6f}")
#     print(f"Threshold        : {threshold:.6f}")
#     print(f"Severity Ratio   : {severity_ratio:.2f}")
#     print(f"Reason           : {reason}")
#     print("================================================\n")

#     print(f"✔ Result saved to {RESULT_FILE}\n")

#     time.sleep(LOOP_PAUSE)


