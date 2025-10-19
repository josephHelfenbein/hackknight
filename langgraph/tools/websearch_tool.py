"""
Web Search Tool - Searches DuckDuckGo for ticker news and performs sentiment analysis
Part of Week 1-2 tasks for API Kid
"""

import os
import time
from typing import Dict, List
from datetime import datetime
from cachetools import TTLCache

# Try to import duckduckgo_search (will be installed later)
try:
    from duckduckgo_search import DDGS
    DDGS_AVAILABLE = True
except ImportError:
    DDGS_AVAILABLE = False
    print("Warning: duckduckgo-search not installed. Install with: pip3 install duckduckgo-search")

try:
    from .sentiment import analyze_sentiment
    SENTIMENT_AVAILABLE = True
except ImportError:
    SENTIMENT_AVAILABLE = False

# 5-minute cache for search results - news doesn't change that fast
# This prevents excessive API calls while keeping sentiment reasonably fresh
search_cache = TTLCache(maxsize=50, ttl=300)


class RateLimiter:
    """Rate limiter to prevent excessive API calls"""
    
    def __init__(self, max_calls: int, period: int):
        """
        Args:
            max_calls: Maximum number of calls allowed
            period: Time period in seconds
        """
        self.max_calls = max_calls
        self.period = period
        self.calls = []
    
    def allow(self) -> bool:
        """Check if a call is allowed under rate limit"""
        now = time.time()
        
        # Remove calls outside the time window
        self.calls = [call_time for call_time in self.calls if call_time > now - self.period]
        
        # Check if we're under the limit
        if len(self.calls) < self.max_calls:
            self.calls.append(now)
            return True
        
        return False


# Initialize rate limiter: 10 searches per minute
rate_limiter = RateLimiter(max_calls=10, period=60)


def search_ticker_news(ticker: str, max_results: int = 5) -> Dict:
    """
    Search DuckDuckGo for recent news about a ticker and analyze sentiment
    
    Args:
        ticker: Stock ticker symbol (e.g., "AAPL")
        max_results: Maximum number of results to return
    
    Returns:
        Dict containing:
        - ticker: str
        - summary: str (brief summary of headlines)
        - source_urls: List[str] (URLs to news articles)
        - sentiment: float (-1.0 to 1.0)
        - timestamp: str (ISO format)
    """
    # Check cache first
    cache_key = f"{ticker}:{max_results}"
    if cache_key in search_cache:
        print(f"Returning cached results for {ticker}")
        return search_cache[cache_key]
    
    # Check rate limit
    if not rate_limiter.allow():
        return {
            "ticker": ticker,
            "error": "Rate limit exceeded (max 10 searches per minute)",
            "summary": "Rate limit reached",
            "source_urls": [],
            "sentiment": 0.0,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    
    # If DuckDuckGo not available, return mock data
    if not DDGS_AVAILABLE:
        return generate_mock_news(ticker)
    
    try:
        # Search DuckDuckGo
        query = f"{ticker} stock news"
        results = DDGS().news(query, max_results=max_results)
        
        # Extract headlines and URLs
        headlines = [result.get('title', '') for result in results]
        urls = [result.get('url', '') for result in results]
        
        # Analyze sentiment
        if SENTIMENT_AVAILABLE and headlines:
            sentiment_score = analyze_sentiment(headlines)
        else:
            sentiment_score = 0.0
        
        # Build summary
        summary = f"Recent news for {ticker}: {', '.join(headlines[:3])}"
        
        # Build result
        result = {
            "ticker": ticker,
            "summary": summary,
            "source_urls": urls,
            "sentiment": sentiment_score,
            "headline_count": len(headlines),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
        
        # Cache the result
        search_cache[cache_key] = result
        
        return result
    
    except Exception as e:
        print(f"Error searching for {ticker}: {e}")
        return generate_mock_news(ticker)


def generate_mock_news(ticker: str) -> Dict:
    """
    Generate mock news data for testing
    
    Args:
        ticker: Stock ticker symbol
    
    Returns:
        Mock news dict
    """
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
        ],
        "SPY": [
            "S&P 500 index reaches new milestone",
            "Market sentiment remains positive",
            "ETF flows show investor confidence"
        ]
    }
    
    headlines = mock_headlines.get(ticker, [
        f"{ticker} stock shows strong performance",
        f"Investors bullish on {ticker}",
        f"{ticker} meets quarterly expectations"
    ])
    
    # Random sentiment bias
    sentiment = random.uniform(0.2, 0.8)  # Slightly bullish
    
    return {
        "ticker": ticker,
        "summary": f"Recent news for {ticker}: {', '.join(headlines)}",
        "source_urls": [
            f"https://example.com/news/{ticker.lower()}-1",
            f"https://example.com/news/{ticker.lower()}-2",
            f"https://example.com/news/{ticker.lower()}-3"
        ],
        "sentiment": round(sentiment, 2),
        "headline_count": len(headlines),
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "note": "Mock data - DuckDuckGo search not available"
    }


# Command-line testing
if __name__ == "__main__":
    import sys
    import json
    
    test_ticker = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    
    print(f"Testing web search for {test_ticker}...")
    print(f"DuckDuckGo available: {DDGS_AVAILABLE}")
    print()
    
    # Test search
    result = search_ticker_news(test_ticker)
    print(json.dumps(result, indent=2))
    
    # Test rate limiter
    print("\nTesting rate limiter (trying 12 searches)...")
    for i in range(12):
        allowed = rate_limiter.allow()
        print(f"  Search {i+1}: {'✓ Allowed' if allowed else '✗ Rate limited'}")
    
    print("\nWeb search tool test complete!")

