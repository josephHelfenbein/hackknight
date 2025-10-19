"""
Tool wrapper functions for LangGraph agent to call external services
Integrates Evan's real APIs with fallback to mock data
"""
import httpx
import asyncio
from typing import Dict, Any, Optional

# Import Evan's tools
try:
    from langgraph.tools.get_market_tool import get_market_data as evan_get_market_data
    from langgraph.tools.websearch_tool import search_ticker_news as evan_search_news
    EVAN_TOOLS_AVAILABLE = True
except ImportError:
    EVAN_TOOLS_AVAILABLE = False
    print("⚠️  Evan's tools not available, using mock data")

# Import simple news tool (always available)
try:
    from langgraph.tools.simple_news_tool import get_stock_news, mock_news_data
    SIMPLE_NEWS_AVAILABLE = True
except ImportError:
    SIMPLE_NEWS_AVAILABLE = False
    print("⚠️  Simple news tool not available")

async def call_scene_tool() -> Dict[str, Any]:
    """Get latest scene data from Vision Service"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:5001/scene/latest", timeout=2.0)
            return response.json()
    except Exception as e:
        return {"error": f"Scene service unavailable: {str(e)}"}

async def call_market_tool(ticker: str, use_mock: bool = False) -> Dict[str, Any]:
    """
    Get market data - uses Evan's real API with fallback to mock
    
    Args:
        ticker: Stock symbol (e.g., "AAPL")
        use_mock: Force mock data (for testing)
    
    Returns:
        Market data dict with price, indicators, etc.
    """
    if use_mock or not EVAN_TOOLS_AVAILABLE:
        return mock_market_data(ticker)
    
    try:
        # Call Evan's market API (runs in thread pool since it's sync)
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, evan_get_market_data, ticker)
        
        # Validate result
        if not result or "ticker" not in result:
            print(f"⚠️  Invalid market data for {ticker}, using mock")
            return mock_market_data(ticker)
        
        print(f"✅ Evan's market API: {ticker} @ ${result.get('last')} ({result.get('change_pct')}%)")
        return result
        
    except Exception as e:
        print(f"❌ Evan's market API error: {e}, using mock for {ticker}")
        return mock_market_data(ticker)

async def call_websearch_tool(ticker: str, use_mock: bool = False) -> Dict[str, Any]:
    """
    Get news and sentiment - uses simple news tool (free Yahoo RSS) with fallback to mock
    
    Args:
        ticker: Stock symbol (e.g., "AAPL")
        use_mock: Force mock data (for testing)
    
    Returns:
        News dict with headlines, sentiment, URLs
    """
    if use_mock:
        if SIMPLE_NEWS_AVAILABLE:
            return mock_news_data(ticker)
        return mock_websearch_data(ticker)
    
    # Try simple news tool first (free Yahoo RSS)
    if SIMPLE_NEWS_AVAILABLE:
        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, get_stock_news, ticker)
            
            if result and result.get("news_count", 0) > 0:
                print(f"✅ Simple news API: {ticker} - {result.get('news_count')} articles, sentiment: {result.get('overall_sentiment')}")
                return result
        except Exception as e:
            print(f"⚠️  Simple news error: {e}")
    
    # Try Evan's API as fallback
    if EVAN_TOOLS_AVAILABLE:
        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, evan_search_news, ticker)
            
            if result and "ticker" in result:
                print(f"✅ Evan's search API: {ticker} sentiment = {result.get('sentiment')}")
                return result
        except Exception as e:
            print(f"⚠️  Evan's search API error: {e}")
    
    # Final fallback to mock
    print(f"📰 Using mock news for {ticker}")
    if SIMPLE_NEWS_AVAILABLE:
        return mock_news_data(ticker)
    return mock_websearch_data(ticker)

async def call_profile_tool() -> Dict[str, Any]:
    """Get user profile and memory from Profile Store"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:5005/profile", timeout=1.0)
            return response.json()
    except Exception as e:
        return {"error": f"Profile service unavailable: {str(e)}"}

# Mock functions for testing when services aren't running
def mock_scene_data() -> Dict[str, Any]:
    return {
        "ticker": "AAPL",
        "price": 174.35,
        "platform": "tradingview",
        "hover": {"over_button": "sell", "duration_ms": 2300},
        "detected_elements": [
            {"type": "button", "label": "Buy", "bbox": {"x": 800, "y": 500}},
            {"type": "button", "label": "Sell", "bbox": {"x": 870, "y": 500}}
        ]
    }

def mock_market_data(ticker: str) -> Dict[str, Any]:
    """Mock market data matching Evan's API format"""
    import random
    
    mock_prices = {
        "AAPL": 174.35,
        "TSLA": 242.80,
        "NVDA": 495.20,
        "SPY": 450.10,
        "MSFT": 378.50,
    }
    
    base_price = mock_prices.get(ticker, 100.00)
    change_pct = random.uniform(-2.5, 2.5)
    
    return {
        "ticker": ticker,
        "last": base_price,
        "change_pct": round(change_pct, 2),
        "volume_1m": random.randint(50000, 500000),
        "volume_5m_avg": random.randint(40000, 450000),
        "day_high": round(base_price * 1.02, 2),
        "day_low": round(base_price * 0.98, 2),
        "prev_close": round(base_price * (1 - change_pct/100), 2),
        "indicators": {
            "ema_20": round(base_price * 0.998, 2),
            "ema_50": round(base_price * 1.005, 2),
            "rsi_14": round(random.uniform(40, 65), 1),
            "macd": {
                "value": round(random.uniform(-1.0, 1.0), 2),
                "signal": round(random.uniform(-0.8, 0.8), 2),
                "histogram": round(random.uniform(-0.3, 0.3), 2)
            }
        }
    }

def mock_websearch_data(ticker: str) -> Dict[str, Any]:
    """Mock web search data matching Evan's API format"""
    import random
    
    mock_headlines = {
        "AAPL": [
            "Apple announces new product lineup, shares surge",
            "AAPL sees strong demand in China market",
            "Analysts upgrade Apple stock target"
        ],
        "TSLA": [
            "Tesla reports record deliveries for quarter",
            "TSLA stock rallies on production news",
            "Electric vehicle demand boosts Tesla"
        ],
        "NVDA": [
            "Nvidia AI chip demand exceeds expectations",
            "NVDA stock hits new high on datacenter growth",
            "GPU sales surge as AI adoption accelerates"
        ]
    }
    
    headlines = mock_headlines.get(ticker, [
        f"{ticker} stock shows strong performance",
        f"Investors bullish on {ticker}",
        f"{ticker} meets quarterly expectations"
    ])
    
    sentiment = random.uniform(0.2, 0.8)
    
    return {
        "ticker": ticker,
        "summary": f"Recent news for {ticker}: {', '.join(headlines)}",
        "source_urls": [
            f"https://example.com/news/{ticker.lower()}-1",
            f"https://example.com/news/{ticker.lower()}-2"
        ],
        "sentiment": round(sentiment, 2),
        "headline_count": len(headlines)
    }

def mock_profile_data() -> Dict[str, Any]:
    return {
        "user_id": "dev",
        "strategy": "breakout",
        "risk_tolerance": "moderate",
        "memory_items": [
            {"fact": "Prefers breakout entries with volume confirmation", "usage_count": 12},
            {"fact": "Uses stop-losses consistently", "usage_count": 8}
        ]
    }