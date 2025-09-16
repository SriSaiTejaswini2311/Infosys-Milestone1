import requests
import csv
import time
import datetime
import os
from dotenv import load_dotenv

# Load API key
load_dotenv()
COINDESK_KEY = os.getenv("COINDESK_API_KEY")

# Endpoint for daily data
ENDPOINT_URL = "https://data-api.coindesk.com/index/cc/v1/historical/days"

# Folder for saving daily CSVs
OUTPUT_FOLDER = os.path.join("data", "daily")
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# List of 7 coins (you can change here)
COINS = ["SOL-INR", "BTC-INR", "ETH-INR", "ADA-INR", "XRP-INR", "DOGE-INR", "MATIC-INR"]
EXCHANGE = "cadli"  # default exchange

def ts_to_readable(unix_ts):
    return datetime.datetime.utcfromtimestamp(int(unix_ts)).strftime("%Y-%m-%d")

def get_chunk(pair, end_time, batch_size):
    params = {
        "market": EXCHANGE,
        "instrument": pair,
        "aggregate": 1,
        "fill": "true",
        "apply_mapping": "true",
        "response_format": "JSON",
        "to_ts": end_time,
        "limit": batch_size,
        "api_key": COINDESK_KEY
    }
    headers = {"Content-type": "application/json; charset=UTF-8"}
    response = requests.get(ENDPOINT_URL, params=params, headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()

def collect_data(pair, batch_size=2000, end_time=None):
    all_records = []

    if not end_time:
        end_time = int(time.time())
    else:
        try:
            end_time = int(datetime.datetime.strptime(end_time, "%Y-%m-%d").timestamp())
        except ValueError:
            end_time = int(end_time)

    while True:
        payload = get_chunk(pair, end_time, batch_size)
        records = payload.get("Data") or payload.get("data") or []

        if not records:
            break

        for rec in records:
            all_records.append({
                "DATE": ts_to_readable(rec.get("TIMESTAMP") or rec.get("timestamp")),
                "OPEN": rec.get("OPEN") or rec.get("open"),
                "HIGH": rec.get("HIGH") or rec.get("high"),
                "LOW": rec.get("LOW") or rec.get("low"),
                "CLOSE": rec.get("CLOSE") or rec.get("close"),
                "VOLUME": rec.get("VOLUME") or rec.get("volume"),
                "MARKET": EXCHANGE,
                "INSTRUMENT": pair
            })

        ts_list = [rec.get("TIMESTAMP") or rec.get("timestamp") for rec in records if rec.get("TIMESTAMP") or rec.get("timestamp")]
        min_time = min(ts_list)

        if len(records) < batch_size:
            break

        end_time = min_time - 1
        time.sleep(0.2)

    all_records.sort(key=lambda rec: rec["DATE"])

    # Save to CSV
    outfile = os.path.join(OUTPUT_FOLDER, f"{pair}_daily.csv")
    fieldnames = ["DATE", "OPEN", "HIGH", "LOW", "CLOSE", "VOLUME", "MARKET", "INSTRUMENT"]
    with open(outfile, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_records)

    print(f"✅ {pair}: Saved {len(all_records)} rows to {outfile}")

if __name__ == "__main__":
    if not COINDESK_KEY:
        raise RuntimeError("❌ API key not found in .env (set COINDESK_API_KEY)")

    for coin in COINS:
        collect_data(coin)
