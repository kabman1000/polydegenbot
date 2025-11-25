import json
import os

WALLETS_FILE = "user_wallets.json"

def load_wallets():
    if not os.path.exists(WALLETS_FILE):
        return {}
    try:
        with open(WALLETS_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_wallet(user_id: int, address: str):
    wallets = load_wallets()
    wallets[str(user_id)] = address
    with open(WALLETS_FILE, "w") as f:
        json.dump(wallets, f)

def get_wallet(user_id: int):
    wallets = load_wallets()
    return wallets.get(str(user_id))
