# Polymarket Telegram Bot MVP - Codebase Summary

## 🏗 Architecture
The project is a **hybrid Telegram Bot + Web dApp** system designed to bridge Web2 messaging with Web3 DeFi interactions.

### Core Components
1.  **Telegram Bot (`app/bot/telegram_bot.py`)**:
    *   **Framework**: `aiogram` (Python).
    *   **Role**: The primary user interface. Handles natural language input, commands, and user notifications.
    *   **Key Features**:
        *   **Natural Language Processing**: Parses intents like "Bet 10 MATIC on Trump" using `nl_parser.py`.
        *   **Smart Recommendations**: `/start` and "What's the best bet?" triggers trending market data.
        *   **Deep Linking**: Supports referral/copy-trading links (`/start copy_123`).
        *   **Receipt Notifications**: Asynchronous feedback loop confirming on-chain transactions.

2.  **Backend API (`app/api/endpoints.py`)**:
    *   **Framework**: `FastAPI` (Python).
    *   **Role**: The "Brain" and transaction builder.
    *   **Key Features**:
        *   **`/parse`**: Converts text -> Structured Intent (Token, Amount, Market, Side).
        *   **`/build-tx`**: Orchestrates the "Swap-First" logic.
            *   Fetches **0x API** quotes to swap *Any Token* -> *USDC*.
            *   Constructs **Polymarket CTF Exchange** approval and order transactions.
        *   **`/notify`**: Webhook endpoint to send rich receipt messages back to Telegram.

3.  **Signing Page (`signing-page/app/page.tsx`)**:
    *   **Framework**: `Next.js` + `ethers.js`.
    *   **Role**: Secure transaction signing interface.
    *   **Key Features**:
        *   **Non-Custodial**: Users sign with their own MetaMask; the bot never touches private keys.
        *   **One-Click Connect**: Seamlessly links Wallet Address <-> Telegram ID.
        *   **Testnet Mode**: Fully functional simulation on Polygon Amoy Testnet for risk-free demos.
        *   **Smart UI**: Visualizes the "Swap -> Approve" flow clearly.

4.  **Services**:
    *   **`polymarket.py`**: Interacts with Polymarket's Gamma API to resolve markets and fetch trends.
    *   **`zero_ex.py`**: Handles DEX aggregation logic (swapping MATIC/ETH/Memecoins -> USDC).
    *   **`user_manager.py`**: Simple file-based persistence for user wallet mapping.

## 🚀 Key Features Achieved
1.  **"Swap-First" Betting Engine**:
    *   **Problem Solved**: Polymarket only accepts USDC. Users hold MATIC, ETH, or Memecoins.
    *   **Solution**: The bot automatically bundles a Swap (Token -> USDC) + Bet into a streamlined flow.
    *   **Status**: **Functional** (Tested with Native MATIC -> USDC).

2.  **Natural Language Interface**:
    *   **Capability**: Understands unstructured inputs ("Bet 50 on Trump", "Parlay BTC and ETH").
    *   **Status**: **Functional** (Regex-based parsing).

3.  **Viral Social Loops**:
    *   **Shareable Bets**: Users can generate a "Copy Bet" link after trading.
    *   **Leaderboard**: Stubbed implementation for gamification.
    *   **Status**: **MVP Ready**.

4.  **Developer Experience**:
    *   **Testnet Simulation**: A robust testing environment that mimics Mainnet behavior without real funds.
    *   **Demo Mode**: Instant UI feedback for recording demos.

## 💡 "Killer" Potential
*   **The "Unblocker"**: Removes the friction of "Go to Uniswap -> Swap to USDC -> Go to Polymarket -> Deposit -> Bet".
*   **Mobile First**: Telegram is the native home of crypto users; this brings the market to them.
*   **Memecoin Bridge**: (Planned) Directly funneling Memecoin liquidity into Prediction Markets.
