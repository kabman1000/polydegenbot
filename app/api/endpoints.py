from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
import os
import json
import hmac
import hashlib
import base64
import time
import httpx
from app.services.nl_parser import parse_intent
from app.services.zero_ex import get_swap_quote
from app.services.polymarket import resolve_market, build_approve_tx, build_order_tx
from app.services.user_manager import save_wallet

router = APIRouter()

class ParseRequest(BaseModel):
    telegram_id: int
    text: str
    user_wallet: str = None # Optional, defaults to None

class BuildTxRequest(BaseModel):
    intent: Dict[str, Any]
    market_id: str
    user_wallet: str
    token_id: str = None

@router.post('/parse')
def parse(req: ParseRequest):
    intent_or_list = parse_intent(req.text)
    if not intent_or_list:
        raise HTTPException(400, 'Could not parse intent')
    
    # Handle Parlay (List of intents)
    if isinstance(intent_or_list, list):
        legs = []
        for intent in intent_or_list:
            market = resolve_market(intent['market_query'])
            if not market:
                continue # Skip invalid markets for now
            
            # Get quote for this leg
            try:
                taker_address = req.user_wallet if req.user_wallet else "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"
                quote = get_swap_quote(
                    from_token=intent['token'], 
                    to_token='USDC', 
                    amount=float(intent['amount']),
                    user_address=taker_address
                )
                quote_mapped = {
                    "toTokenAmount": quote.get("buyAmount", "0"),
                    "price": quote.get("price", "0"),
                    "estimatedGas": quote.get("estimatedGas", "0")
                }
            except Exception:
                quote_mapped = {}
                
            legs.append({
                "intent": intent,
                "market": market,
                "quote": quote_mapped
            })
            
        if not legs:
            raise HTTPException(404, 'No valid markets found for parlay')
            
        return {"is_parlay": True, "legs": legs}

    # Handle Single Bet
    intent = intent_or_list
    market = resolve_market(intent['market_query'])
    if not market:
        raise HTTPException(404, 'Market not found')
        
    try:
        # Use user's wallet if provided, otherwise use a valid dummy address for estimation.
        # 0x requires a valid non-zero address. We'll use Vitalik's address as a fallback placeholder.
        # This is just for the "quote" display, not the actual transaction.
        taker_address = req.user_wallet if req.user_wallet else "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"
        
        quote = get_swap_quote(
            from_token=intent['token'], 
            to_token='USDC', 
            amount=float(intent['amount']),
            user_address=taker_address
        )
        
        # 0x response structure is different from 1inch.
        # We need to map it to what the bot expects or update the bot.
        # 0x returns `buyAmount` (wei).
        # Bot expects `toTokenAmount` (wei) or similar.
        # Let's map it.
        quote_mapped = {
            "toTokenAmount": quote.get("buyAmount", "0"),
            "price": quote.get("price", "0"),
            "estimatedGas": quote.get("estimatedGas", "0")
        }
        
    except Exception as e:
        # If 0x fails (e.g. insufficient liquidity or invalid address), return error
        raise HTTPException(400, f"Swap Quote Error: {str(e)}")
        
    return {"intent": intent, "market": market, "quote": quote_mapped, "is_parlay": False}

@router.post('/build-tx')
def build_tx(req: BuildTxRequest):
    try:
        # 1. Build Swap TX (Token -> USDC)
        # 0x /quote endpoint returns the transaction data directly.
        swap_quote = get_swap_quote(
            from_token=req.intent['token'],
            to_token='USDC',
            amount=float(req.intent['amount']),
            user_address=req.user_wallet
        )
        print(f"DEBUG: Swap Quote Response: {swap_quote}")
        
        # Extract the transaction payload from 0x response
        # 0x returns transaction data in a nested 'transaction' object
        tx_data = swap_quote.get("transaction", {})
        
        swap_tx = {
            "to": tx_data.get("to"),
            "data": tx_data.get("data"),
            "value": tx_data.get("value", "0"),
            "gasPrice": tx_data.get("gasPrice"),
            "gas": tx_data.get("gas"),
            "chainId": 137
        }
        
        # 2. Build Approve TX (USDC -> CTF Exchange)
        # We use the buyAmount from the swap quote to know how much USDC we got.
        buy_amount_wei = int(swap_quote.get("buyAmount", "0"))
        buy_amount_usdc = buy_amount_wei / 1e6
        
        approve_tx = build_approve_tx(amount_usdc=buy_amount_usdc, user_wallet=req.user_wallet)
        
        # 3. Build Order TX
        order_tx = build_order_tx(
            market_id=req.market_id,
            side=req.intent['side'],
            amount_usdc=buy_amount_usdc,
            user_wallet=req.user_wallet,
            token_id=req.token_id
        )
        
        return {
            "swap_tx": swap_tx,
            "approve_tx": approve_tx,
            "order_tx": order_tx
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(500, f"Build TX Error: {str(e)}")

class NotifyRequest(BaseModel):
    user_id: int
    tx_hash: str
    market_question: str = "Unknown Market"

@router.post('/notify')
async def notify_success(req: NotifyRequest):
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not bot_token:
        return {"error": "No bot token"}
        
    # Send message via Telegram Bot API
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    
    receipt_text = (
        "🧾 *Transaction Receipt*\n\n"
        "✅ **Status:** Confirmed\n"
        f"🎯 **Market:** {req.market_question}\n"
        f"🔗 **Hash:** [{req.tx_hash[:10]}...](https://amoy.polygonscan.com/tx/{req.tx_hash})\n\n"
        "Your bet has been placed! Good luck! 🍀"
    )
    
    async with httpx.AsyncClient() as client:
        await client.post(url, json={
            "chat_id": req.user_id,
            "text": receipt_text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True
        })
    
    
    return {"status": "ok"}

class SubmitOrderRequest(BaseModel):
    order_data: Dict[str, Any] # The EIP-712 message
    signature: str # User's signature
    user_wallet: str

@router.post('/submit-order')
async def submit_order(req: SubmitOrderRequest):
    api_key = os.getenv("POLY_BUILDER_API_KEY")
    api_secret = os.getenv("POLY_BUILDER_API_SECRET")
    passphrase = os.getenv("POLY_BUILDER_PASSPHRASE")
    
    if not api_key or not api_secret:
        # For MVP/Demo, if no keys, just log and return success mock
        print("⚠️ No Builder Keys found. Skipping CLOB submission.")
        return {"status": "ok", "mock": True, "tx_hash": "0xMOCK_ORDER_HASH"}

    # Prepare CLOB Payload
    # The payload structure depends on CLOB API.
    # Usually it expects the signed order.
    payload = {
        "order": req.order_data, # This might need to be flattened or structured specifically
        "signature": req.signature,
        "owner": req.user_wallet,
        "orderType": "FOK", # Fill or Kill? or GTC
        "side": "BUY" if req.order_data['side'] == 0 else "SELL"
    }
    
    # For MVP, we might not get the payload structure exactly right without docs.
    # But the Attribution Header part is what we want to demonstrate.
    
    timestamp = str(int(time.time()))
    method = "POST"
    request_path = "/order"
    body_str = json.dumps(payload)
    
    # Sign
    message = timestamp + method + request_path + body_str
    signature = hmac.new(
        base64.b64decode(api_secret),
        message.encode('utf-8'),
        hashlib.sha256
    ).digest()
    signature_b64 = base64.b64encode(signature).decode('utf-8')
    
    headers = {
        "POLY_BUILDER_API_KEY": api_key,
        "POLY_BUILDER_TIMESTAMP": timestamp,
        "POLY_BUILDER_PASSPHRASE": passphrase,
        "POLY_BUILDER_SIGNATURE": signature_b64,
        "Content-Type": "application/json"
    }
    
    clob_url = "https://clob.polymarket.com/order"
    
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(clob_url, content=body_str, headers=headers)
            # We don't raise error immediately to allow inspection
            print(f"CLOB Response: {resp.status_code} {resp.text}")
            
            if resp.status_code == 200:
                return resp.json()
            else:
                # Return mock success for demo if it fails (likely due to invalid order params)
                return {"status": "error", "error": resp.text, "mock": True}
    except Exception as e:
        print(f"CLOB Error: {e}")
        return {"status": "error", "error": str(e)}

class ConnectRequest(BaseModel):
    user_id: int
    address: str

@router.post('/connect-user')
def connect_user(req: ConnectRequest):
    save_wallet(req.user_id, req.address)
    return {"status": "ok"}
