import sys
import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient

sys.path.append(os.getcwd())
from app.main import app

class TestAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_home(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True, "service": "polymarket-bot"})

    @patch('app.services.zero_ex.httpx')
    @patch('app.services.polymarket.httpx')
    def test_parse_endpoint(self, mock_poly_module, mock_0x_module):
        # Mock Polymarket response
        mock_poly_module.get.return_value.status_code = 200
        mock_poly_module.get.return_value.json.return_value = [{
            "title": "Will Trump win?",
            "slug": "trump-win-2024",
            "markets": [{
                "id": "0x123",
                "outcomes": ["Yes", "No"],
                "conditionId": "0xabc"
            }]
        }]

        # Mock 0x response
        mock_0x_module.get.return_value.status_code = 200
        mock_0x_module.get.return_value.json.return_value = {
            "buyAmount": "10000000", # 10 USDC
            "price": "1.0",
            "estimatedGas": "50000"
        }

        response = self.client.post("/api/parse", json={
            "telegram_id": 12345,
            "text": "Bet 100 MATIC on Trump YES"
        })
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['intent']['token'], 'WMATIC')
        self.assertEqual(data['intent']['amount'], 100.0)
        self.assertEqual(data['market']['id'], '0x123')
        self.assertEqual(data['quote']['toTokenAmount'], '10000000')

    @patch('app.services.zero_ex.httpx')
    def test_build_tx_endpoint(self, mock_0x_module):
        # Mock 0x swap response (returns tx data directly in quote response)
        mock_0x_module.get.return_value.status_code = 200
        mock_0x_module.get.return_value.json.return_value = {
            "buyAmount": "10000000",
            "to": "0xRouter",
            "data": "0xswapdata",
            "value": "0",
            "gasPrice": "100",
            "estimatedGas": "50000"
        }

        response = self.client.post("/api/build-tx", json={
            "intent": {"token": "WMATIC", "amount": 10, "side": "YES"},
            "market_id": "0x123",
            "user_wallet": "0xUserWalletAddress"
        })

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("swap_tx", data)
        self.assertEqual(data['swap_tx']['data'], "0xswapdata")
        self.assertIn("approve_tx", data)
        self.assertIn("order_tx", data)

if __name__ == '__main__':
    unittest.main()
