"""
Market Data Tool - Fetches real-time market data and technical indicators
Uses yfinance for market data with caching to minimize API calls
"""

import os
import time
from typing import Dict, Optional
from datetime import datetime
from cachetools import TTLCache

# Import yfinance only if not in mock mode (optional dependency)
try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False
    print("Warning: yfinance not installed. Only mock mode will work.")

try:
    from .indicators import calculate_ema, calculate_rsi, calculate_macd
    INDICATORS_AVAILABLE = True
except ImportError:
    INDICATORS_AVAILABLE = False
    print("Warning: indicators module not available. Indicators will be simulated.")

# 30-second cache - stocks change fast during trading hours
# This balances freshness with API rate limits
market_cache = TTLCache(maxsize=100, ttl=30)

# Mock mode flag (set via environment variable)
MOCK_MODE = os.getenv("MOCK_MODE", "false").lower() == "true"


def get_market_data(ticker: str) -> Dict:
    """
    Fetch real-time market data and technical indicators for a ticker
    
    Args:
        ticker: Stock ticker symbol (e.g., "AAPL")
    
    Returns:
        market_json dict containing quote data and indicators
    """
    # Check cache first
    if ticker in market_cache:
        return market_cache[ticker]
    
    # Use mock data if in mock mode
    if MOCK_MODE:
        market_json = generate_mock_market_data(ticker)
    else:
        market_json = fetch_real_market_data(ticker)
    
    # Cache the result
    market_cache[ticker] = market_json
    
    return market_json


def fetch_real_market_data(ticker: str) -> Dict:
    """
    Fetch real market data from yfinance
    
    Args:
        ticker: Stock ticker symbol
    
    Returns:
        market_json dict with quote and indicators
    """
    if not YFINANCE_AVAILABLE:
        print(f"yfinance not available, using mock data for {ticker}")
        return generate_mock_market_data(ticker)
    
    try:
        # Create ticker object
        stock = yf.Ticker(ticker)
        
        # Get basic info
        info = stock.info
        
        # Get historical data (1 day, 1-minute intervals for intraday indicators)
        hist = stock.history(period="1d", interval="1m")
        
        # Get 50 days of daily data for longer-term indicators
        hist_daily = stock.history(period="60d", interval="1d")
        
        if hist.empty:
            # Fallback to daily data if intraday not available
            hist = hist_daily.tail(100)
        
        # Extract current prices
        current_price = info.get('currentPrice') or info.get('regularMarketPrice')
        if current_price is None and not hist.empty:
            current_price = hist['Close'].iloc[-1]
        
        # Calculate volume metrics
        volume_1m = hist['Volume'].iloc[-1] if not hist.empty else 0
        volume_5m_avg = hist['Volume'].tail(5).mean() if len(hist) >= 5 else volume_1m
        
        # Calculate technical indicators
        close_prices = hist_daily['Close'].values if not hist_daily.empty else hist['Close'].values
        
        indicators = {}
        if INDICATORS_AVAILABLE:
            if len(close_prices) >= 20:
                indicators['ema_20'] = calculate_ema(close_prices, 20)
            if len(close_prices) >= 50:
                indicators['ema_50'] = calculate_ema(close_prices, 50)
            if len(close_prices) >= 14:
                indicators['rsi_14'] = calculate_rsi(close_prices, 14)
            if len(close_prices) >= 26:
                macd_data = calculate_macd(close_prices)
                indicators['macd'] = macd_data
        
        # Build market_json
        market_json = {
            "ticker": ticker,
            "ts": datetime.utcnow().isoformat() + "Z",
            "last": float(current_price) if current_price else None,
            "bid": float(info.get('bid', 0)) if info.get('bid') else None,
            "ask": float(info.get('ask', 0)) if info.get('ask') else None,
            "volume_1m": int(volume_1m),
            "volume_5m_avg": float(volume_5m_avg),
            "day_high": float(info.get('dayHigh', 0)) if info.get('dayHigh') else None,
            "day_low": float(info.get('dayLow', 0)) if info.get('dayLow') else None,
            "prev_close": float(info.get('previousClose', 0)) if info.get('previousClose') else None,
            "change_pct": float(info.get('regularMarketChangePercent', 0)) if info.get('regularMarketChangePercent') else None,
            "indicators": indicators
        }
        
        return market_json
    
    except Exception as e:
        print(f"Error fetching market data for {ticker}: {e}")
        # Return mock data as fallback
        return generate_mock_market_data(ticker)


def generate_mock_market_data(ticker: str) -> Dict:
    """
    Generate mock market data for demo/testing purposes
    
    Args:
        ticker: Stock ticker symbol
    
    Returns:
        market_json dict with simulated data
    """
    # Predefined mock data for common tickers
    mock_prices = {
        "AAPL": 174.35,
        "TSLA": 242.80,
        "NVDA": 495.20,
        "SPY": 450.10,
        "MSFT": 378.50,
        "GOOGL": 140.25,
        "AMZN": 145.80,
        "META": 312.40
    }
    
    base_price = mock_prices.get(ticker, 100.00)
    
    # Add some randomness to make it feel live
    import random
    price_variance = random.uniform(-0.02, 0.02)  # ±2%
    current_price = base_price * (1 + price_variance)
    
    prev_close = base_price
    change_pct = ((current_price - prev_close) / prev_close) * 100
    
    mock_json = {
        "ticker": ticker,
        "ts": datetime.utcnow().isoformat() + "Z",
        "last": round(current_price, 2),
        "bid": round(current_price - 0.02, 2),
        "ask": round(current_price + 0.02, 2),
        "volume_1m": random.randint(50000, 200000),
        "volume_5m_avg": random.randint(40000, 150000),
        "day_high": round(base_price * 1.015, 2),
        "day_low": round(base_price * 0.985, 2),
        "prev_close": base_price,
        "change_pct": round(change_pct, 2),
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
    
    return mock_json


# Command-line testing
if __name__ == "__main__":
    import sys
    import json
    
    test_ticker = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    
    print(f"Testing market tool for {test_ticker}...")
    print(f"Mock mode: {MOCK_MODE}")
    print()
    
    # Test with real data
    result = get_market_data(test_ticker)
    print(json.dumps(result, indent=2))
    
    # Test cache (should be instant)
    print("\nTesting cache (should be instant)...")
    start = time.time()
    cached_result = get_market_data(test_ticker)
    print(f"Cache retrieval time: {(time.time() - start) * 1000:.2f}ms")
    print(f"Results match: {result == cached_result}")

