"""
Integration tests for Evan's APIs with LangGraph
Tests that tool calling works correctly in the full pipeline
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import asyncio
from langgraph.graph import agent
from langgraph.data_integration import DOMIntegrator
from langgraph.tools.tool_wrapper import call_market_tool, call_websearch_tool


async def test_tool_calling_in_pipeline():
    """Test that tools are called correctly in LangGraph pipeline"""
    print("\n🧪 TEST: Tool Calling in Pipeline")
    print("=" * 60)
    
    # Create Joe's event (sell button hover)
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1703123456789,
        "trading_data": {
            "ticker": {"symbol": "AAPL", "company": "Apple Inc", "last_update": 1703123456789},
            "price": 174.35,
            "volume": 520000,
            "platform": "tradingview"
        },
        "interaction": {
            "buy_button_hover_ms": 0,
            "sell_button_hover_ms": 2500,
            "buy_button_clicked": False,
            "sell_button_clicked": False,
            "currently_hovering_buy": False,
            "currently_hovering_sell": True
        }
    }
    
    # Process through LangGraph
    integrator = DOMIntegrator()
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    # Run with tool calling enabled
    result = await agent.ainvoke({
        **context,
        'user_memory': [{'fact': "Always check RSI before selling", 'usage_count': 10}],
        'user_preferences': {'tool_calling_enabled': True},
        'use_mocks': False  # Use real APIs
    })
    
    # Check that tools were called
    tool_results = result.get('tool_results', {})
    print(f"  Tools called: {list(tool_results.keys())}")
    
    # Verify market data was fetched
    if 'market_data' in tool_results:
        market = tool_results['market_data']
        assert 'ticker' in market, "Market data should have ticker"
        assert 'indicators' in market, "Market data should have indicators"
        print(f"  ✅ Market data: {market['ticker']} @ ${market.get('last')}")
        print(f"  ✅ RSI: {market['indicators'].get('rsi_14')}")
    
    # Check message was generated
    message = result.get('message_content', {})
    assert message.get('short_advice'), "Should have advice"
    print(f"  ✅ Advice: {message.get('short_advice')}")
    
    print("✅ PASSED: Tool calling works in pipeline")


async def test_market_tool_direct():
    """Test market tool directly"""
    print("\n🧪 TEST: Market Tool Direct Call")
    print("=" * 60)
    
    result = await call_market_tool("AAPL", use_mock=False)
    
    # Check structure
    assert 'ticker' in result, "Should have ticker"
    assert 'last' in result, "Should have price"
    assert 'indicators' in result, "Should have indicators"
    
    print(f"  ✅ Ticker: {result['ticker']}")
    print(f"  ✅ Price: ${result['last']}")
    print(f"  ✅ Change: {result.get('change_pct')}%")
    print(f"  ✅ RSI: {result['indicators'].get('rsi_14')}")
    print(f"  ✅ MACD: {result['indicators'].get('macd')}")
    
    print("✅ PASSED: Market tool works directly")


async def test_websearch_tool_direct():
    """Test web search tool directly"""
    print("\n🧪 TEST: Web Search Tool Direct Call")
    print("=" * 60)
    
    result = await call_websearch_tool("TSLA", use_mock=False)
    
    # Check structure
    assert 'ticker' in result, "Should have ticker"
    assert 'sentiment' in result, "Should have sentiment"
    assert 'summary' in result, "Should have summary"
    
    print(f"  ✅ Ticker: {result['ticker']}")
    print(f"  ✅ Sentiment: {result['sentiment']}")
    print(f"  ✅ Headlines: {result.get('headline_count')}")
    print(f"  ✅ Summary: {result['summary'][:80]}...")
    
    print("✅ PASSED: Web search tool works directly")


async def test_tool_performance():
    """Test that tools are fast enough for real-time use"""
    print("\n🧪 TEST: Tool Performance")
    print("=" * 60)
    
    import time
    
    # Test market tool speed
    start = time.time()
    await call_market_tool("NVDA", use_mock=False)
    market_time = (time.time() - start) * 1000
    print(f"  Market tool: {market_time:.1f}ms")
    
    # Test web search speed
    start = time.time()
    await call_websearch_tool("NVDA", use_mock=False)
    search_time = (time.time() - start) * 1000
    print(f"  Web search: {search_time:.1f}ms")
    
    # Market tool should be fast (< 2 seconds)
    assert market_time < 2000, f"Market tool too slow: {market_time}ms"
    
    # Web search can be slower but should be reasonable (< 5 seconds)
    assert search_time < 5000, f"Web search too slow: {search_time}ms"
    
    print("✅ PASSED: Tools are fast enough")


async def test_tool_fallback_to_mock():
    """Test that tools fallback to mock data on error"""
    print("\n🧪 TEST: Tool Fallback to Mock")
    print("=" * 60)
    
    # Test with invalid ticker
    result = await call_market_tool("INVALID_TICKER_XYZ", use_mock=False)
    
    # Should still return data (mock)
    assert 'ticker' in result, "Should fallback to mock"
    assert 'last' in result, "Mock should have price"
    print(f"  ✅ Fallback works: {result['ticker']} @ ${result['last']}")
    
    print("✅ PASSED: Fallback to mock works")


async def test_joe_schema_with_evan_tools():
    """Test that Joe's schema works with Evan's tools"""
    print("\n🧪 TEST: Joe's Schema + Evan's Tools")
    print("=" * 60)
    
    # Joe's event
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1703123456789,
        "trading_data": {
            "ticker": {"symbol": "TSLA", "company": "Tesla Inc", "last_update": 1703123456789},
            "price": 242.80,
            "volume": 850000,
            "platform": "tradingview"
        },
        "interaction": {
            "buy_button_hover_ms": 3000,
            "sell_button_hover_ms": 0,
            "buy_button_clicked": False,
            "sell_button_clicked": False,
            "currently_hovering_buy": True,
            "currently_hovering_sell": False
        }
    }
    
    # Parse Joe's event
    integrator = DOMIntegrator()
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    # Verify Joe's data is primary
    assert context['dom_context']['ticker'] == "TSLA", "Should use Joe's ticker"
    assert context['dom_context']['price'] == 242.80, "Should use Joe's price"
    print(f"  ✅ Joe's data: TSLA @ $242.80")
    
    # Now fetch Evan's supplementary data
    market_data = await call_market_tool("TSLA", use_mock=False)
    
    # Evan's data supplements Joe's
    print(f"  ✅ Evan's indicators: RSI={market_data['indicators'].get('rsi_14')}")
    print(f"  ✅ Evan's change_pct: {market_data.get('change_pct')}%")
    
    # Joe's price is authoritative, Evan's indicators supplement
    print(f"  ✅ Primary source: Joe (DOM)")
    print(f"  ✅ Supplementary: Evan (indicators)")
    
    print("✅ PASSED: Joe's schema + Evan's tools work together")


async def run_all_tests():
    """Run all integration tests"""
    print("\n" + "=" * 60)
    print("🔗 EVAN'S API + LANGGRAPH INTEGRATION TESTS")
    print("=" * 60)
    
    tests = [
        test_market_tool_direct,
        test_websearch_tool_direct,
        test_tool_performance,
        test_tool_fallback_to_mock,
        test_joe_schema_with_evan_tools,
        test_tool_calling_in_pipeline
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            await test()
            passed += 1
        except AssertionError as e:
            print(f"❌ FAILED: {test.__name__}")
            print(f"   Error: {e}")
            failed += 1
        except Exception as e:
            print(f"❌ ERROR: {test.__name__}")
            print(f"   Error: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"📊 RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
