import requests
import csv
import time
import datetime
import os
from dotenv import load_dotenv

# Load API key
load_dotenv()
COINDESK_KEY = os.getenv("COINDESK_API_KEY")

# Endpoint for hourly data
API_URL = "https://data-api.coindesk.com/index/cc/v1/historical/hours"

# Folder for saving hourly CSVs
OUTPUT_FOLDER = os.path.join("data", "hourly")
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# List of 7 coins (same as daily)
COINS = ["SOL-INR", "BTC-INR", "ETH-INR", "ADA-INR", "XRP-INR", "DOGE-INR", "MATIC-INR"]
EXCHANGE = "cadli"  # default exchange

def ts_to_date(unix_ts):
    return datetime.datetime.utcfromtimestamp(int(unix_ts)).strftime("%Y-%m-%d %H:%M:%S")

def get_batch(symbol, end_ts, batch_size):
    params = {
        "market": EXCHANGE,
        "instrument": symbol,
        "aggregate": 1,
        "fill": "true",
        "apply_mapping": "true",
        "response_format": "JSON",
        "to_ts": end_ts,
        "limit": batch_size,
        "api_key": COINDESK_KEY
    }
    headers = {"Content-type": "application/json; charset=UTF-8"}
    resp = requests.get(API_URL, params=params, headers=headers, timeout=120)
    resp.raise_for_status()
    return resp.json()

def download_data(symbol, batch_size=2000, end_ts=None):
    all_rows = []

    if not end_ts:
        end_ts = int(time.time())
    else:
        try:
            end_ts = int(datetime.datetime.strptime(end_ts, "%Y-%m-%d").timestamp())
        except ValueError:
            end_ts = int(end_ts)

    while True:
        resp = get_batch(symbol, end_ts, batch_size)
        rows = resp.get("Data") or resp.get("data") or []

        if not rows:
            break

        for row in rows:
            all_rows.append({
                "DATE": ts_to_date(row.get("TIMESTAMP") or row.get("timestamp")),
                "OPEN": row.get("OPEN") or row.get("open"),
                "HIGH": row.get("HIGH") or row.get("high"),
                "LOW": row.get("LOW") or row.get("low"),
                "CLOSE": row.get("CLOSE") or row.get("close"),
                "VOLUME": row.get("VOLUME") or row.get("volume"),
                "MARKET": EXCHANGE,
                "INSTRUMENT": symbol
            })

        ts_list = [row.get("TIMESTAMP") or row.get("timestamp") for row in rows if row.get("TIMESTAMP") or row.get("timestamp")]
        min_ts = min(ts_list)

        if len(rows) < batch_size:
            break

        end_ts = min_ts - 1
        time.sleep(0.8)

    all_rows.sort(key=lambda r: r["DATE"])

    # Save as CSV
    outfile = os.path.join(OUTPUT_FOLDER, f"{symbol}_hourly.csv")
    fieldnames = ["DATE", "OPEN", "HIGH", "LOW", "CLOSE", "VOLUME", "MARKET", "INSTRUMENT"]
    with open(outfile, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"✅ {symbol}: Saved {len(all_rows)} rows to {outfile}")

if __name__ == "__main__":
    if not COINDESK_KEY:
        raise RuntimeError("❌ API key not found in .env (set COINDESK_API_KEY)")

    for coin in COINS:
        download_data(coin)
