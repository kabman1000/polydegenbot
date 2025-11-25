# Simple poller example - in production use webhooks (Alchemy/QuickNode)
from web3 import Web3
import os
w3 = Web3(Web3.HTTPProvider(os.getenv('POLYGON_RPC')))

def get_receipt(tx_hash: str):
    try:
        return w3.eth.get_transaction_receipt(tx_hash)
    except Exception:
        return None
