import secrets
import base64
from eth_account import Account

def generate_builder_keys():
    """
    Generates a new set of Builder Keys for Polymarket.
    """
    # 1. API Key (UUID-like or random string)
    api_key = secrets.token_urlsafe(32)
    
    # 2. API Secret (Base64 encoded random bytes)
    api_secret = base64.b64encode(secrets.token_bytes(32)).decode('utf-8')
    
    # 3. Passphrase (Random string)
    passphrase = secrets.token_urlsafe(16)
    
    print("🔑 **NEW BUILDER KEYS GENERATED** 🔑")
    print("-----------------------------------")
    print(f"POLY_BUILDER_API_KEY={api_key}")
    print(f"POLY_BUILDER_API_SECRET={api_secret}")
    print(f"POLY_BUILDER_PASSPHRASE={passphrase}")
    print("-----------------------------------")
    print("⚠️  SAVE THESE IN YOUR .env FILE IMMEDIATELY!")
    print("⚠️  DO NOT SHARE THESE KEYS WITH ANYONE.")

if __name__ == "__main__":
    generate_builder_keys()
