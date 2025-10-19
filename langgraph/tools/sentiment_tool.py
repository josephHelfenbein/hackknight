"""
News Sentiment Tool - Integrates with API for news sentiment analysis
Optimized for trading decisions with numerical sentiment scores
"""

import requests
import json
from typing import Dict, Any, List
from datetime import datetime

class NewsSentimentTool:
    """
    Tool for fetching news and sentiment analysis for trading decisions
    """
    
    def __init__(self, api_base_url: str = "http://localhost:8000"):
        self.api_base_url = api_base_url
        self.cache = {}  # Intelligent cache for sentiment data
        self.cache_hits = 0
        self.api_calls = 0
        
    async def get_ticker_sentiment(self, ticker: str, hours_back: int = 24) -> Dict[str, Any]:
        """
        Get news sentiment for a ticker
        
        Returns:
        {
            "ticker": "AAPL",
            "sentiment_score": 0.65,  # -1.0 (very negative) to 1.0 (very positive)
            "confidence": 0.85,       # 0.0 to 1.0
            "news_count": 12,         # Number of articles analyzed
            "summary": "Mixed sentiment with positive earnings outlook",
            "key_themes": ["earnings", "iPhone sales", "AI integration"],
            "articles": [
                {
                    "title": "Apple Reports Strong Q4 Earnings",
                    "sentiment": 0.8,
                    "source": "Reuters",
                    "timestamp": "2024-01-15T10:30:00Z"
                }
            ]
        }
        """
        
        # Smart caching based on trading hours and news patterns
        cache_key = f"{ticker}_{hours_back}"
        if cache_key in self.cache:
            cached_time, cached_data = self.cache[cache_key]
            
            # Cache duration based on market conditions
            current_hour = datetime.now().hour
            
            # During market hours (9:30 AM - 4 PM ET): cache 30 minutes
            # After hours: cache 2 hours (news rarely changes)
            # Weekends: cache 4 hours
            if 9 <= current_hour <= 16:  # Market hours
                cache_duration = 1800  # 30 minutes
            elif current_hour < 9 or current_hour > 16:  # After hours
                cache_duration = 7200   # 2 hours
            else:  # Weekends/holidays
                cache_duration = 14400  # 4 hours
            
            if (datetime.now().timestamp() - cached_data["timestamp"]) < cache_duration:
                # Update hit counter and return cached data
                self.cache[cache_key]["hits"] += 1
                self.cache_hits += 1
                return cached_data["data"]
        
        try:
            # Call your API guy's sentiment service
            response = requests.get(
                f"{self.api_base_url}/sentiment/{ticker}",
                params={
                    "hours_back": hours_back,
                    "include_articles": True,
                    "min_confidence": 0.6  # Only high-confidence sentiment
                },
                timeout=5  # Fast timeout for trading
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Cache the result with metadata
                self.cache[cache_key] = {
                    "timestamp": datetime.now().timestamp(),
                    "data": data,
                    "hits": 0
                }
                self.api_calls += 1
                
                return data
            else:
                return self._fallback_sentiment(ticker)
                
        except Exception as e:
            print(f"Sentiment API error for {ticker}: {e}")
            return self._fallback_sentiment(ticker)
    
    def _fallback_sentiment(self, ticker: str) -> Dict[str, Any]:
        """Fallback when sentiment API is unavailable"""
        return {
            "ticker": ticker,
            "sentiment_score": 0.0,  # Neutral
            "confidence": 0.0,
            "news_count": 0,
            "summary": "Sentiment data unavailable",
            "key_themes": [],
            "articles": [],
            "error": "API unavailable"
        }
    
    def interpret_sentiment_for_trading(self, sentiment_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert raw sentiment to trading-relevant insights
        """
        sentiment_score = sentiment_data.get("sentiment_score", 0.0)
        confidence = sentiment_data.get("confidence", 0.0)
        news_count = sentiment_data.get("news_count", 0)
        
        # Trading interpretation
        if confidence < 0.5 or news_count < 3:
            trading_signal = "insufficient_data"
            advice = "Not enough reliable news for sentiment-based decisions"
        elif sentiment_score > 0.6:
            trading_signal = "bullish"
            advice = f"Strong positive sentiment ({sentiment_score:.2f}) - consider buying opportunities"
        elif sentiment_score < -0.6:
            trading_signal = "bearish" 
            advice = f"Strong negative sentiment ({sentiment_score:.2f}) - consider selling or avoiding"
        elif sentiment_score > 0.2:
            trading_signal = "mildly_bullish"
            advice = f"Mild positive sentiment ({sentiment_score:.2f}) - cautiously optimistic"
        elif sentiment_score < -0.2:
            trading_signal = "mildly_bearish"
            advice = f"Mild negative sentiment ({sentiment_score:.2f}) - exercise caution"
        else:
            trading_signal = "neutral"
            advice = f"Neutral sentiment ({sentiment_score:.2f}) - focus on technical analysis"
        
        return {
            "trading_signal": trading_signal,
            "advice": advice,
            "sentiment_score": sentiment_score,
            "confidence": confidence,
            "summary": sentiment_data.get("summary", ""),
            "key_themes": sentiment_data.get("key_themes", [])
        }

# Integration with existing tool wrapper
async def call_sentiment_tool(ticker: str) -> Dict[str, Any]:
    """
    Call sentiment analysis tool for trading decisions
    """
    sentiment_tool = NewsSentimentTool()
    
    # Get raw sentiment data
    sentiment_data = await sentiment_tool.get_ticker_sentiment(ticker)
    
    # Convert to trading insights
    trading_insights = sentiment_tool.interpret_sentiment_for_trading(sentiment_data)
    
    return {
        "ticker": ticker,
        "sentiment": trading_insights,
        "raw_data": sentiment_data,
        "timestamp": datetime.now().isoformat()
    }

# Mock sentiment data for testing
def mock_sentiment_data(ticker: str) -> Dict[str, Any]:
    """Mock sentiment data for testing when API is not available"""
    
    # Realistic mock data based on ticker
    mock_sentiments = {
        "AAPL": {
            "sentiment_score": 0.45,
            "confidence": 0.82,
            "news_count": 8,
            "summary": "Positive earnings outlook offset by supply chain concerns",
            "key_themes": ["earnings", "iPhone", "supply chain"]
        },
        "TSLA": {
            "sentiment_score": -0.25,
            "confidence": 0.75,
            "news_count": 15,
            "summary": "Mixed sentiment on production targets and regulatory issues",
            "key_themes": ["production", "regulation", "competition"]
        },
        "NVDA": {
            "sentiment_score": 0.78,
            "confidence": 0.90,
            "news_count": 12,
            "summary": "Strong AI demand driving very positive sentiment",
            "key_themes": ["AI", "data centers", "gaming"]
        }
    }
    
    base_data = mock_sentiments.get(ticker, {
        "sentiment_score": 0.1,
        "confidence": 0.6,
        "news_count": 5,
        "summary": f"Mixed sentiment for {ticker}",
        "key_themes": ["general market"]
    })
    
    return {
        "ticker": ticker,
        "sentiment": NewsSentimentTool().interpret_sentiment_for_trading(base_data),
        "raw_data": {
            **base_data,
            "articles": [
                {
                    "title": f"{ticker} Market Update",
                    "sentiment": base_data["sentiment_score"],
                    "source": "Mock News",
                    "timestamp": datetime.now().isoformat()
                }
            ]
        },
        "timestamp": datetime.now().isoformat(),
        "mock": True
    }