"use client";

import React, { useState, useEffect } from 'react';
import { AgentStatus } from './components/AgentStatus';
import { ResultCard } from './components/ResultCard';

interface PortfolioStatus {
  balance: number;
  total_value: number;
  total_profit: number;
  positions: any[];
  target_reached: boolean;
}

export default function Home() {
  // Manual Mode State
  const [symbol, setSymbol] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [logs, setLogs] = useState<string[]>([]);

  // Auto Mode State
  const [autoRunning, setAutoRunning] = useState(false);
  const [portfolio, setPortfolio] = useState<PortfolioStatus | null>(null);

  // Poll Auto Status
  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const res = await fetch('http://127.0.0.1:8000/auto/status');
        if (res.ok) {
          const data = await res.json();
          setAutoRunning(data.running);
          setPortfolio(data.portfolio);
        }
      } catch (e) {
        console.error("Failed to fetch status", e);
      }
    };

    fetchStatus(); // Initial fetch
    const interval = setInterval(fetchStatus, 3000); // Poll every 3s
    return () => clearInterval(interval);
  }, []);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!symbol) return;

    setLoading(true);
    setResult(null);
    setLogs((prev) => [...prev, `Starting analysis for ${symbol}...`]);

    try {
      const response = await fetch('http://127.0.0.1:8000/analyze', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ stock_symbol: symbol }),
      });

      if (!response.ok) {
        throw new Error('Analysis failed');
      }

      const data = await response.json();
      setResult(data.result);
      setLogs((prev) => [...prev, `Analysis completed for ${symbol}.`]);
    } catch (error) {
      console.error(error);
      setLogs((prev) => [...prev, `Error: Failed to analyze ${symbol}.`]);
    } finally {
      setLoading(false);
    }
  };

  const toggleAutoTrading = async () => {
    const endpoint = autoRunning ? '/auto/stop' : '/auto/start';
    try {
      await fetch(`http://127.0.0.1:8000${endpoint}`, { method: 'POST' });
      // Status update will be picked up by polling
    } catch (e) {
      console.error("Failed to toggle auto trading", e);
    }
  };

  return (
    <main className="min-h-screen bg-gray-900 text-white flex flex-col items-center p-8 font-sans">
      <div className="w-full max-w-5xl space-y-12">
        {/* Header */}
        <header className="text-center space-y-4">
          <h1 className="text-5xl font-extrabold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-purple-600">
            AI Trading Agent
          </h1>
          <p className="text-gray-400 text-lg">
            Autonomous News-Based Trading System powered by CrewAI
          </p>
        </header>

        {/* Auto Trading Section */}
        <div className="bg-gray-800 p-8 rounded-2xl shadow-2xl border border-gray-700 space-y-6">
          <div className="flex justify-between items-center">
            <div>
              <h2 className="text-2xl font-bold text-white">Autonomous Trading Mode</h2>
              <p className="text-gray-400">Automatically trades to reach ₹10 Lakhs profit.</p>
            </div>
            <button
              onClick={toggleAutoTrading}
              className={`px-6 py-3 rounded-xl font-bold text-lg shadow-lg transition-all ${
                autoRunning 
                  ? 'bg-red-500 hover:bg-red-600 shadow-red-500/25' 
                  : 'bg-green-500 hover:bg-green-600 shadow-green-500/25'
              }`}
            >
              {autoRunning ? 'STOP TRADING' : 'START AUTO-TRADING'}
            </button>
          </div>

          {portfolio && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4">
              <div className="bg-gray-700 p-4 rounded-xl">
                <p className="text-gray-400 text-sm">Total Profit</p>
                <p className={`text-2xl font-bold ${portfolio.total_profit >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                  ₹{portfolio.total_profit.toLocaleString(undefined, { maximumFractionDigits: 2 })}
                </p>
              </div>
              <div className="bg-gray-700 p-4 rounded-xl">
                <p className="text-gray-400 text-sm">Current Balance</p>
                <p className="text-2xl font-bold text-blue-400">
                  ₹{portfolio.balance.toLocaleString(undefined, { maximumFractionDigits: 2 })}
                </p>
              </div>
              <div className="bg-gray-700 p-4 rounded-xl">
                <p className="text-gray-400 text-sm">Portfolio Value</p>
                <p className="text-2xl font-bold text-purple-400">
                  ₹{portfolio.total_value.toLocaleString(undefined, { maximumFractionDigits: 2 })}
                </p>
              </div>
              <div className="bg-gray-700 p-4 rounded-xl">
                <p className="text-gray-400 text-sm">Target Status</p>
                <p className={`text-xl font-bold ${portfolio.target_reached ? 'text-green-400' : 'text-yellow-400'}`}>
                  {portfolio.target_reached ? 'GOAL REACHED!' : 'IN PROGRESS'}
                </p>
              </div>
            </div>
          )}
          
          {portfolio && portfolio.positions.length > 0 && (
             <div className="mt-4">
               <h3 className="text-lg font-semibold mb-2">Current Positions</h3>
               <div className="overflow-x-auto">
                 <table className="w-full text-left text-sm text-gray-300">
                   <thead className="bg-gray-700 text-gray-400">
                     <tr>
                       <th className="px-4 py-2">Symbol</th>
                       <th className="px-4 py-2">Qty</th>
                       <th className="px-4 py-2">Avg Price</th>
                       <th className="px-4 py-2">Current</th>
                       <th className="px-4 py-2">PnL</th>
                     </tr>
                   </thead>
                   <tbody className="divide-y divide-gray-700">
                     {portfolio.positions.map((pos: any) => (
                       <tr key={pos.symbol}>
                         <td className="px-4 py-2 font-medium text-white">{pos.symbol}</td>
                         <td className="px-4 py-2">{pos.qty}</td>
                         <td className="px-4 py-2">₹{pos.avg_price.toFixed(2)}</td>
                         <td className="px-4 py-2">₹{pos.current_price.toFixed(2)}</td>
                         <td className={`px-4 py-2 ${pos.pnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                           ₹{pos.pnl.toFixed(2)}
                         </td>
                       </tr>
                     ))}
                   </tbody>
                 </table>
               </div>
             </div>
          )}
        </div>

        {/* Manual Analysis Section */}
        <div className="bg-gray-800 p-8 rounded-2xl shadow-2xl border border-gray-700">
          <h2 className="text-2xl font-bold text-white mb-6">Manual Analysis</h2>
          <form onSubmit={handleAnalyze} className="flex flex-col md:flex-row gap-4">
            <input
              type="text"
              value={symbol}
              onChange={(e) => setSymbol(e.target.value.toUpperCase())}
              placeholder="Enter Stock Symbol (e.g., AAPL, RELIANCE)"
              className="flex-1 bg-gray-900 text-white px-6 py-4 rounded-xl border border-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-500 text-lg transition-all"
            />
            <button
              type="submit"
              disabled={loading}
              className={`px-8 py-4 rounded-xl font-bold text-lg transition-transform transform active:scale-95 ${loading
                  ? 'bg-gray-600 cursor-not-allowed'
                  : 'bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700 shadow-lg hover:shadow-blue-500/25'
                }`}
            >
              {loading ? 'Running Agents...' : 'Start Analysis'}
            </button>
          </form>
        </div>

        {/* Status & Results */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <AgentStatus logs={logs} />
          <div className="md:col-span-1">
            <ResultCard result={result} loading={loading} />
          </div>
        </div>
      </div>
    </main>
  );
}