'''
These scripts perform two distinct phases of a wallet tracking pipeline: 
compiling directories of target wallets (KOLs, extra KOLs, and non-KOLs)
fetching token balances for those wallets using the Dune API.
'''

import os
import json
import time
import requests
from datetime import datetime

# 🔧 API CONFIGURATION
API_KEY = os.getenv("DUNE_SIM_API")
CHAIN_ID = 43114  # AVAX
BASE_URL = "https://api.sim.dune.com/v1/evm/balances/{wallet}"
HEADERS = {"X-Sim-Api-Key": API_KEY}
QUERY_PARAMS = {"chain_ids": str(CHAIN_ID)}

WHITELIST = {"native", "0xaaab9d12a30504559b0c5a9a5977fee4a6081c6b"}

# 📁 FILE PATHS
# Output Directories
DIR_W = "a/w"
DIR_BALANCES = "balances"

# Base Input Files
FILE_WALLETS = "a/wallets.json" #presale-website-extraction\output-page-data\blub-ket-wink-waifu-presale-wallets.json
FILE_SUITABLE_WALLETS = "a/suitable-wallets.json"

# Input File Lists for Compilation
FILES_EXTRA_KOL = [
    "a/w/kol-wallet-manual.json",
    "a/w/ens-wallets-dune-v3.json",
    "a/w/ens-wallets-dune-v5.json"
]

FILES_NON_KOL = [
    "a/w/hot-wallet-directory-manual.json", 
    "a/w/hot-wallet-directory-dune.json",
    "a/w/protocols-dune.json", 
    "a/w/presale-contracts.json",
    "a/w/contract-wallets-dune-v2.json", 
    "a/w/contract-wallets-dune-v3.json",
    "a/w/contract-wallets-dune-v5.json", 
    "a/w/hot-wallets-dune-v3.json",
    "a/w/hot-wallets-dune-v5.json"
]

# Output Files
FILE_OUT_KOL_DIR = "a/w/kol-wallet-directory.json"
FILE_OUT_EXTRA_KOL = "a/w/kol-wallet-extra.json"
FILE_OUT_NON_KOL = "a/w/nonkol-wallet-directory.json"

def get_user_balances_outfile(snapshot_time):
    return os.path.join(DIR_BALANCES, f"balances_{snapshot_time}.json")

def get_wallet_balances_outfile(snapshot_time):
    return os.path.join(DIR_BALANCES, f"balances-pw-{snapshot_time}.json")

# --- UTILITY FUNCTIONS ---

def safe_load_json(filepath):
    """Loads a JSON file safely, returning an empty dict if missing."""
    if not os.path.exists(filepath):
        print(f"⚠️ Missing file skipped: {filepath}")
        return {}
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)

def clean_wallet_dict(wallet_dict):
    """Lowercases wallets/users and handles None values."""
    cleaned = {}
    for w, user in wallet_dict.items():
        if w:
            clean_user = user.lower() if user else 'unknown-user'
            cleaned[w.lower()] = clean_user
    return cleaned

# --- CORE LOGIC ---

def compile_directories():
    """Consolidates the logic from the KOL, Extra, and Non-KOL scripts."""
    print("--- Compiling Wallet Directories ---")
    os.makedirs(DIR_W, exist_ok=True)

    # 1. KOL Wallet Directory
    users_json = safe_load_json(FILE_WALLETS)
    kol_dict = {
        w.lower(): user 
        for user, data in users_json.items() 
        for w in data.get('source-wallets', [])
    }
    with open(FILE_OUT_KOL_DIR, "w", encoding="utf-8") as f:
        json.dump(kol_dict, f, indent=2)
    print(f"✅ Saved KOL directory ({len(kol_dict)} wallets)")

    # 2. KOL Wallet Extra
    extra_dict = {}
    for filepath in FILES_EXTRA_KOL:
        extra_dict.update(clean_wallet_dict(safe_load_json(filepath)))
    
    with open(FILE_OUT_EXTRA_KOL, "w", encoding="utf-8") as f:
        json.dump(extra_dict, f, indent=2)
    print(f"✅ Saved Extra KOL directory ({len(extra_dict)} wallets)")

    # 3. Non-KOL Wallet Directory
    nk_dict = {}
    for filepath in FILES_NON_KOL:
        nk_dict.update(clean_wallet_dict(safe_load_json(filepath)))

    # Add manual extra wallets
    hardcoded_extras = {
        '0x2bf32c61786b8a7b8035a029a82a23be556de537': 'earningsbay',
        '0x01731b3122d5de9455404311f785224195adf2d8': 'earningsbay',
        '0x13271be8460feee7400b490e31d9f46077799454': 'MEXC deposit',
        "0x87f45335268512cc5593d435e61df4d75b07d2a2": "dokyo-nft-fee",
        "0x3ef3d8ba38ebe18db133cec108f4d14ce00dd9ae": "MERKL",
        "0x000010036c0190e009a000d0fc3541100a07380a": "PARASWAP",
        "0xc1d6d8a58ed72f1bb6bd98b76dec14a7632a4d86": "Rewarder",
        "0xd3d60d22d415ad43b7e64b510d86a30f19b1b12c": "GMX Order vault",
        "0xA86B82dbF32f6a4a4A36462f936038391E2AF457": "Coinbase",
        "0x56d46208a540abf24f2736284bce74cffa3b0eec": "Coinbase",
        "0xcf2b25485213de0ec301042a899e3b4cc08fadbb": "Coinbase",
        "0xd4a5e2f8001469230f447165bbd0c5442e45f8da": "Coinbase",
        "0x4e8464a2bd984d1434434f0e670bb7c90e382351": "Coinbase",
        "0x6754d7917b8a3570da08edd01c1fe1dd7d1fc16a": "Coinbase",
        "0x8818bacf59c76cb99892887812bd2c2b34d243a4": "LAIFU/WAIFU LP wallet",
        "0x57bf7d1a7282851cf6bfddc7e18eba3757f1f79f": "KET-GnosisSafeProxy",
        "0x005f54b1c39b88beb45ccdfac56d19e24f779b54": "SideShift Deposit", 
        "0x05c03cb16cf43f2d3aec001439b092c15883f9d3": "NEXO deposit",
        "0x9270fd46290c1201f3b5e51f4b56698ffa64ef45": "ntf-contract-salvor?",
        "0x0A192FCADE419b293D229d2165d39E5B873ADf1b": "blst-token",
        "0x313c17243cc5b0b4ef43dfb6ee71ebcd3e7ab111": "boithebear",
        "0x95493F4FdF226726D1C0449A14b7b71477582d7F": "ChangeNOW Deposit",
        "0x42df8d86d745b8dc8aaa747b15cfdde42e87269e": "COBO Deposit",
        "0x44404cD47CD199014eC0D7DB4FC86545AEA4762d": "BLUBSWAP",
        "0x1c3fda79a11b692bbce0a597337bef3f0044f8d3": "Coinbase deposit",
        "0x7aa5c727270c7e1642af898e0ea5b85a094c17a1": "ButtonToken"
    }
    nk_dict.update(clean_wallet_dict(hardcoded_extras))

    with open(FILE_OUT_NON_KOL, "w", encoding="utf-8") as f:
        json.dump(nk_dict, f, indent=2)
    print(f"✅ Saved Non-KOL directory ({len(nk_dict)} wallets)\n")

def fetch_and_build_balances():
    """Fetches API data once and builds both user and wallet datasets simultaneously."""
    print("--- Fetching Balances (Single Pass) ---")
    wallet_to_user = safe_load_json(FILE_SUITABLE_WALLETS)
    if not wallet_to_user:
        print(f"❌ '{FILE_SUITABLE_WALLETS}' not found. Aborting fetch.")
        return

    os.makedirs(DIR_BALANCES, exist_ok=True)
    
    per_user_result = {}
    per_wallet_result = {}
    snapshot_time = None

    for wallet, user in wallet_to_user.items():
        print(f"📡 Fetching {wallet} ({user})")
        
        try:
            response = requests.get(BASE_URL.format(wallet=wallet), headers=HEADERS, params=QUERY_PARAMS)
            response.raise_for_status()
            data = response.json()
            balances = data.get("balances", [])
            
            if not snapshot_time and data.get("response_time"):
                snapshot_time = data["response_time"][:13].replace("T", "-")
        except Exception as e:
            print(f"  ❌ Error: {e}")
            continue

        time.sleep(0.2001)  # Rate limiting

        if not balances:
            continue

        # Initialize tracking structures
        u_data = per_user_result.setdefault(user, {"wallets": [], "TOTALVALUE": 0})
        if wallet not in u_data["wallets"]:
            u_data["wallets"].append(wallet)
            
        w_data = {"user": user, "TOTALVALUE": 0, "tokens": {}}
        
        user_value_accum = 0
        wallet_value_accum = 0

        # Process tokens
        for entry in balances:
            try:
                value_usd = float(entry.get("value_usd", 0))
                decimals = int(entry.get("decimals", 18))
                amount = float(entry.get("amount", 0)) / (10 ** decimals)
                symbol = entry.get("symbol", "UNKNOWN")
                address = entry.get("address", "UNKNOWN")
                lowliq = entry.get("low_liquidity", False)
                poolsize = entry.get("pool_size", 0)
            except Exception:
                continue

            if address in WHITELIST:
                lowliq = False
                poolsize = 1001

            if value_usd <= 10 or lowliq or poolsize < 1000:
                continue

            token_key = f"{symbol}:{address}"
            
            # Populate Per-User Data
            u_token = u_data.setdefault(token_key, {"amount": 0, "value": 0})
            u_token["amount"] += round(amount, 4)
            u_token["value"] += round(value_usd, 2)
            user_value_accum += value_usd

            # Populate Per-Wallet Data
            w_token = w_data["tokens"].setdefault(token_key, {"amount": 0, "value": 0})
            w_token["amount"] += round(amount, 4)
            w_token["value"] += round(value_usd, 2)
            wallet_value_accum += value_usd

        # Update totals
        u_data["TOTALVALUE"] = round(u_data["TOTALVALUE"] + user_value_accum, 2)
        w_data["TOTALVALUE"] = round(wallet_value_accum, 2)
        per_wallet_result[wallet] = w_data

    # Generate File Names
    if not snapshot_time:
        snapshot_time = datetime.now().strftime("%Y-%m-%d-%H")
        
    user_file = get_user_balances_outfile(snapshot_time)
    wallet_file = get_wallet_balances_outfile(snapshot_time)

    # Save Files
    with open(user_file, "w") as f:
        json.dump(per_user_result, f, indent=2)
    print(f"✅ Saved Per-User Balances to {user_file}")

    with open(wallet_file, "w") as f:
        json.dump(per_wallet_result, f, indent=2)
    print(f"✅ Saved Per-Wallet Balances to {wallet_file}")


if __name__ == "__main__":
    compile_directories()
    fetch_and_build_balances()