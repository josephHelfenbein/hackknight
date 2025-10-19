"""
Simple News Tool - Uses free APIs to get stock news
No API key required for basic functionality
"""
import requests
from typing import Dict, Any, List
from datetime import datetime, timedelta

def get_stock_news(ticker: str, limit: int = 5) -> Dict[str, Any]:
    """
    Get recent news for a stock ticker using free sources
    
    Returns:
    {
        "ticker": "AAPL",
        "news_count": 5,
        "articles": [
            {
                "title": "Apple announces new iPhone",
                "summary": "Apple unveiled...",
                "sentiment": "positive",
                "source": "Reuters",
                "published": "2024-01-15T10:30:00Z"
            }
        ],
        "overall_sentiment": "positive",
        "sentiment_score": 0.65
    }
    """
    
    try:
        # Use Yahoo Finance RSS feed (free, no API key)
        url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={ticker}&region=US&lang=en-US"
        
        response = requests.get(url, timeout=3)
        
        if response.status_code == 200:
            # Parse RSS feed
            articles = parse_yahoo_rss(response.text, limit)
            
            # Calculate sentiment from titles
            sentiment_score, overall_sentiment = calculate_sentiment_from_titles(articles)
            
            return {
                "ticker": ticker,
                "news_count": len(articles),
                "articles": articles,
                "overall_sentiment": overall_sentiment,
                "sentiment_score": sentiment_score,
                "source": "yahoo_finance",
                "timestamp": datetime.now().isoformat()
            }
        else:
            return get_fallback_news(ticker)
            
    except Exception as e:
        print(f"News API error for {ticker}: {e}")
        return get_fallback_news(ticker)

def parse_yahoo_rss(rss_text: str, limit: int) -> List[Dict[str, Any]]:
    """Parse Yahoo Finance RSS feed"""
    import xml.etree.ElementTree as ET
    
    articles = []
    
    try:
        root = ET.fromstring(rss_text)
        items = root.findall('.//item')[:limit]
        
        for item in items:
            title = item.find('title')
            link = item.find('link')
            pubDate = item.find('pubDate')
            description = item.find('description')
            
            articles.append({
                "title": title.text if title is not None else "No title",
                "summary": description.text[:200] if description is not None else "",
                "url": link.text if link is not None else "",
                "published": pubDate.text if pubDate is not None else "",
                "source": "Yahoo Finance"
            })
    except Exception as e:
        print(f"RSS parse error: {e}")
    
    return articles

def calculate_sentiment_from_titles(articles: List[Dict[str, Any]]) -> tuple:
    """Simple sentiment analysis from article titles"""
    
    positive_words = ['surge', 'gain', 'rise', 'up', 'high', 'beat', 'strong', 'growth', 
                      'profit', 'success', 'bullish', 'rally', 'soar', 'jump', 'boost']
    negative_words = ['fall', 'drop', 'down', 'low', 'miss', 'weak', 'loss', 'decline',
                      'bearish', 'crash', 'plunge', 'sink', 'slump', 'concern', 'risk']
    
    positive_count = 0
    negative_count = 0
    
    for article in articles:
        title_lower = article.get('title', '').lower()
        
        for word in positive_words:
            if word in title_lower:
                positive_count += 1
        
        for word in negative_words:
            if word in title_lower:
                negative_count += 1
    
    total = positive_count + negative_count
    
    if total == 0:
        return 0.0, "neutral"
    
    sentiment_score = (positive_count - negative_count) / total
    
    if sentiment_score > 0.3:
        overall_sentiment = "positive"
    elif sentiment_score < -0.3:
        overall_sentiment = "negative"
    else:
        overall_sentiment = "neutral"
    
    return sentiment_score, overall_sentiment

def get_fallback_news(ticker: str) -> Dict[str, Any]:
    """Fallback when news API is unavailable"""
    return {
        "ticker": ticker,
        "news_count": 0,
        "articles": [],
        "overall_sentiment": "neutral",
        "sentiment_score": 0.0,
        "source": "fallback",
        "timestamp": datetime.now().isoformat(),
        "error": "News unavailable"
    }

# Mock news for testing
def mock_news_data(ticker: str) -> Dict[str, Any]:
    """Mock news data for testing"""
    
    mock_articles = {
        "AAPL": [
            {"title": "Apple Reports Strong Q4 Earnings", "sentiment": "positive"},
            {"title": "iPhone Sales Beat Expectations", "sentiment": "positive"},
            {"title": "Apple Announces New AI Features", "sentiment": "positive"}
        ],
        "TSLA": [
            {"title": "Tesla Production Targets Under Scrutiny", "sentiment": "negative"},
            {"title": "Musk Faces Regulatory Challenges", "sentiment": "negative"},
            {"title": "Tesla Stock Volatile on Mixed Signals", "sentiment": "neutral"}
        ],
        "NVDA": [
            {"title": "NVIDIA AI Chip Demand Surges", "sentiment": "positive"},
            {"title": "Data Center Revenue Hits Record High", "sentiment": "positive"},
            {"title": "NVIDIA Stock Reaches New Highs", "sentiment": "positive"}
        ]
    }
    
    articles = mock_articles.get(ticker, [
        {"title": f"{ticker} Market Update", "sentiment": "neutral"}
    ])
    
    # Calculate sentiment
    positive = sum(1 for a in articles if a["sentiment"] == "positive")
    negative = sum(1 for a in articles if a["sentiment"] == "negative")
    total = len(articles)
    
    sentiment_score = (positive - negative) / total if total > 0 else 0.0
    
    if sentiment_score > 0.3:
        overall_sentiment = "positive"
    elif sentiment_score < -0.3:
        overall_sentiment = "negative"
    else:
        overall_sentiment = "neutral"
    
    return {
        "ticker": ticker,
        "news_count": len(articles),
        "articles": articles,
        "overall_sentiment": overall_sentiment,
        "sentiment_score": sentiment_score,
        "source": "mock",
        "timestamp": datetime.now().isoformat(),
        "mock": True
    }
