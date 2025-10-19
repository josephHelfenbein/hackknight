"""
Complete System Test - Tests all critical features for hackathon
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from langgraph.tools.simple_news_tool import get_stock_news, mock_news_data
from langgraph.tools.tool_wrapper import call_market_tool, call_websearch_tool
from langgraph.nodes.tool_orchestrator import decide_tool_calls_node, is_valid_stock_ticker
from langgraph.nodes.message_generator import generate_contextual_message_node

async def test_news_api():
    """Test 1: News API works"""
    print("\n" + "="*60)
    print("TEST 1: News API")
    print("="*60)
    
    # Test with AAPL
    print("\n📰 Testing news for AAPL...")
    news = get_stock_news("AAPL", limit=3)
    
    assert news is not None, "News should not be None"
    assert news["ticker"] == "AAPL", "Ticker should be AAPL"
    assert "news_count" in news, "Should have news_count"
    assert "overall_sentiment" in news, "Should have overall_sentiment"
    
    print(f"✅ Got {news['news_count']} articles")
    print(f"✅ Sentiment: {news['overall_sentiment']} ({news['sentiment_score']:.2f})")
    
    if news['news_count'] > 0:
        print(f"✅ First article: {news['articles'][0]['title']}")
    
    print("\n✅ TEST 1 PASSED: News API works!\n")
    return True

async def test_currency_filtering():
    """Test 2: Currency filtering works"""
    print("\n" + "="*60)
    print("TEST 2: Currency Filtering")
    print("="*60)
    
    # Test valid tickers
    valid_tickers = ["AAPL", "TSLA", "NVDA", "MSFT"]
    for ticker in valid_tickers:
        assert is_valid_stock_ticker(ticker), f"{ticker} should be valid"
        print(f"✅ {ticker} is valid")
    
    # Test invalid tickers
    invalid_tickers = ["DXY", "EURUSD", "VIX", "TNX"]
    for ticker in invalid_tickers:
        assert not is_valid_stock_ticker(ticker), f"{ticker} should be invalid"
        print(f"✅ {ticker} is filtered out")
    
    print("\n✅ TEST 2 PASSED: Currency filtering works!\n")
    return True

async def test_tool_orchestrator():
    """Test 3: Tool orchestrator filters currencies"""
    print("\n" + "="*60)
    print("TEST 3: Tool Orchestrator")
    print("="*60)
    
    # Test with valid ticker
    state_aapl = {
        "context_classification": "ticker_hover",
        "safety_assessment": {},
        "dom_context": {"ticker": "AAPL"},
        "user_preferences": {"tool_calling_enabled": True}
    }
    
    result_aapl = decide_tool_calls_node(state_aapl)
    print(f"✅ AAPL tool decisions: {result_aapl['tool_decisions']}")
    assert len(result_aapl['tool_decisions']) > 0, "Should call tools for AAPL"
    
    # Test with currency
    state_dxy = {
        "context_classification": "ticker_hover",
        "safety_assessment": {},
        "dom_context": {"ticker": "DXY"},
        "user_preferences": {"tool_calling_enabled": True}
    }
    
    result_dxy = decide_tool_calls_node(state_dxy)
    print(f"✅ DXY tool decisions: {result_dxy['tool_decisions']}")
    assert len(result_dxy['tool_decisions']) == 0, "Should NOT call tools for DXY"
    
    print("\n✅ TEST 3 PASSED: Tool orchestrator filters correctly!\n")
    return True

async def test_message_generator():
    """Test 4: Message generator creates good messages"""
    print("\n" + "="*60)
    print("TEST 4: Message Generator")
    print("="*60)
    
    # Test with AAPL and tool results
    state = {
        "context_classification": "ticker_hover",
        "safety_assessment": {},
        "applicable_rules": [],
        "tool_results": {
            "market_data": {
                "ticker": "AAPL",
                "last": 174.35,
                "change_pct": 1.96
            },
            "web_search": {
                "ticker": "AAPL",
                "news_count": 3,
                "overall_sentiment": "positive",
                "sentiment_score": 0.65
            }
        },
        "user_preferences": {},
        "dom_context": {"ticker": "AAPL", "price": 174.35},
        "cursor_context": {}
    }
    
    result = generate_contextual_message_node(state)
    message = result["message_content"]
    
    print(f"✅ Message type: {message['message_type']}")
    print(f"✅ Advice: {message['short_advice']}")
    print(f"✅ Show overlay: {message['show_overlay']}")
    
    assert message["show_overlay"] == True, "Should show overlay for AAPL"
    assert "AAPL" in message["short_advice"], "Should mention AAPL"
    
    # Test with DXY (should not show)
    state_dxy = {
        **state,
        "dom_context": {"ticker": "DXY", "price": 98.54}
    }
    
    result_dxy = generate_contextual_message_node(state_dxy)
    message_dxy = result_dxy["message_content"]
    
    print(f"✅ DXY show overlay: {message_dxy['show_overlay']}")
    assert message_dxy["show_overlay"] == False, "Should NOT show overlay for DXY"
    
    print("\n✅ TEST 4 PASSED: Message generator works!\n")
    return True

async def test_tool_calls():
    """Test 5: Tool calls work end-to-end"""
    print("\n" + "="*60)
    print("TEST 5: Tool Calls End-to-End")
    print("="*60)
    
    # Test market data
    print("\n📊 Testing market data...")
    market_data = await call_market_tool("AAPL", use_mock=False)
    assert market_data is not None, "Market data should not be None"
    assert market_data["ticker"] == "AAPL", "Ticker should be AAPL"
    print(f"✅ Market data: AAPL @ ${market_data['last']} ({market_data['change_pct']}%)")
    
    # Test news
    print("\n📰 Testing news...")
    news_data = await call_websearch_tool("AAPL", use_mock=False)
    assert news_data is not None, "News data should not be None"
    assert news_data["ticker"] == "AAPL", "Ticker should be AAPL"
    print(f"✅ News data: {news_data.get('news_count', 0)} articles, sentiment: {news_data.get('overall_sentiment', 'N/A')}")
    
    print("\n✅ TEST 5 PASSED: Tool calls work!\n")
    return True

async def run_all_tests():
    """Run all tests"""
    print("\n" + "="*60)
    print("🚀 RUNNING COMPLETE SYSTEM TESTS")
    print("="*60)
    
    tests = [
        ("News API", test_news_api),
        ("Currency Filtering", test_currency_filtering),
        ("Tool Orchestrator", test_tool_orchestrator),
        ("Message Generator", test_message_generator),
        ("Tool Calls End-to-End", test_tool_calls)
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            await test_func()
            passed += 1
        except Exception as e:
            print(f"\n❌ TEST FAILED: {test_name}")
            print(f"   Error: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n" + "="*60)
    print(f"📊 TEST RESULTS: {passed} passed, {failed} failed")
    print("="*60)
    
    if failed == 0:
        print("\n🎉 ALL TESTS PASSED! System is ready for hackathon!")
        print("\n✅ Next steps:")
        print("   1. Run: python langgraph/integration_bridge.py")
        print("   2. Run: cd electron && npm start")
        print("   3. Test with AAPL in TradingView")
        return True
    else:
        print("\n❌ Some tests failed. Fix issues before proceeding.")
        return False

if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
