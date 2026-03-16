'''
The Activity API provides a realtime feed of onchain activity for any EVM address. 
The newest activity is returned first and includes the following activity types:

send - Outgoing transfers of tokens or native assets
receive - Incoming transfers of tokens or native assets
mint - Token minting activities
burn - Token burning activities
swap - Token swaps and exchanges
approve - Token approval transactions
call - Generic contract interactions that don’t fall into the above categories

Each activity includes detailed information such as:

Native token transfers
ERC20 token transfers with metadata (symbol, decimals)
ERC721 (NFT) transfers with token IDs
Contract interactions with decoded function calls

Activities are mostly indexed events. There are, of course, 
no events for native token transfers (wen 7708?). 
We do have a heuristic to catch very simple native token transfers, 
where the native token transfer is the entirety of the transaction, 
but unfortunately we don’t currently catch native token transfers that happen within internal txns.
'''

import os
import json
import requests
from dotenv import load_dotenv
load_dotenv() 

# 🔧 CONFIGURATION
API_KEY = os.getenv("DUNE_SIM_API")
HEADERS = {"X-Sim-Api-Key": API_KEY}

# Using AVAX chain ID based on your previous scripts. 
# Remove the params block in the request if you want all chains.
CHAIN_ID = 43114  
QUERY_PARAMS = {"chain_ids": str(CHAIN_ID)} 

def fetch_and_inspect_activity(address, label):
    """Fetches activity for an address and saves it locally for inspection."""
    url = f"https://api.sim.dune.com/v1/evm/activity/{address}"
    print(f"\n📡 Fetching {label} activity for: {address}")
    
    response = requests.get(url, headers=HEADERS, params=QUERY_PARAMS)
    
    if response.status_code == 200:
        data = response.json()
        activity_list = data.get("activity", [])
        
        # Save the full payload to a local JSON file for deep inspection
        filename = f"sample_activity_{label}.json"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            
        print(f"✅ Success! Saved {len(activity_list)} records to {filename}")
        
        # Print just the first record to the console to see the schema
        if activity_list:
            print(f"\n--- Preview of Record #1 for {label} ---")
            print(json.dumps(activity_list[0], indent=2))
        else:
            print("⚠️ Response was successful, but the activity list is empty.")
            
    else:
        print(f"❌ API Error {response.status_code}: {response.text}")

if __name__ == "__main__":
    print("Dune Activity Data Inspector")
    print("-" * 30)
    
    wallet_address = "0x6132596d659af46441a76f02068f64122e7a2230"
    token_address = "0xAcFb898Cff266E53278cC0124fC2C7C94C8cB9a5"
    
    if wallet_address:
        fetch_and_inspect_activity(wallet_address, "wallet")
        
    if token_address:
        fetch_and_inspect_activity(token_address, "token")