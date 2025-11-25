"use client";

import { useState, useEffect } from "react";
import { BrowserProvider } from "ethers";

declare global {
  interface Window {
    ethereum?: any;
  }
}

export default function Page() {
  const [mounted, setMounted] = useState(false);
  const [address, setAddress] = useState<string>("");
  const [txData, setTxData] = useState<any>(null);
  const [status, setStatus] = useState("idle");
  const [logs, setLogs] = useState<string[]>([]);

  useEffect(() => {
    setMounted(true);

    // Parse URL params
    const params = new URLSearchParams(window.location.search);
    const swapTo = params.get("swap_to");
    const swapData = params.get("swap_data");
    const approveTo = params.get("approve_to");
    const approveData = params.get("approve_data");

    if (swapTo && swapData) {
      setTxData({
        swap: { to: swapTo, data: swapData },
        approve: approveTo ? { to: approveTo, data: approveData } : null,
      });
    }
  }, []);

  const addLog = (msg: string) => setLogs((prev) => [...prev, msg]);

  const handleConnectUser = async (addr: string) => {
    const params = new URLSearchParams(window.location.search);
    const mode = params.get("mode");
    const userId = params.get("user_id");

    if (mode === "connect" && userId) {
      addLog("🔗 Linking wallet to Telegram...");
      addLog(`User ID: ${userId}`);
      addLog(`Address: ${addr}`);

      try {
        const response = await fetch("http://localhost:8000/api/connect-user", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_id: parseInt(userId),
            address: addr
          })
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const data = await response.json();
        addLog("✅ Wallet Linked! Response: " + JSON.stringify(data));
        addLog("You can close this page and return to Telegram.");
        setStatus("success");
      } catch (e: any) {
        console.error("Connect Error", e);
        addLog("❌ Failed to link wallet: " + e.message);
        addLog("⚠️ Make sure the backend is running at http://localhost:8000");
        setStatus("error");
      }
    }
  };

  const connectWallet = async () => {
    if (typeof window.ethereum === "undefined") {
      addLog("Please install MetaMask!");
      return;
    }

    try {
      const provider = new BrowserProvider(window.ethereum);
      const accounts = await provider.send("eth_requestAccounts", []);
      setAddress(accounts[0]);
      addLog("Connected: " + accounts[0]);

      // If in connect mode, link wallet to Telegram
      await handleConnectUser(accounts[0]);

    } catch (e: any) {
      addLog("Error: " + e.message);
    }
  };

  const handleDemoSign = async () => {
    setStatus("signing");
    addLog("🔵 DEMO MODE: Simulating transactions...");

    await new Promise(r => setTimeout(r, 1000));
    addLog("📝 Signing Swap Transaction...");
    await new Promise(r => setTimeout(r, 1500));
    addLog("✅ Swap Transaction Confirmed! (Simulated)");

    if (txData.approve) {
      await new Promise(r => setTimeout(r, 1000));
      addLog("📝 Signing Approve Transaction...");
      await new Promise(r => setTimeout(r, 1500));
      addLog("✅ Approve Transaction Confirmed! (Simulated)");
    }

    if (txData.order) {
      await new Promise(r => setTimeout(r, 1000));
      addLog("📝 Signing Order (Gasless)... (Simulated)");
      await new Promise(r => setTimeout(r, 1500));
      addLog("✅ Order Signed! (Simulated)");
      addLog("🚀 Submitting Order to Polymarket... (Simulated)");
      await new Promise(r => setTimeout(r, 1000));
      addLog("✅ Order Placed Successfully! (Simulated)");
    } else {
      await new Promise(r => setTimeout(r, 1000));
      addLog("🚀 Order Placed Successfully! (Simulated)");
    }
    setStatus("success");
  };

  const handleSign = async () => {
    if (!address || !txData) return;

    setStatus("signing");
    addLog("🔵 Starting Transaction Flow...");

    try {
      const provider = new BrowserProvider(window.ethereum);
      const signer = await provider.getSigner();

      // 1. Send Swap TX
      addLog("📝 1. Sending Swap Transaction...");
      const tx1 = await signer.sendTransaction({
        to: txData.swap.to,
        data: txData.swap.data,
        value: txData.swap.value || "0"
      });
      addLog("Wait for confirmation...");
      await tx1.wait();
      addLog("✅ Swap Confirmed!");

      // 2. Send Approve TX (if needed)
      if (txData.approve) {
        addLog("📝 2. Sending Approve Transaction...");
        const tx2 = await signer.sendTransaction({
          to: txData.approve.to,
          data: txData.approve.data
        });
        addLog("Wait for confirmation...");
        await tx2.wait();
        addLog("✅ Approve Confirmed!");
      }

      // 3. Sign Order (EIP-712)
      if (txData.order) {
        addLog("📝 3. Signing Order (Gasless)...");

        // Ethers v6 signTypedData
        // Note: types should not include EIP712Domain
        const { EIP712Domain, ...types } = txData.order.types;

        const signature = await signer.signTypedData(
          txData.order.domain,
          types,
          txData.order.message
        );
        addLog("✅ Order Signed!");

        // Submit to Backend
        addLog("🚀 Submitting Order to Polymarket...");
        const resp = await fetch("http://localhost:8000/api/submit-order", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            order_data: txData.order.message,
            signature: signature,
            user_wallet: address
          })
        });
        const res = await resp.json();
        addLog("Response: " + JSON.stringify(res));

        // Notify Telegram
        const params = new URLSearchParams(window.location.search);
        const userId = params.get("user_id");
        const marketQuestion = params.get("market_question");

        if (userId) {
          await fetch("http://localhost:8000/api/notify", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              user_id: parseInt(userId),
              tx_hash: res.tx_hash || "0xORDER_PLACED",
              market_question: marketQuestion || "Polymarket Bet"
            })
          });
        }
      }

      setStatus("success");
      addLog("🎉 All Transactions Successful!");

    } catch (e: any) {
      console.error(e);
      addLog("Error: " + e.message);
      setStatus("error");
    }
  };

  const handleTestnetSign = async () => {
    if (!address) {
      addLog("Please connect wallet first");
      return;
    }

    setStatus("signing");
    addLog("🔵 Switching to Amoy Testnet...");

    try {
      const provider = new BrowserProvider(window.ethereum);

      // Switch to Amoy (Chain ID 80002)
      try {
        await window.ethereum.request({
          method: 'wallet_switchEthereumChain',
          params: [{ chainId: '0x13882' }], // 80002 in hex
        });
      } catch (switchError: any) {
        // This error code indicates that the chain has not been added to MetaMask.
        if (switchError.code === 4902) {
          await window.ethereum.request({
            method: 'wallet_addEthereumChain',
            params: [{
              chainId: '0x13882',
              chainName: 'Polygon Amoy Testnet',
              nativeCurrency: { name: 'MATIC', symbol: 'MATIC', decimals: 18 },
              rpcUrls: ['https://rpc-amoy.polygon.technology'],
              blockExplorerUrls: ['https://www.oklink.com/amoy'],
            }],
          });
        } else {
          throw switchError;
        }
      }

      const signer = await provider.getSigner();
      addLog("✅ Network Switched. Sending Dummy TX...");

      // Send 0 MATIC to self to simulate a tx
      const tx = await signer.sendTransaction({
        to: address,
        value: "0",
        data: "0x" // Empty data
      });

      addLog("📝 Transaction Sent! Hash: " + tx.hash.slice(0, 10) + "...");
      await tx.wait();
      addLog("✅ Transaction Confirmed on Testnet!");

      // Notify Backend
      const params = new URLSearchParams(window.location.search);
      const userId = params.get("user_id");
      const marketQuestion = params.get("market_question");

      const sendReceipt = async (hash: string) => {
        if (userId) {
          addLog("📩 Sending Receipt to Telegram...");
          try {
            await fetch("http://localhost:8000/api/notify", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                user_id: parseInt(userId),
                tx_hash: hash,
                market_question: marketQuestion || "Polymarket Bet"
              })
            });
            addLog("✅ Receipt Sent!");
          } catch (e) {
            console.error("Notify Error", e);
          }
        }
      };

      // Simulate second tx if needed
      if (txData.approve) {
        addLog("📝 Sending 2nd Transaction (Simulation)...");
        const tx2 = await signer.sendTransaction({
          to: address,
          value: "0"
        });
        await tx2.wait();
        addLog("✅ All Transactions Confirmed!");
        await sendReceipt(tx2.hash); // Send receipt with 2nd tx hash
      } else {
        await sendReceipt(tx.hash); // Send receipt with 1st tx hash
      }

      setStatus("success");

    } catch (e: any) {
      console.error(e);
      addLog("Error: " + e.message);
      setStatus("error");
    }
  };

  const isConnectMode = typeof window !== 'undefined' && new URLSearchParams(window.location.search).get("mode") === "connect";

  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-24 bg-gray-900 text-white">
      <h1 className="text-4xl font-bold mb-8">
        {isConnectMode ? "Connect Wallet" : "Polymarket Bot Signer"}
      </h1>

      <div className="w-full max-w-md p-6 bg-gray-800 rounded-lg shadow-xl">
        {!address ? (
          <button
            onClick={connectWallet}
            className="w-full py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-bold"
          >
            Connect MetaMask
          </button>
        ) : (
          <div className="space-y-4">
            <div className="p-4 bg-gray-700 rounded">
              <p className="text-sm text-gray-400">Connected:</p>
              <p className="font-mono text-sm">{address.slice(0, 6)}...{address.slice(-4)}</p>
            </div>

            {isConnectMode ? (
              <div className="p-4 bg-green-900/50 rounded border border-green-500">
                <p className="text-center font-bold">✅ Wallet Connected Successfully!</p>
                <p className="text-center text-sm mt-2">You can return to Telegram now.</p>
              </div>
            ) : txData ? (
              <div className="space-y-4">
                <div className="p-4 bg-gray-700 rounded space-y-3">
                  <h3 className="font-bold mb-2">Transaction Steps</h3>

                  <div className="flex items-center gap-2">
                    <div className="w-6 h-6 rounded-full bg-blue-500 flex items-center justify-center text-xs font-bold">1</div>
                    <div>
                      <p className="font-bold text-sm">Swap to USDC</p>
                      <p className="text-xs text-gray-400">Converts MATIC to USDC</p>
                    </div>
                  </div>

                  {txData.approve && (
                    <div className="flex items-center gap-2">
                      <div className="w-6 h-6 rounded-full bg-purple-500 flex items-center justify-center text-xs font-bold">2</div>
                      <div>
                        <p className="font-bold text-sm">Approve Betting</p>
                        <p className="text-xs text-gray-400">Enables Polymarket Contract</p>
                      </div>
                    </div>
                  )}
                </div>

                <button
                  onClick={handleSign}
                  disabled={status === "signing" || status === "success"}
                  className={`w-full py-3 rounded-lg font-bold ${status === "success" ? "bg-green-600" :
                    status === "signing" ? "bg-yellow-600" : "bg-blue-600 hover:bg-blue-700"
                    }`}
                >
                  {status === "signing" ? "Signing..." :
                    status === "success" ? "Success!" : "Sign & Send (Mainnet)"}
                </button>

                <div className="flex gap-2">
                  <button
                    onClick={handleTestnetSign}
                    className="flex-1 py-2 text-sm bg-purple-600 hover:bg-purple-700 rounded text-white"
                  >
                    Testnet Mode (Real TX)
                  </button>

                  <button
                    onClick={handleDemoSign}
                    className="flex-1 py-2 text-sm bg-gray-600 hover:bg-gray-700 rounded text-white"
                  >
                    Demo Mode (Fake)
                  </button>
                </div>
              </div>
            ) : (
              <p className="text-yellow-400">No transaction data found in URL</p>
            )}

            <div className="mt-4 p-2 bg-black rounded text-xs font-mono h-32 overflow-y-auto">
              {logs.map((log, i) => (
                <div key={i}>{log}</div>
              ))}
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
