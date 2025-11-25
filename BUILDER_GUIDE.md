# 🏗 Polymarket Builders Program - Qualification Guide

To qualify for the grant and volume tracking, we must implement **Order Attribution**.
This means every order our bot places must be "tagged" with your Builder ID.

## Step 1: Configure Builder Keys
**If you already have your Builder Keys:**
Great! Just add them to your `.env` file directly.

**If you need to generate new keys:**
Run the script I created:
```bash
python generate_keys.py
```

Add the keys to your `.env` file:
```env
POLY_BUILDER_API_KEY=your_key
POLY_BUILDER_API_SECRET=your_secret
POLY_BUILDER_PASSPHRASE=your_passphrase
```

## Step 2: Register Your Keys
You need to register these keys with Polymarket.
*   Go to [Polymarket Builder Profile](https://polymarket.com/profile) (or the specific builder dashboard link from the docs).
*   Actually, the docs say you manage keys via the API or Dashboard.
*   **Action**: For now, just generate them. We will use them to sign the headers.

## Step 3: The "Real" Implementation
I am upgrading the bot to use the **CLOB API** instead of the raw contract.
1.  **User Signs Order**: Instead of a transaction, the user will sign a "Typed Data" message (EIP-712). This is gasless!
2.  **Bot Submits Order**: The bot takes the signature, adds your Builder Attribution, and submits it to Polymarket.

## Why this is better?
*   **Gasless for Users**: If we use the Relayer (future step), users pay 0 gas.
*   **Attribution**: You get credit for every dollar traded.
*   **Professional**: This is how the pro clients work.

I am implementing the code changes now.
