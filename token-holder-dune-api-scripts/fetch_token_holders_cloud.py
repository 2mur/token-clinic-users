import json
import time
import requests
import pandas as pd
from datetime import datetime, timedelta, timezone
from google.cloud import storage
import os


# 🔧 API CONFIGURATION
API_KEY = os.getenv("DUNE_SIM_API")
CHAIN_ID = 43114  # AVAX
HEADERS = {"X-Sim-Api-Key": API_KEY}
LIMIT = 500  # Max allowed per API request
DAILY_COMPUTE_LIMIT = 1_000_000
COMPUTE_MULTIPLIER = 2

# ☁️ GCP CONFIGURATION
BUCKET_NAME = "your-gcs-bucket-name"
CONFIG_FILE_PATH = "config.json"
OUTPUT_FOLDER = "tokenholders_daily"

def get_target_date():
    """Returns the previous day's date string (YYYY-MM-DD) based on UTC."""
    now_utc = datetime.now(timezone.utc)
    target_date = now_utc - timedelta(days=1)
    return target_date.strftime("%Y-%m-%d")

def fetch_daily_token_holders():
    # Initialize GCP Storage Client
    storage_client = storage.Client()
    bucket = storage_client.bucket(BUCKET_NAME)

    # 1. Load config.json from GCS
    print(f"--- Loading config from gs://{BUCKET_NAME}/{CONFIG_FILE_PATH} ---")
    config_blob = bucket.blob(CONFIG_FILE_PATH)
    config_data = json.loads(config_blob.download_as_text())
    
    tokens = config_data.get("TOKENS", {})
    used_compute_points = config_data.get("USED_COMPUTE_POINTS", 0)

    target_date = get_target_date()
    print(f"--- Running Daily Fetch for Close of Date: {target_date} ---")

    total_api_calls = 0

    # 2. Fetch and save token holders
    for token_name, token_address in tokens.items():
        base_url = f"https://api.sim.dune.com/v1/evm/token-holders/{CHAIN_ID}/{token_address}"
        all_holders = []
        offset = None

        print(f"📡 Fetching {token_name} ({token_address})...")
        
        while True:
            full_url = f"{base_url}?limit={LIMIT}"
            if offset:
                full_url += f"&offset={offset}"

            response = requests.get(full_url, headers=HEADERS)
            total_api_calls += 1

            if response.status_code != 200:
                print(f"  ❌ Error {response.status_code}: {response.text}")
                break

            data = response.json()
            all_holders.extend(data.get("holders", []))

            offset = data.get("next_offset")
            if not offset:
                break

            time.sleep(0.2)  # Rate limit safety

        # Save to GCS directly as CSV
        df = pd.DataFrame(all_holders)
        if not df.empty:
            csv_filename = f"holders_{token_name}_{target_date}.csv"
            csv_path = f"{OUTPUT_FOLDER}/{csv_filename}"
            csv_blob = bucket.blob(csv_path)
            
            # Convert dataframe to CSV string and upload
            csv_blob.upload_from_string(df.to_csv(index=False), content_type="text/csv")
            print(f"  ✅ Uploaded {len(all_holders)} holders to gs://{BUCKET_NAME}/{csv_path}")
        else:
            print(f"  ⚠️ No data found for {token_name}")

    # 3. Calculate metrics and update config.json
    points_used_this_run = total_api_calls * COMPUTE_MULTIPLIER
    config_data["USED_COMPUTE_POINTS"] = used_compute_points + points_used_this_run
    
    percent_used = (config_data["USED_COMPUTE_POINTS"] / DAILY_COMPUTE_LIMIT) * 100

    # Upload updated config back to GCS
    config_blob.upload_from_string(
        json.dumps(config_data, indent=2), 
        content_type="application/json"
    )
    print(f"✅ Updated {CONFIG_FILE_PATH} with new compute points.")

    # Print summary
    print("\n========================================")
    print("📊 DUNE API USAGE SUMMARY")
    print("========================================")
    print(f"API Calls Made (This Run): {total_api_calls}")
    print(f"Compute Points (This Run): {points_used_this_run:,}")
    print(f"Total Points Used:         {config_data['USED_COMPUTE_POINTS']:,}")
    print(f"Daily Quota Remaining:     {DAILY_COMPUTE_LIMIT - config_data['USED_COMPUTE_POINTS']:,}")
    print(f"Percentage of Quota:       {percent_used:.4f}%")
    print("========================================")

if __name__ == "__main__":
    fetch_daily_token_holders()