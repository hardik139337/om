# System Architecture

## Overview
The AI Trading Agent System is a decoupled web application comprising a **Next.js Frontend** for user interaction and a **FastAPI Backend** that attempts to orchestrate **CrewAI** agents for stock analysis.

## Architecture Diagram

```mermaid
graph TD
    User[User] -->|Inputs Stock Symbol| UI[Next.js Frontend]
    UI -->|POST /analyze| API[FastAPI Backend]
    
    subgraph Backend Services
        API -->|Dispatches| Manager[Agent Manager]
        
        subgraph "CrewAI (Python 3.11+)"
            Manager -->|Coordinates| Crew[CrewAI Orchestrator]
            Crew -->|Task: Search| Researcher[News Researcher Agent]
            Crew -->|Task: Sentiment| Analyst[Market Analyst Agent]
            Crew -->|Task: Recommend| Trader[Trader Agent]
            
            Researcher -->|Uses| Tool1[NewsScraper (Crawl4AI)]
            Tool1 -->|Scrapes| Web[News Sites]
            
            Analyst -->|Uses| LLM[LLM (OpenAI/z.ai)]
            Trader -->|Uses| LLM
        end
        
        subgraph "Fallback Mode (Python 3.14)"
            Manager -.->|If Import Fails| Mock[Mock Service]
            Mock -->|Returns| StaticResult[Static JSON Response]
        end
    end
    
    API -->|Returns Result| UI
    UI -->|Displays| Dashboard[Results Dashboard]
```

## Components

### 1. Frontend (`/frontend`)
- **Framework**: Next.js 14 (App Router)
- **Styling**: Tailwind CSS
- **Key Components**:
  - `page.tsx`: Main dashboard entry point.
  - `AgentStatus.tsx`: Real-time log viewer (simulated via polling/state in current MVP).
  - `ResultCard.tsx`: Displays the final Markdown-formatted recommendation.

### 2. Backend (`/backend`)
- **Framework**: FastAPI
- **Responsibility**: Exposes REST endpoints to trigger agent workflows.
- **Environment Handling**:
  - Detects if `crewai` is successfully installed.
  - Switches to **Mock Mode** if dependencies are missing (e.g., on incompatible Python versions like 3.14).

### 3. Agents (CrewAI)
- **News Researcher**: Uses `crawl4ai` to fetch latest news.
- **Market Analyst**: Evaluates sentiment from fetched text.
- **Trader**: Synthesizes data into a BUY/SELL/HOLD decision.
- **Tools**: Custom `NewsScraper` tool wrapping `crawl4ai` for asynchronous web crawling.

## Data Flow
1. User enters a symbol (e.g., "AAPL").
2. Frontend sends payload to `http://localhost:8000/analyze`.
3. Backend initializes the Crew (Researcher -> Analyst -> Trader).
4. Agents execute sequentially, sharing context.
5. Final text result is returned to Frontend and rendered.
