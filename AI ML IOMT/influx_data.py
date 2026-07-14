from influxdb_client import InfluxDBClient
import pandas as pd

# =========================
# INFLUXDB CONFIGURATION
# =========================

url = "http://10.10.18.156:8086"

token = "6t37-riKir88GhjG926JkCBWc2bo3UW-usiyA2TaNyU29FFSEDWvuvyPK3sIJtaUc1oE_EmcWmJhSERu_vcjwg=="

org = "DUK"

bucket = "HEALTH_MONITOR"

# =========================
# USER INPUT
# =========================

n_rows = int(input("Enter number of latest rows to fetch: "))

# Output Excel File
excel_filename = "processed_patient_data.xlsx"

# =========================
# CONNECT TO INFLUXDB
# =========================

client = InfluxDBClient(
    url=url,
    token=token,
    org=org
)

query_api = client.query_api()

# =========================
# FLUX QUERY
# =========================

query = f'''
from(bucket: "{bucket}")
  |> range(start: -30d)

  // Convert field-value pairs into columns
  |> pivot(
      rowKey: ["_time"],
      columnKey: ["_field"],
      valueColumn: "_value"
  )

  // Sort latest first
  |> sort(columns: ["_time"], desc: true)

  // Fetch latest N rows
  |> limit(n: {n_rows})
'''

print("\nFetching latest data from InfluxDB...\n")

try:

    # =========================
    # FETCH DATA
    # =========================

    df = query_api.query_data_frame(query)

    # Combine multiple tables if returned
    if isinstance(df, list):
        df = pd.concat(df, ignore_index=True)

    # =========================
    # REMOVE UNNECESSARY COLUMNS
    # =========================

    unwanted_columns = [
        "result",
        "table",
        "_start",
        "_stop",
        "_measurement"
    ]

    df.drop(
        columns=unwanted_columns,
        inplace=True,
        errors='ignore'
    )

    # =========================
    # REMOVE TIMEZONE INFO
    # =========================

    if "_time" in df.columns:

        df["_time"] = pd.to_datetime(
            df["_time"]
        ).dt.tz_localize(None)

    # =========================
    # KEEP ONLY REQUIRED COLUMNS
    # =========================

    required_columns = [
        "_time",
        "spo2",
        "heart_rate",
        "pm",
        "temperature"
    ]

    existing_columns = [
        col for col in required_columns
        if col in df.columns
    ]

    df = df[existing_columns]

    # =========================
    # CONVERT NUMERIC COLUMNS
    # =========================

    numeric_columns = [
        "spo2",
        "heart_rate",
        "pm",
        "temperature"
    ]

    for col in numeric_columns:

        if col in df.columns:

            df[col] = pd.to_numeric(
                df[col],
                errors='coerce'
            )

    # =========================
    # CREATE LABEL COLUMN
    # =========================

    def create_label(row):

        if (
            row.get("spo2", 100) < 90 or
            row.get("heart_rate", 0) > 120 or
            row.get("temperature", 0) > 39 or
            row.get("pm", 0) > 150
        ):

            return "High Risk"

        else:

            return "Low Risk"

    df["label"] = df.apply(
        create_label,
        axis=1
    )

    # =========================
    # KEEP EXACT N ROWS
    # =========================

    df = df.head(n_rows)

    # =========================
    # SAVE TO EXCEL
    # =========================

    df.to_excel(
        excel_filename,
        index=False
    )

    # =========================
    # SUCCESS MESSAGE
    # =========================

    print("=================================")
    print("DATA FETCHED SUCCESSFULLY")
    print("=================================\n")

    print(f"Rows saved : {len(df)}")

    print(f"Excel saved as : {excel_filename}")

    print("\nFinal Columns:\n")
    print(df.columns.tolist())

    print("\nFirst 5 Rows:\n")
    print(df.head())

except Exception as e:

    print("\n=================================")
    print("ERROR OCCURRED")
    print("=================================\n")

    print(e)

finally:

    client.close()