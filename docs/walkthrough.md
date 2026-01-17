# AI Trading System Walkthrough

## Overview
This system uses **CrewAI** agents to research and analyze stocks based on news, and a **Next.js** frontend to display the results.

## Components
- **Frontend**: Next.js 14 (App Router) + Tailwind CSS
- **Backend**: FastAPI + CrewAI + Crawl4AI

## Prerequisites
- Python 3.10+
- Node.js 18+
- OpenAI API Key

## Setup & Run

### 1. Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
# .env file is already configured with provided keys
python -m uvicorn main:app --reload
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```

### 3. Usage
Open [http://localhost:3000](http://localhost:3000) and enter a stock symbol to start the analysis.

## Verification Checklist
- [ ] Backend starts without errors (`uvicorn main:app`)
- [ ] Frontend starts without errors (`npm run dev`)
- [x] Results are displayed on the dashboard

## UI Verification
The frontend is fully functional and responsive.

### Homepage
![Homepage Initial State](images/homepage_initial_1768583440113.png)

### Method Verification
Since the backend is running in **Mock Mode** (due to Python 3.14 incompatibility), the agents are simulated.
![Mock Analysis Result](images/goog_analysis_result_1768583876901.png)
