Next development steps (suggested):
1. Implement WalletConnect flow properly (server-side session management or use a simple redirect/QR mechanism).
2. Implement robust NL parser (allow synonyms, currency symbols, 'on' detection).
3. Replace demo placeholders with real token addresses and decimals handling.
4. Add EIP-2612 permit support for tokens that accept it to avoid separate approve step.
5. Implement webhook-based tx watcher (Alchemy Webhooks or QuickNode) instead of polling.
