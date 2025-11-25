# 🌉 Degeneration X: Memecoin Integration Plan

## The Goal
To allow users to bet on Polymarket using **ANY** token they hold, specifically targeting the high-volume **Solana Memecoin** market (WIF, BONK, POPCAT) and existing **Polygon Memecoins**.

---

##  Phase 1: The "Low Hanging Fruit" (Polygon Native)
**Status:** Can be implemented immediately.
**Complexity:** Low

Many popular memecoins already exist on Polygon (or have bridged versions). We can support these instantly.

### Strategy
1.  **Dynamic Token List:** Instead of hardcoding `MATIC` and `ETH`, we'll integrate a "Token List" (like CoinGecko or 1inch) to recognize *any* ticker symbol.
2.  **Auto-Discovery:** If a user types "Bet 1000 PEPE on Trump", the bot:
    *   Looks up the `PEPE` contract address on Polygon.
    *   Gets a 0x quote for `PEPE` -> `USDC`.
    *   Executes the swap + bet.

### Supported Tokens (Examples on Polygon)
*   **PEPE** (Bridged)
*   **SHIB**
*   **DOGE** (via pDOGE or similar)
*   **WIF** (Bridged versions exist, but liquidity might be low)

---

## Phase 2: The "Goldmine" (Solana Integration)
**Status:** The "Killer Feature".
**Complexity:** High (Requires Cross-Chain Bridging)

Solana users have `SOL` or `USDC-SPL`. Polymarket needs `USDC-Polygon`. We need a bridge.

### The Architecture
We cannot just "swap" Solana tokens on Polygon. We need to **Bridge** them first.

**User Flow:**
1.  **User:** "Bet 10 SOL on Trump"
2.  **Bot:** "Okay! Send 10 SOL to this **Deposit Address**..." (Generates a unique address).
3.  **Backend:** Detects the deposit.
4.  **Bridge:** Automatically bridges `SOL` (Solana) -> `USDC` (Polygon) using a provider like **Li.Fi** or **Mayan Finance**.
5.  **Action:** Once USDC arrives on Polygon, the bot executes the bet on Polymarket.

### Recommended Tech Stack
*   **Li.Fi (Jumper):** The best aggregator. Handles "Any Chain to Any Chain".
    *   *Pros:* Single API for everything.
    *   *Cons:* Integration takes time.
*   **Mayan Finance:** Specialized for Solana <-> EVM swaps.

---

## Phase 3: The "Degen Mode" (Wallet Connect)
**Status:** Advanced UX.

Instead of a deposit address, we integrate **Solana Wallet Adapter** (Phantom) into the signing page.

1.  User connects **Phantom Wallet** (Solana) AND **MetaMask** (Polygon).
2.  User signs a "Cross-Chain Swap" transaction.
3.  The rest happens automatically.

---

## 🚀 Recommendation: Start with Phase 1
Let's make the bot support **ALL Polygon tokens** first. It's a quick win and proves the "Swap-First" engine works with non-native tokens.

**Next Steps:**
1.  Update `nl_parser.py` to fetch token addresses dynamically.
2.  Update `zero_ex.py` to handle any token address.
3.  Test with a Polygon memecoin (like PEPE or WETH).
