import os
import httpx
from typing import Optional, Dict, Any

POLY_API = os.getenv('POLYMARKET_API', 'https://clob.polymarket.com')
# Note: Polymarket CLOB API requires API Key/Secret/Passphrase for trading,
# but for this MVP we are generating unsigned transactions for the user to sign.
# The CTF Exchange contract interaction is complex.
# For MVP, we will simulate the "build transaction" step or use a simplified proxy approach.

# CTF Exchange (Polygon)
CTF_EXCHANGE = "0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E"
USDC_ADDRESS = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"

def resolve_market(query: str) -> Optional[Dict[str, Any]]:
    """
    Search for a market by query string.
    """
    # Using the Gamma API (Polymarket's indexer) is often better for search
    # But let's stick to the CLOB API or Gamma if available.
    # Gamma URL: https://gamma-api.polymarket.com/events?q=...
    
    url = "https://gamma-api.polymarket.com/events"
    params = {"q": query, "limit": 5, "closed": "false"}
    
    try:
        r = httpx.get(url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        if not data or len(data) == 0:
            return None
        
        # Return the first event's first market (simplified)
        event = data[0]
        if "markets" in event and len(event["markets"]) > 0:
            market_data = event["markets"][0]
            print(f"DEBUG: Market data keys: {market_data.keys()}")
            print(f"DEBUG: clobTokenIds: {market_data.get('clobTokenIds')}")
            
            return {
                "id": market_data["id"],
                "question": event["title"],
                "outcomes": market_data["outcomes"],
                "conditionId": market_data["conditionId"],
                "clobTokenIds": market_data.get("clobTokenIds", []),
                "slug": event["slug"]
            }
        return None
    except Exception as e:
        print(f"Polymarket Search Error: {e} type: {type(e)}")
        import traceback
        traceback.print_exc()
        return None

def get_trending_market() -> Optional[Dict[str, Any]]:
    """
    Fetch the top trending market by volume.
    """
    url = "https://gamma-api.polymarket.com/events"
    # Sort by volume to get trending events
    # Fetch top 10 to give variety
    params = {"limit": 10, "active": "true", "closed": "false", "order": "volume", "ascending": "false"}
    
    try:
        r = httpx.get(url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        
        if not data or len(data) == 0:
            return None
            
        # Filter for "Degen" friendly markets (Crypto, Politics, Pop Culture)
        # And avoid "Boring" ones (Fed Rates, generic stats)
        interesting_events = []
        for e in data:
            title = e['title'].lower()
            if any(x in title for x in ['fed', 'interest rate', 'cpi', 'inflation']):
                continue # Skip boring macro stuff
            interesting_events.append(e)
            
        # If we filtered everything out, just use the top one
        if not interesting_events:
            interesting_events = [data[0]]
            
        import random
        event = random.choice(interesting_events)
        
        if "markets" in event and len(event["markets"]) > 0:
            # Find the main market (usually the first one or the one with highest volume)
            market = event["markets"][0]
            
            # Calculate simple trend (mock for MVP as historical data needs another endpoint)
            # We'll use the current probability as a "trend" indicator
            # e.g. "Trump Yes is trading at 60c"
            outcome_prices = eval(market.get("outcomePrices", "['0', '0']")) # It comes as string sometimes
            yes_price = float(outcome_prices[0]) if len(outcome_prices) > 0 else 0.5
            
            return {
                "id": market["id"],
                "question": event["title"],
                "outcomes": market["outcomes"],
                "slug": event["slug"],
                "volume": event.get("volume", "0"),
                "yes_price": yes_price,
                "clobTokenIds": market.get("clobTokenIds", [])
            }
        return None
    except Exception as e:
        print(f"Trending Market Error: {e}")
        return None

def build_approve_tx(amount_usdc: float, user_wallet: str) -> Dict[str, Any]:
    """
    Builds a transaction to approve the CTF Exchange to spend USDC.
    """
    # ERC20 Approve ABI (simplified)
    # Function: approve(address spender, uint256 amount)
    # Selector: 0x095ea7b3
    
    amount_wei = int(amount_usdc * 1e6) # USDC has 6 decimals
    
    # Padding to 32 bytes
    spender_padded = CTF_EXCHANGE[2:].zfill(64)
    amount_padded = hex(amount_wei)[2:].zfill(64)
    
    data = f"0x095ea7b3{spender_padded}{amount_padded}"
    
    return {
        "to": USDC_ADDRESS,
        "from": user_wallet,
        "data": data,
        "value": "0",
        "chainId": 137
    }

def build_order_tx(market_id: str, side: str, amount_usdc: float, user_wallet: str, token_id: str = None) -> Dict[str, Any]:
    """
    Builds the EIP-712 Typed Data for a Polymarket Order.
    This is what the user signs.
    """
    import time
    
    # Amoy CTF Exchange
    # CTF_EXCHANGE_AMOY = "0xdFE02Eb6733538f8Ea35D585af8DE5958AD99E40"
    # For MVP we default to Mainnet address in the domain, but user can switch.
    # Ideally we pass chain_id.
    
    # EIP-712 Domain
    domain = {
        "name": "CTF Exchange",
        "version": "1",
        "chainId": 137, # Default to Polygon Mainnet
        "verifyingContract": CTF_EXCHANGE
    }
    
    # Order Types
    types = {
        "EIP712Domain": [
            {"name": "name", "type": "string"},
            {"name": "version", "type": "string"},
            {"name": "chainId", "type": "uint256"},
            {"name": "verifyingContract", "type": "address"},
        ],
        "Order": [
            {"name": "salt", "type": "uint256"},
            {"name": "maker", "type": "address"},
            {"name": "signer", "type": "address"},
            {"name": "taker", "type": "address"},
            {"name": "tokenId", "type": "uint256"},
            {"name": "makerAmount", "type": "uint256"},
            {"name": "takerAmount", "type": "uint256"},
            {"name": "expiration", "type": "uint256"},
            {"name": "nonce", "type": "uint256"},
            {"name": "feeRateBps", "type": "uint256"},
            {"name": "side", "type": "uint8"},
            {"name": "signatureType", "type": "uint8"},
        ]
    }
    
    # Order Values
    # Side: 0 = Buy, 1 = Sell
    side_int = 0 if side.upper() == "BUY" else 1
    
    # Amounts (USDC has 6 decimals)
    amount_wei = int(amount_usdc * 1e6)
    
    # Token ID (Must be passed)
    if not token_id:
        token_id = "0" # Placeholder
    
    # Clean and parse token_id (it might come as a string)
    try:
        if isinstance(token_id, str):
            # Remove quotes if present
            token_id = token_id.strip('"').strip("'")
        token_id_int = int(token_id)
    except (ValueError, TypeError):
        print(f"Warning: Invalid token_id '{token_id}', using 0")
        token_id_int = 0
        
    import random
    salt = random.randint(0, 2**256 - 1)
    
    message = {
        "salt": salt,
        "maker": user_wallet,
        "signer": user_wallet, # User signs for themselves
        "taker": "0x0000000000000000000000000000000000000000", # Open order
        "tokenId": token_id_int,
        "makerAmount": amount_wei,
        "takerAmount": 0, # Limit order? For market buy we might need to estimate. 
                          # For MVP, we'll set it to 0 (Limit) or fetch price?
                          # Actually for a "Buy" order (Maker is buying Outcome with USDC),
                          # makerAmount is USDC. takerAmount is Outcome Tokens.
                          # We need a price.
                          # For MVP, let's just return the structure.
        "expiration": int(time.time()) + 300, # 5 mins
        "nonce": 0, # Need to fetch nonce from CLOB API? Or random?
        "feeRateBps": 0,
        "side": side_int,
        "signatureType": 0 # EOA
    }
    
    return {
        "domain": domain,
        "types": types,
        "message": message,
        "primaryType": "Order"
    }
