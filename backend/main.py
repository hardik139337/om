from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import os
from auto_trader import AutoTrader

# Try to import CrewAI for the manual endpoint
try:
    from crewai import Crew, Process
    from agents import trading_agents
    from tasks import trading_tasks
    CREWAI_AVAILABLE = True
except Exception as e:
    CREWAI_AVAILABLE = False
    print(f"WARNING: CrewAI import failed ({e}). Using Mock mode.")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup Templates
templates = Jinja2Templates(directory="templates")

# Initialize AutoTrader (Singleton)
trader_system = AutoTrader()

class TradeRequest(BaseModel):
    stock_symbol: str

@app.get("/", response_class=HTMLResponse)
def read_root(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "AI Trading Agent"}

@app.post("/analyze")
def analyze_stock(request: TradeRequest):
    """
    Manual analysis endpoint (one-off).
    """
    stock_symbol = request.stock_symbol
    
    if not CREWAI_AVAILABLE:
        # Mock Response for Testing
        import time
        time.sleep(2) # Simulate work
        return {
            "result": f"""**MOCK ANALYSIS FOR {stock_symbol}**
            
            **Note**: Backend is running in FALLBACK mode.
            
            **Recommendation**: HOLD
            
            **Reasoning**:
            - Market sentiment is neutral.
            - Please ensure dependencies are installed.
            """
        }

    # Real Agent Logic (Manual Run)
    agents = trading_agents()
    tasks = trading_tasks()
    
    researcher = agents.news_researcher()
    analyst = agents.market_analyst()
    trader = agents.trader()
    
    research_task = tasks.research_news(researcher, stock_symbol)
    analysis_task = tasks.analyze_sentiment(analyst, stock_symbol)
    trade_task = tasks.recommend_trade(trader, stock_symbol)
    
    crew = Crew(
        agents=[researcher, analyst, trader],
        tasks=[research_task, analysis_task, trade_task],
        verbose=True,
        process=Process.sequential
    )
    
    result = crew.kickoff()
    return {"result": result}

# --- Auto Trading Endpoints ---

@app.post("/auto/start")
def start_auto_trading():
    success, msg = trader_system.start()
    return {"success": success, "message": msg}

@app.post("/auto/stop")
def stop_auto_trading():
    success, msg = trader_system.stop()
    return {"success": success, "message": msg}

@app.get("/auto/status")
def get_auto_trading_status():
    return trader_system.get_status()