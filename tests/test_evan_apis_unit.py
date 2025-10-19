"""
Unit tests for Evan's API tools
Tests each tool independently to ensure they work correctly
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from langgraph.tools.get_market_tool import get_market_data, generate_mock_market_data
from langgraph.tools.websearch_tool import search_ticker_news
from langgraph.tools.indicators import calculate_ema, calculate_rsi, calculate_macd
from langgraph.tools.sentiment import analyze_sentiment, get_sentiment_label
import numpy as np


def test_market_data_structure():
    """Test that market data returns correct structure"""
    print("\n🧪 TEST: Market Data Structure")
    print("=" * 60)
    
    result = get_market_data("AAPL")
    
    # Check required fields
    required_fields = ["ticker", "ts", "last", "volume_1m", "indicators"]
    for field in required_fields:
        assert field in result, f"Missing field: {field}"
        print(f"  ✅ {field}: {result[field]}")
    
    # Check indicators structure
    indicators = result["indicators"]
    assert isinstance(indicators, dict), "Indicators should be a dict"
    print(f"  ✅ Indicators: {list(indicators.keys())}")
    
    print("✅ PASSED: Market data structure is correct")


def test_market_data_cache():
    """Test that caching works"""
    print("\n🧪 TEST: Market Data Caching")
    print("=" * 60)
    
    import time
    
    # First call
    start = time.time()
    result1 = get_market_data("TSLA")
    time1 = (time.time() - start) * 1000
    print(f"  First call: {time1:.2f}ms")
    
    # Second call (should be cached)
    start = time.time()
    result2 = get_market_data("TSLA")
    time2 = (time.time() - start) * 1000
    print(f"  Cached call: {time2:.2f}ms")
    
    # Cache should be much faster
    assert time2 < time1 / 10, "Cache should be at least 10x faster"
    assert result1 == result2, "Cached result should match"
    
    print(f"✅ PASSED: Cache is {time1/time2:.1f}x faster")


def test_indicators_calculation():
    """Test technical indicators"""
    print("\n🧪 TEST: Technical Indicators")
    print("=" * 60)
    
    # Sample price data (uptrend)
    prices = np.array([100, 102, 104, 103, 105, 107, 106, 108, 110, 109,
                       111, 113, 112, 114, 116, 115, 117, 119, 118, 120])
    
    # Test EMA
    ema_20 = calculate_ema(prices, 20)
    assert isinstance(ema_20, float), "EMA should return float"
    assert 100 < ema_20 < 120, "EMA should be within price range"
    print(f"  ✅ EMA-20: ${ema_20:.2f}")
    
    # Test RSI
    rsi = calculate_rsi(prices, 14)
    assert isinstance(rsi, float), "RSI should return float"
    assert 0 <= rsi <= 100, "RSI should be 0-100"
    assert rsi > 50, "RSI should be >50 for uptrend"
    print(f"  ✅ RSI-14: {rsi:.1f} (uptrend detected)")
    
    # Test MACD
    macd = calculate_macd(prices)
    assert "value" in macd, "MACD should have value"
    assert "signal" in macd, "MACD should have signal"
    assert "histogram" in macd, "MACD should have histogram"
    print(f"  ✅ MACD: {macd}")
    
    print("✅ PASSED: All indicators calculate correctly")


def test_sentiment_analysis():
    """Test sentiment analysis"""
    print("\n🧪 TEST: Sentiment Analysis")
    print("=" * 60)
    
    # Test bullish headlines
    bullish = [
        "Apple stock surges on strong earnings beat",
        "AAPL gains momentum as analysts upgrade",
        "Record sales drive Apple to new high"
    ]
    score = analyze_sentiment(bullish)
    assert score > 0.3, "Should detect bullish sentiment"
    label = get_sentiment_label(score)
    print(f"  ✅ Bullish: {score:.2f} ({label})")
    
    # Test bearish headlines
    bearish = [
        "Tesla stock plunges on disappointing numbers",
        "TSLA falls as analysts downgrade",
        "Weak demand causes Tesla to drop"
    ]
    score = analyze_sentiment(bearish)
    assert score < -0.3, "Should detect bearish sentiment"
    label = get_sentiment_label(score)
    print(f"  ✅ Bearish: {score:.2f} ({label})")
    
    # Test neutral
    neutral = [
        "Apple announces product event",
        "AAPL schedules earnings call"
    ]
    score = analyze_sentiment(neutral)
    assert -0.2 < score < 0.2, "Should detect neutral sentiment"
    label = get_sentiment_label(score)
    print(f"  ✅ Neutral: {score:.2f} ({label})")
    
    print("✅ PASSED: Sentiment analysis working correctly")


def test_web_search_structure():
    """Test web search returns correct structure"""
    print("\n🧪 TEST: Web Search Structure")
    print("=" * 60)
    
    result = search_ticker_news("NVDA", max_results=3)
    
    # Check required fields
    required_fields = ["ticker", "summary", "source_urls", "sentiment", "headline_count"]
    for field in required_fields:
        assert field in result, f"Missing field: {field}"
        print(f"  ✅ {field}: {result[field]}")
    
    # Check sentiment is valid
    sentiment = result["sentiment"]
    assert -1.0 <= sentiment <= 1.0, "Sentiment should be -1.0 to 1.0"
    
    print("✅ PASSED: Web search structure is correct")


def test_mock_data_consistency():
    """Test that mock data is consistent"""
    print("\n🧪 TEST: Mock Data Consistency")
    print("=" * 60)
    
    # Generate mock data multiple times
    mock1 = generate_mock_market_data("AAPL")
    mock2 = generate_mock_market_data("AAPL")
    
    # Ticker should be consistent
    assert mock1["ticker"] == mock2["ticker"] == "AAPL"
    print(f"  ✅ Ticker consistent: AAPL")
    
    # Structure should be consistent
    assert set(mock1.keys()) == set(mock2.keys())
    print(f"  ✅ Structure consistent: {list(mock1.keys())}")
    
    # Indicators should exist
    assert "indicators" in mock1
    assert "rsi_14" in mock1["indicators"]
    print(f"  ✅ Indicators present: {list(mock1['indicators'].keys())}")
    
    print("✅ PASSED: Mock data is consistent")


def run_all_tests():
    """Run all unit tests"""
    print("\n" + "=" * 60)
    print("🔬 EVAN'S API UNIT TESTS")
    print("=" * 60)
    
    tests = [
        test_market_data_structure,
        test_market_data_cache,
        test_indicators_calculation,
        test_sentiment_analysis,
        test_web_search_structure,
        test_mock_data_consistency
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"❌ FAILED: {test.__name__}")
            print(f"   Error: {e}")
            failed += 1
        except Exception as e:
            print(f"❌ ERROR: {test.__name__}")
            print(f"   Error: {e}")
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"📊 RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
