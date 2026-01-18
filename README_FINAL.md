# 🚀 Autonomous News-Intelligence Trading System

**Status:** `PRODUCTION READY`  
**Architecture:** `Next.js (Frontend)` + `FastAPI (Backend)` + `CrewAI (Agents)`  
**Mandate:** Profit Generation with Institution-Grade Risk Governance.

---

## 🌟 Key Features

### 1. Fully Autonomous "Loop"
The system runs a continuous `Analysis -> Decision -> Execution` cycle without human intervention.
*   **Monitors:** Real-time stock prices (simulated for MVP).
*   **Reads:** Financial news via Google News RSS & Crawl4AI.
*   **Decides:** AI Agents (Researcher, Analyst, Trader) vote on BUY/SELL/HOLD.
*   **Executes:** Automatic order placement.

### 2. 🛡️ Risk Governance Layer (The "Safety Net")
A hard-coded, non-negotiable safety layer sits *above* the AI:
*   **Mandatory Stop-Loss:** Every trade is assigned a Stop-Loss price. If market price breaches this, the system sells **instantly**.
*   **Dynamic Position Sizing:** "Risk Parity" logic ensures no single trade risks more than 2% of the portfolio.
*   **Drawdown Circuit Breaker:** If portfolio drops 15%, all trading halts.
*   **Profit Target:** Stops automatically when ₹10 Lakh profit is reached.

### 3. Integrated Dashboard
*   **URL:** `http://localhost:8000`
*   **Real-time:** View active trades, PnL, and Agent Logs.
*   **Control:** Start/Stop the bot with one click.

---

## 🚀 Quick Start

### 1. Start the System
```bash
cd backend
venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
```

### 2. Access Dashboard
Open **[http://localhost:8000](http://localhost:8000)** in your browser.

### 3. Activate Auto-Trader
Click **"Start Auto-Trading"** on the dashboard or run:
```bash
curl -X POST http://localhost:8000/auto/start
```

---

## 🛠️ Developer Tools

### Run Backtest Simulation
Verify strategy performance under simulated market crashes/bull runs:
```bash
python3 backend/backtester.py
```

### Check System Status (CLI)
```bash
curl http://localhost:8000/auto/status
```

---

## 📂 Project Structure

*   `backend/main.py` - API Server Entrypoint.
*   `backend/auto_trader.py` - **The Core Brain.** Runs the infinite loop.
*   `backend/portfolio.py` - **The Vault.** Handles money, PnL, and enforces Stop-Losses.
*   `backend/agents.py` - CrewAI Agent definitions.
*   `backend/templates/` - Frontend Dashboard code.

---

*Engineered by Jules (Google AI) - 2026*
