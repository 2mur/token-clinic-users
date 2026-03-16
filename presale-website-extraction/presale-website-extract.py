import csv
import json
import os
import glob
from collections import defaultdict
from bs4 import BeautifulSoup

def extract_standard(file_path, social_domain):
    """Parses standard table layouts for Blub, Ket, and Wink."""
    pairs = []
    if not os.path.exists(file_path):
        print(f"⚠️ Missing file: {file_path}")
        return pairs

    with open(file_path, "r", encoding="utf-8") as file:
        soup = BeautifulSoup(file.read(), "html.parser")

    for row in soup.find_all("tr"):
        social_tag = row.find("a", href=lambda x: x and social_domain in x)
        profile_tag = row.find("a", href=lambda x: x and x.startswith("/profile/"))

        if social_tag and profile_tag:
            # Extract xhandle and address
            xhandle = social_tag["href"].split(f"{social_domain}/")[-1].split('?')[0].strip()
            address = profile_tag["href"].split("/profile/")[-1].strip()
            pairs.append((address, xhandle))
            
    return pairs

def extract_waifu(file_pattern):
    """Parses the specific column layout across multiple Waifu files."""
    pairs = []
    files = glob.glob(file_pattern)
    if not files:
        print(f"⚠️ No files found matching: {file_pattern}")
        return pairs

    for file_path in files:
        with open(file_path, "r", encoding="utf-8") as file:
            soup = BeautifulSoup(file.read(), "html.parser")

        for row in soup.find_all("tr"):
            cols = row.find_all("td")
            if len(cols) >= 3:
                try:
                    text_data = cols[1].get_text(strip=True)
                    if '@' not in text_data:
                        continue
                        
                    _, xhandle = text_data.split('@', 1)
                    xhandle = xhandle.strip()
                    
                    address_tag = cols[2].find("a")
                    if address_tag and "href" in address_tag.attrs:
                        address = address_tag["href"].split("address/")[-1].strip()
                        pairs.append((address, xhandle))
                except Exception:
                    continue # Skip malformed rows safely
    return pairs

def main():
    # Master dictionary to store aggregate user info directly
    user_data = defaultdict(lambda: {
        "wallets": set(),
        "tokens": set()
    })

    input_dir = 'presale-website-extraction/raw-page-data'
    output_dir = 'presale-website-extraction/output-page-data'

    print("Extracting HTML data...")
    # Define extraction tasks
    datasets = {
        "ket": extract_standard(f"{input_dir}/ketsale.txt", "twitter.com"),
        "blub": extract_standard(f"{input_dir}/blub.txt", "twitter.com"),
        "wink": extract_standard(f"{input_dir}/winkwall.txt", "x.com"),
        "waifu": extract_waifu(f"{input_dir}/p*w.txt")
    }

    # Process and aggregate data in memory
    for token, pairs in datasets.items():
        for wallet, xhandle in pairs:
            # Normalize casing to prevent duplicates
            xhandle_clean = xhandle.strip().lower()
            wallet_clean = wallet.strip().lower()

            user_data[xhandle_clean]["wallets"].add(wallet_clean)
            user_data[xhandle_clean]["tokens"].add(token)

        print(f"✅ Extracted {len(pairs)} entries for {token}")

    # Setup local output directory
    os.makedirs(output_dir, exist_ok=True)

    final_rows = []
    json_output = {}

    # Format data for final outputs
    for user, data in user_data.items():
        total_tokens = len(data["tokens"])
        wallet_list_sorted = sorted(list(data["wallets"]))

        # Build CSV row
        final_rows.append([
            user,
            ", ".join(wallet_list_sorted),
            1 if "ket" in data["tokens"] else 0,
            1 if "waifu" in data["tokens"] else 0,
            1 if "blub" in data["tokens"] else 0,
            1 if "wink" in data["tokens"] else 0,
            total_tokens
        ])

        # Build JSON dictionary entry
        json_output[user] = {
            "source-wallets": wallet_list_sorted,
            "ket": "ket" in data["tokens"],
            "waifu": "waifu" in data["tokens"],
            "blub": "blub" in data["tokens"],
            "wink": "wink" in data["tokens"],
            "total_presales": total_tokens
        }

    # Sort CSV rows descending by total token participation
    final_rows.sort(key=lambda x: x[-1], reverse=True)

    # Write combined CSV
    csv_path = os.path.join(output_dir, "blub-ket-wink-waifu-presale-wallets.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["user", "wallets", "ket", "waifu", "blub", "wink", "total_tokens"])
        writer.writerows(final_rows)
    print(f"\n✅ Saved combined CSV to {csv_path}")

    # Write combined JSON
    json_path = os.path.join(output_dir, "blub-ket-wink-waifu-presale-wallets.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_output, f, indent=2)
    print(f"✅ Saved combined JSON to {json_path}")

if __name__ == "__main__":
    main()