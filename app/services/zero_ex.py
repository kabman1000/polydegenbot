import os
import httpx
from typing import Optional, Dict, Any

from dotenv import load_dotenv
load_dotenv()

ZERO_EX_API_BASE = "https://api.0x.org"
ZERO_EX_API_KEY = os.getenv("ZERO_EX_API_KEY")

# Polygon Token Addresses
TOKEN_ADDRS = {
    'USDC': '0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174', # USDC.e (Bridged)
    'USDC.e': '0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174',
    'USDC_NATIVE': '0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359',
    'WETH': '0x7ceB23fD6bC0adD59E62ac25578270cFf1b9f619',
    'WMATIC': '0x0d500B1d8E8eF31E21C99d1Db9A6444d3ADf1270',
    'MATIC': '0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE', # Native MATIC
    'WBTC': '0x1BFD67037B42CfDJ6271070BDC7D63434392122',
    'SHIB': '0x6f8a06447Ff6FcF75d803135a7de15CE88C1d4ec', 
    'QUICK': '0x831753DD7087CaC61aB5644b308642cc1c33Dc13'
}

TOKEN_DECIMALS = {
    'USDC': 6,
    'USDC.e': 6,
    'USDC_NATIVE': 6,
    'WETH': 18,
    'WMATIC': 18,
    'MATIC': 18,
    'WBTC': 8,
    'SHIB': 18,
    'QUICK': 18
}

def get_token_address(token_symbol: str) -> Optional[str]:
    return TOKEN_ADDRS.get(token_symbol.upper())

def get_token_decimals(token_symbol: str) -> int:
    return TOKEN_DECIMALS.get(token_symbol.upper(), 18)

def get_swap_quote(from_token: str, to_token: str, amount: float, user_address: str, slippage=0.01) -> Dict[str, Any]:
    """
    Get a firm quote from 0x API.
    """
    from_addr = get_token_address(from_token)
    to_addr = get_token_address(to_token)
    
    if not from_addr or not to_addr:
        raise ValueError(f"Unsupported token: {from_token} or {to_token}")

    decimals = get_token_decimals(from_token)
    amount_wei = int(amount * (10 ** decimals))
    
    url = f"{ZERO_EX_API_BASE}/swap/allowance-holder/quote"
    
    params = {
        "chainId": "137", # Polygon
        "sellToken": from_addr,
        "buyToken": to_addr,
        "sellAmount": str(amount_wei),
        "taker": user_address,
        "slippagePercentage": str(slippage)
    }
    
    headers = {
        "0x-api-key": ZERO_EX_API_KEY or "",
        "0x-version": "v2"
    }

    try:
        r = httpx.get(url, params=params, headers=headers, timeout=15)
        r.raise_for_status()
        return r.json()
    except httpx.HTTPStatusError as e:
        print(f"0x API Error: {e.response.text}")
        raise e
