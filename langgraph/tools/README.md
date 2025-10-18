# LangGraph Tools

This directory contains tool functions that the LangGraph agent calls during reasoning.

## Tools Implemented

### ✅ Market Tool (`get_market_tool.py`)
**Owner: API Kid**

Fetches real-time market data and technical indicators using yfinance.

**Features:**
- Real-time quote data (last, bid, ask, volume)
- Technical indicators: EMA-20, EMA-50, RSI-14, MACD
- 1-second caching to minimize API calls
- Mock mode for testing/demo without API calls

**Usage:**
```python
from tools import get_market_data

market_data = get_market_data("AAPL")
print(f"Price: ${market_data['last']}")
print(f"RSI: {market_data['indicators']['rsi_14']}")
```

**Testing:**
```bash
# Test with real data
python -m langgraph.tools.get_market_tool AAPL

# Test with mock data
MOCK_MODE=true python -m langgraph.tools.get_market_tool TSLA
```

### ✅ Technical Indicators (`indicators.py`)
**Owner: API Kid**

Calculates common technical indicators used in trading.

**Functions:**
- `calculate_ema(prices, period)` - Exponential Moving Average
- `calculate_rsi(prices, period)` - Relative Strength Index
- `calculate_macd(prices)` - MACD with signal and histogram

**Testing:**
```bash
python -m langgraph.tools.indicators
```

### 🚧 Scene Tool (`get_scene_tool.py`)
**Owner: Team Goated**

Fetches latest scene data from Vision Service (port 5001).

### 🚧 Web Search Tool (`websearch_tool.py`)
**Owner: API Kid** - TO BE IMPLEMENTED

Searches DuckDuckGo for ticker news and performs sentiment analysis.

### 🚧 Profile Tool (`profile_store.py`)
**Owner: API Kid** - TO BE IMPLEMENTED

Fetches user profile and memory from Profile Store (port 5005).

---

## Environment Variables

Create a `.env` file in the project root:

```bash
# Mock mode (set to "true" to avoid real API calls)
MOCK_MODE=false

# Ollama configuration (for Team Goated)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:latest
```

## Installation

```bash
cd langgraph
pip install -r requirements.txt
```

## Testing Checklist

- [x] Market tool returns data for AAPL
- [x] Indicators calculate correctly
- [x] Cache works (second call is instant)
- [x] Mock mode works
- [ ] Web search tool (Week 1-2)
- [ ] Profile tool (Week 2)

