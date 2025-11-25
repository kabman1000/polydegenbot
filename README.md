# Polymarket Telegram Bot - MVP (Polygon-only)

Minimal skeleton for the MVP Telegram bot + FastAPI backend that:
- Accepts natural-language bet commands in Telegram
- Initiates WalletConnect sessions for users to link wallets
- Quotes swaps via 1inch (Polygon)
- Builds swap tx payloads to send to users for signing
- Watches for swap completion and places Polymarket orders

This skeleton is for demo / dev purposes. Do not run on mainnet with real funds without audits and legal review.
