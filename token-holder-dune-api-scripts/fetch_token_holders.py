import os
import json
import time
import requests
import pandas as pd
from datetime import datetime, timedelta, timezone

# 🔧 CONFIGURATION
API_KEY = os.getenv("DUNE_SIM_API")
CHAIN_ID = 43114  # AVAX
HEADERS = {"X-Sim-Api-Key": API_KEY}
LIMIT = 500  # Max allowed per API request
DAILY_COMPUTE_LIMIT = 1_000_000
COMPUTE_MULTIPLIER = 2

OUTPUT_DIR = "tokenholders_daily"

# In production on GCP, load this from a Cloud Storage bucket
TOKENS = {
    'NOCHILL': '0xAcFb898Cff266E53278cC0124fC2C7C94C8cB9a5',
    'BLUB': '0x0f669808d88B2b0b3D23214DCD2a1cc6A8B1B5cd',
    'LAMBO': '0x6F43fF77A9C0Cf552b5b653268fBFe26A052429b',
    'KET': '0xFFFF003a6BAD9b743d658048742935fFFE2b6ED7',
    'BLACK': '0xcd94a87696FAC69Edae3a70fE5725307Ae1c43f6',
    'MEOW': '0x9209e7EbD056d72C5996220e99df6049253DeBCf',
    'ARENA': '0xB8d7710f7d8349A506b75dD184F05777c82dAd0C',
    'ID': '0x34a528Da3b2EA5c6Ad1796Eba756445D1299a577',
    'WOLFI': '0x5DDc8d968a94cf95CfeB7379F8372d858B9C797d',
    'SUMMIT': '0x9261330c6A2b472C58Dbc149ca9Dfc20E6861d66',
    'WINK': '0x7698A5311DA174A95253Ce86C21ca7272b9B05f8',
    'WOOT': '0x803f5E3d74E17e3bE3f2A2BFbd5D9F9B44E9488B',
}

def get_target_date():
    """Returns the previous day's date string (YYYY-MM-DD) based on UTC."""
    now_utc = datetime.now(timezone.utc)
    target_date = now_utc - timedelta(days=1)
    return target_date.strftime("%Y-%m-%d")

def fetch_daily_token_holders():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    target_date = get_target_date()
    print(f"--- Running Daily Fetch for Close of Date: {target_date} ---")

    total_api_calls = 0

    for token_name, token_address in TOKENS.items():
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

        # Save to CSV with the date appended
        csv_filename = f"holders_{token_name}_{target_date}.csv"
        csv_path = os.path.join(OUTPUT_DIR, csv_filename)
        
        df = pd.DataFrame(all_holders)
        if not df.empty:
            df.to_csv(csv_path, index=False)
            print(f"  ✅ Saved {len(all_holders)} holders to {csv_filename}")
        else:
            print(f"  ⚠️ No data found for {token_name}")

    # Calculate and print metrics
    compute_points_used = total_api_calls * COMPUTE_MULTIPLIER
    percent_used = (compute_points_used / DAILY_COMPUTE_LIMIT) * 100

    print("\n========================================")
    print("📊 DUNE API USAGE SUMMARY")
    print("========================================")
    print(f"Total API Calls Made:   {total_api_calls}")
    print(f"Compute Points Used:    {compute_points_used:,}")
    print(f"Daily Quota Remaining:  {DAILY_COMPUTE_LIMIT - compute_points_used:,}")
    print(f"Percentage of Quota:    {percent_used:.4f}%")
    print("========================================")

if __name__ == "__main__":
    fetch_daily_token_holders()