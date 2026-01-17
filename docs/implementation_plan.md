# AI Trading Agent System Implementation Plan

## Goal Description
Build a fully autonomous AI agent system for trading that utilizes news analysis. The system will use **CrewAI** for agent orchestration, **crawl4ai** for news scraping, **Kite Connect** (optional/mock) for trading data, and **Next.js** for the user interface.

## User Review Required
> [!IMPORTANT]
> - **API Keys**: The system requires API keys for OpenAI (or other LLM), Serper (search), and Kite Connect (trading). Please ensure these are available in `.env`.
> - **Trading Risk**: This system is for educational/demo purposes. Automated trading involves significant financial risk.

## Proposed Changes

### Structure
- `/frontend`: Next.js 14+ Application
- `/backend`: Python 3.10+ Application (FastAPI + CrewAI)

### Backend (`/backend`)
#### [NEW] `main.py`
Entry point for the FastAPI server.
#### [NEW] `agents.py`
Definitions for CrewAI Agents:
- **News Researcher**: Finds relevant news using `crawl4ai` or search tools.
- **Sentiment Analyst**: Analyzes news sentiment and potential market impact.
- **Trader**: Makes buy/sell recommendations based on analysis.
#### [NEW] `tasks.py`
Definitions for the tasks assigned to agents.
#### [NEW] `tools/`
Custom tools for scraping (`crawl4ai`) and market data (`kite`).

### Frontend (`/frontend`)
#### [NEW] `app/page.tsx`
Main dashboard for inputting stock symbols and viewing results.
#### [NEW] `components/`
- `AgentStatus`: Displays current agent activity.
- `TradingView`: Displays charts/data (optional).
- `ResultCard`: Function to show the final recommendation.

## Verification Plan

### Automated Tests
- Backend: Unit tests for agent initialization and API endpoints.
- Frontend: Component tests.

### Manual Verification
1.  Start Backend (`uvicorn main:app --reload`).
2.  Start Frontend (`npm run dev`).
3.  Enter a stock symbol (e.g., "AAPL" or "RELIANCE") in the dashboard.
4.  Verify agents start working (logs visible).
5.  Verify final trading decision is displayed.
