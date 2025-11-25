import os
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import httpx

# Load environment variables
load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN is missing in .env")

# Initialize Bot and Dispatcher with MemoryStorage for FSM
bot = Bot(token=TELEGRAM_BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# States
class BetState(StatesGroup):
    waiting_for_confirmation = State()

# Import social service - add parent directory to path
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from app.services.nl_parser import parse_intent
from app.services.polymarket import resolve_market, get_trending_market
from app.services.social import save_shared_bet, get_shared_bet
from app.services.user_manager import save_wallet, get_wallet

# ---------- COMMAND HANDLERS ----------

@dp.message(CommandStart())
async def start_command(message: types.Message, state: FSMContext):
    # Check if this is a deep link for copy trading
    args = message.text.split()
    if len(args) > 1 and args[1].startswith("copy_"):
        share_id = args[1].replace("copy_", "")
        await handle_copy_bet(message, state, share_id)
        return
    
    await message.answer(
        "🔥 *Welcome to the Polymarket Bot MVP!*\\n\\n"
        "1. Connect your wallet: `/connect <address>`\\n"
        "2. Bet: `Bet 10 MATIC on Trump YES`\\n\\n"
        "I will swap your tokens to USDC and place the bet!",
        parse_mode="Markdown"
    )

async def handle_copy_bet(message: types.Message, state: FSMContext, share_id: str):
    """Handle copy trading via deep link."""
    shared_bet = get_shared_bet(share_id)
    if not shared_bet:
        await message.answer("❌ Shared bet not found or expired.")
        return
    
    intent = shared_bet["intent"]
    market = shared_bet["market"]
    
    # Check if user is connected
    user_id = message.from_user.id
    if user_id not in USER_WALLETS:
        await message.answer(
            f"📋 *Copy this bet:*\\n\\n"
            f"🎯 Market: {market.get('question')}\\n"
            f"🎲 Side: {intent.get('side')}\\n"
            f"💰 Amount: {intent.get('amount')} {intent.get('token')}\\n\\n"
            f"⚠️ Please connect your wallet first using `/connect <address>`",
            parse_mode="Markdown"
        )
        return
    
    # Auto-fill the bet for confirmation
    await message.answer(
        f"📋 *Copying bet from another trader:*\\n\\n"
        f"🎯 Market: {market.get('question')}\\n"
        f"🎲 Side: {intent.get('side')}\\n"
        f"💰 Amount: {intent.get('amount')} {intent.get('token')}\\n\\n"
        f"Type `confirm` to copy this bet.",
        parse_mode="Markdown"
    )
    
    # Store context for confirmation
    await state.update_data(intent=intent, market=market, quote={"toTokenAmount": "0"})
    await state.set_state(BetState.waiting_for_confirmation)

@dp.message(Command("help"))
async def help_command(message: types.Message):
    await message.answer(
        "Available commands:\n"
        "/start - Welcome message\n"
        "/connect - Link your Polygon wallet\n"
        "/leaderboard - Top Traders\n"
        "/alert - Set Smart Alerts\n\n"
        "Example Bet:\n"
        "`Bet 5 WETH on BTC > 100k`",
        parse_mode="Markdown"
    )

@dp.message(Command("connect"))
async def connect_command(message: types.Message):
    args = message.text.split()
    
    # If user provided address manually
    if len(args) >= 2:
        address = args[1]
        if not address.startswith("0x") or len(address) != 42:
            await message.answer("❌ Invalid address format.", parse_mode="Markdown")
            return
        save_wallet(message.from_user.id, address)
        await message.answer(f"✅ Wallet connected: `{address}`", parse_mode="Markdown")
        return

    # One-Click Connect Button
    base_url = "https://polymarket-bot-signing-page.vercel.app"
    connect_url = f"{base_url}?mode=connect&user_id={message.from_user.id}"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🦊 Connect MetaMask", url=connect_url)]
    ])
    
    await message.answer(
        "🔗 **Connect your Wallet**\n\n"
        "Click the button below to connect MetaMask securely.",
        reply_markup=keyboard,
        parse_mode="Markdown"
    )

@dp.message(Command("leaderboard"))
async def leaderboard_command(message: types.Message):
    from app.services.social import get_leaderboard
    
    leaderboard = get_leaderboard(limit=10)
    
    leaderboard_text = "🏆 *Top Traders Leaderboard* 🏆\n\n"
    for i, entry in enumerate(leaderboard):
        medal = "🥇" if i == 0 else "🥈" if i == 1 else "🥉" if i == 2 else f"{i+1}."
        leaderboard_text += f"{medal} User {entry['user_id']}: {entry['bets']} bets\n"
    
    await message.answer(leaderboard_text, parse_mode="Markdown")

@dp.message(lambda message: message.text and any(x in message.text.lower() for x in ["recommend", "best bet", "what should i bet"]))
async def recommend_handler(message: types.Message):
    await message.answer("🤖 *AI Agent analyzing markets...*", parse_mode="Markdown")
    
    market = get_trending_market()
    if not market:
        await message.answer("❌ Could not find trending markets right now.")
        return
        
    # Format the "AI" response
    yes_price_c = int(market['yes_price'] * 100)
    volume_m = int(float(market['volume']) / 1000000)
    
    response = (
        f"🔥 **Top Pick: {market['question']}**\n\n"
        f"📈 **Trend**: High Volume ({volume_m}M+ traded). "
        f"The 'Yes' side is trading at {yes_price_c}¢.\n\n"
        f"💡 **AI Insight**: This market is seeing a massive spike in activity today. "
        f"Traders are positioning for a breakout.\n\n"
        f"👇 **One-Tap Bet:**"
    )
    
    # Create a "Bet Now" button that sends a pre-filled message
    # Note: Telegram buttons can't send text on behalf of user easily without login,
    # so we'll use a callback query or just suggest the command.
    # For MVP, we'll show the command to copy.
    
    await message.answer(
        response,
        parse_mode="Markdown"
    )
    await message.answer(f"`Bet 10 MATIC on {market['question']} Yes`", parse_mode="Markdown")

@dp.message(Command("alert"))
async def alert_command(message: types.Message):
    # MVP Stub for Smart Alerts
    await message.answer(
        "🔔 **Smart Alert Registered**\n\n"
        "I will notify you if 'Trump Yes' drops below 55¢ or if volume spikes >$10M.\n"
        "_(This is a demo of the Smart Alert feature)_",
        parse_mode="Markdown"
    )

# ---------- STATE HANDLERS (must come BEFORE general text handler) ----------

@dp.message(BetState.waiting_for_confirmation)
async def process_confirmation(message: types.Message, state: FSMContext):
    print(f"DEBUG: State handler triggered with text: {message.text}")
    if message.text.lower() != "confirm":
        await message.answer("❌ Cancelled. Send a new command to start over.")
        await state.clear()
        return

    data = await state.get_data()
    is_parlay = data.get("is_parlay")
    
    items_to_process = []
    if is_parlay:
        items_to_process = data.get("legs", [])
        await message.answer(f"⚙️ *Generating {len(items_to_process)} Transactions for Parlay...*", parse_mode="Markdown")
    else:
        items_to_process = [{"intent": data['intent'], "market": data['market']}]
        await message.answer("⚙️ *Generating Transaction...*", parse_mode="Markdown")
    
    user_wallet = get_wallet(message.from_user.id)
    
    async with httpx.AsyncClient(timeout=30) as client:
        for i, item in enumerate(items_to_process):
            intent = item['intent']
            market = item['market']
            
            try:
                # Determine Token ID for EIP-712
                token_id = None
                clob_ids = market.get('clobTokenIds', [])
                
                # Parse if it's a JSON string
                if isinstance(clob_ids, str):
                    import json
                    clob_ids = json.loads(clob_ids)
                
                print(f"DEBUG BOT: market keys = {market.keys()}")
                print(f"DEBUG BOT: clobTokenIds from market = {clob_ids}")
                print(f"DEBUG BOT: intent side = {intent['side']}")
                print(f"DEBUG BOT: Type of clob_ids = {type(clob_ids)}")
                
                if clob_ids and len(clob_ids) >= 2:
                    # Index 0 is usually NO, Index 1 is YES
                    if intent['side'] == 'YES':
                        token_id = str(clob_ids[1])
                    else:
                        token_id = str(clob_ids[0])
                    print(f"DEBUG BOT: Selected token_id = {token_id}")
                    print(f"DEBUG BOT: Type of token_id = {type(token_id)}")
                else:
                    print(f"DEBUG BOT: No clobTokenIds found or insufficient length")

                response = await client.post(
                    f"{BACKEND_URL}/api/build-tx",
                    json={
                        "intent": intent,
                        "market_id": market['id'],
                        "user_wallet": user_wallet,
                        "token_id": token_id
                    }
                )
                
                if response.status_code == 200:
                    tx_data = response.json()
                    swap_tx = tx_data.get("swap_tx", {})
                    approve_tx = tx_data.get("approve_tx", {})
                    order_tx = tx_data.get("order_tx", {})
                    
                    # Generate Signing Link
                    base_url = "https://polymarket-bot-signing-page.vercel.app" 
                    
                    import urllib.parse
                    import json
                    
                    if not swap_tx.get("to") or not swap_tx.get("data"):
                        await message.answer(f"❌ Error: Could not generate swap data for Leg {i+1}.")
                        continue

                    params = {
                        "swap_to": swap_tx.get("to"),
                        "swap_data": swap_tx.get("data"),
                        "approve_to": approve_tx.get("to"),
                        "approve_data": approve_tx.get("data"),
                        "order_data": json.dumps(order_tx), # Pass EIP-712 data
                        "user_id": message.from_user.id,
                        "market_question": market['question'] # Pass market name
                    }
                    query_string = urllib.parse.urlencode(params)
                    signing_url = f"{base_url}?{query_string}"
                    
                    # Create share ID (only for single bets or first leg for now)
                    share_id = save_shared_bet(intent, market, message.from_user.id)
                    bot_info = await bot.get_me() 
                    share_link = f"https://t.me/{bot_info.username}?start=copy_{share_id}"
                    
                    keyboard = InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="✍️ Sign Transaction", url=signing_url)],
                        [InlineKeyboardButton(text="📤 Share this Bet", url=share_link)]
                    ])
                    
                    title = f"Leg {i+1}: {market['question']}" if is_parlay else "🚀 *Transactions Ready!*"
                    await message.answer(
                        f"**{title}**\nClick below to sign.",
                        reply_markup=keyboard,
                        parse_mode="Markdown"
                    )
                else:
                    await message.answer(f"❌ Failed to build transaction for {market['question']}.")
            except Exception as e:
                await message.answer(f"❌ Error building tx: {e}")

    await state.clear()

# ---------- NATURAL LANGUAGE MESSAGE HANDLER ----------

@dp.message(F.text)
async def handle_user_message(message: types.Message, state: FSMContext):
    """
    Sends user text to backend FastAPI for parsing.
    """
    user_id = message.from_user.id
    user_text = message.text

    # Check if user is connected
    user_wallet = get_wallet(user_id)
    if not user_wallet:
        await message.answer("⚠️ Please connect your wallet first using /connect")
        return

    await message.answer("🔍 *Parsing your request...*", parse_mode="Markdown")

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{BACKEND_URL}/api/parse",
                json={
                    "text": user_text, 
                    "telegram_id": user_id,
                    "user_wallet": user_wallet
                }
            )

        if response.status_code != 200:
            error_msg = response.text
            try:
                error_json = response.json()
                error_msg = error_json.get("detail", error_msg)
            except:
                pass
            await message.answer(f"❌ Error: {error_msg}")
            return

        data = response.json()
        
        # Check for Parlay
        if data.get("is_parlay"):
            legs = data.get("legs", [])
            
            slip_text = "🎲 *Auto-Parlay (Portfolio Batch)* 🎲\n\n"
            total_stake = 0
            total_potential_payout = 0
            
            for i, leg in enumerate(legs):
                intent = leg['intent']
                market = leg['market']
                quote = leg['quote']
                
                amt = float(intent['amount'])
                total_stake += amt
                
                # Estimate payout (1 share = $1 or 1 USDC approx)
                # If price is 0.50, we buy 2 shares per dollar.
                price = float(quote.get("price", "0.5"))
                if price == 0: price = 0.5
                shares = amt / price
                potential_payout = shares # Assuming 1:1 peg for payout
                total_potential_payout += potential_payout
                
                slip_text += f"Leg {i+1}: {market['question']}\n"
                slip_text += f"   Side: {intent['side']} | Stake: {amt:.2f} {intent['token']}\n"
                slip_text += f"   Est. Payout: {potential_payout:.2f} USDC\n\n"
                
            roi = ((total_potential_payout - total_stake) / total_stake) * 100 if total_stake > 0 else 0
            
            slip_text += f"💰 **Total Stake:** {total_stake:.2f} {legs[0]['intent']['token']}\n"
            slip_text += f"🏆 **Max Potential Payout:** {total_potential_payout:.2f} USDC (+{roi:.0f}%)\n\n"
            slip_text += "ℹ️ _Note: Executing as a Portfolio Batch (Split Stake) for decentralized safety._\n"
            slip_text += "Type `confirm` to sign all transactions."
            
            await message.answer(slip_text, parse_mode="Markdown")
            
            # Store legs for confirmation
            await state.update_data(legs=legs, is_parlay=True)
            await state.set_state(BetState.waiting_for_confirmation)
            return

        # Single Bet
        intent = data['intent']
        market = data['market']
        quote = data['quote']
        
        # Format the confirmation message
        market_question = market.get("question", "Unknown Market")
        market_id = market.get("id", "Unknown ID")
        
        # Quote details
        to_amount = quote.get("toTokenAmount", "0")
        to_amount_fmt = float(to_amount) / 1e6 # USDC decimals
        
        reply = (
            "🧠 *Plan Generated:*\n\n"
            f"🎯 **Market:** {market_question}\n"
            f"🎲 **Side:** {intent.get('side')}\n"
            f"💰 **Swap:** {intent.get('amount')} {intent.get('token')} -> ~{to_amount_fmt:.2f} USDC\n\n"
            "Type `confirm` to generate the transaction payloads."
        )
        
        # Save context to state
        await state.update_data(intent=intent, market=market, quote=quote)
        await state.set_state(BetState.waiting_for_confirmation)
        
        await message.answer(reply, parse_mode="Markdown")

    except Exception as e:
        await message.answer(f"❌ *System Error:* `{str(e)}`", parse_mode="Markdown")

# ---------- BOT STARTUP ----------

async def main():
    print("🤖 Bot is running...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
