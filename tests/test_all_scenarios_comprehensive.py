"""
Comprehensive test suite for ALL trading scenarios
Tests every possible case with Evan's APIs integrated
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import asyncio
from langgraph.graph import agent
from langgraph.data_integration import DOMIntegrator


async def test_scenario_1_rule_violation():
    """Scenario 1: User violates their own rule"""
    print("\n🧪 SCENARIO 1: Rule Violation")
    print("=" * 60)
    
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1703123456789,
        "trading_data": {
            "ticker": {"symbol": "AAPL", "company": "Apple Inc", "last_update": 1703123456789},
            "price": 174.35,
            "volume": 520000,
            "platform": "tradingview"
        },
        "interactions": [
            {"target": "sell_button", "hover_ms": 2500, "clicked": False, "hovering": True}
        ]
    }
    
    integrator = DOMIntegrator()
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [{'fact': "don't sell AAPL before 30 minutes", 'usage_count': 10}],
        'user_preferences': {'tool_calling_enabled': True},
        'use_mocks': False
    })
    
    message = result.get('message_content', {})
    
    # Verify response
    assert message.get('message_type') == 'rule_violation', f"Expected rule_violation, got {message.get('message_type')}"
    assert 'WAIT' in message.get('short_advice', ''), "Should say WAIT"
    assert message.get('confidence', 0) > 0.9, "Should be high confidence"
    assert message.get('show_overlay') == True, "Should show overlay"
    
    print(f"  ✅ Message Type: {message.get('message_type')}")
    print(f"  ✅ Advice: {message.get('short_advice')}")
    print(f"  ✅ Confidence: {message.get('confidence')}")
    print("✅ PASSED: Rule violation detected correctly")


async def test_scenario_2_rapid_clicking():
    """Scenario 2: User clicking rapidly (emotional trading)"""
    print("\n🧪 SCENARIO 2: Rapid Clicking (Emotional Trading)")
    print("=" * 60)
    
    # Simulate rapid clicking by sending multiple click events
    integrator = DOMIntegrator()
    
    # Click 1
    joe_event_1 = {
        "event_type": "dom_state_change",
        "timestamp": 1703123456000,
        "trading_data": {
            "ticker": {"symbol": "TSLA", "company": "Tesla Inc", "last_update": 1703123456000},
            "price": 242.80,
            "volume": 850000,
            "platform": "tradingview"
        },
        "interactions": [
            {"target": "buy_button", "hover_ms": 0, "clicked": True, "hovering": False}
        ]
    }
    integrator.update_from_joe_event(joe_event_1)
    
    # Click 2 (1 second later)
    joe_event_2 = {**joe_event_1, "timestamp": 1703123457000}
    integrator.update_from_joe_event(joe_event_2)
    
    # Click 3 (2 seconds later)
    joe_event_3 = {**joe_event_1, "timestamp": 1703123458000}
    integrator.update_from_joe_event(joe_event_3)
    
    # Click 4 (3 seconds later)
    joe_event_4 = {**joe_event_1, "timestamp": 1703123459000}
    integrator.update_from_joe_event(joe_event_4)
    
    # Click 5 (4 seconds later) - Should trigger rapid clicking
    joe_event_5 = {**joe_event_1, "timestamp": 1703123460000}
    integrator.update_from_joe_event(joe_event_5)
    
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': False},
        'use_mocks': True
    })
    
    message = result.get('message_content', {})
    
    # Verify response
    assert message.get('message_type') in ['critical_warning', 'warning'], f"Expected warning, got {message.get('message_type')}"
    assert 'STOP' in message.get('short_advice', '') or 'break' in message.get('short_advice', '').lower(), "Should say STOP or take a break"
    
    print(f"  ✅ Message Type: {message.get('message_type')}")
    print(f"  ✅ Advice: {message.get('short_advice')}")
    print(f"  ✅ Rapid clicking detected: {context['cursor_context'].get('rapid_clicking_detected')}")
    print("✅ PASSED: Rapid clicking detected correctly")


async def test_scenario_3_sell_button_major_drop():
    """Scenario 3: User hovering sell button, stock down 8%"""
    print("\n🧪 SCENARIO 3: Sell Button Hover - Major Drop")
    print("=" * 60)
    
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1703123456789,
        "trading_data": {
            "ticker": {"symbol": "NVDA", "company": "Nvidia Corp", "last_update": 1703123456789},
            "price": 495.20,
            "volume": 1200000,
            "platform": "tradingview"
        },
        "interactions": [
            {"target": "sell_button", "hover_ms": 3000, "clicked": False, "hovering": True}
        ]
    }
    
    integrator = DOMIntegrator()
    # Set previous price to simulate 8% drop
    integrator.previous_price = 538.48  # 8% higher
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': True},
        'use_mocks': False  # Use real APIs
    })
    
    message = result.get('message_content', {})
    
    # Verify response
    assert message.get('short_advice'), "Should have advice"
    assert message.get('show_overlay') == True, "Should show overlay"
    
    print(f"  ✅ Message Type: {message.get('message_type')}")
    print(f"  ✅ Advice: {message.get('short_advice')}")
    print(f"  ✅ Change: {context['dom_context'].get('change_pct')}%")
    print(f"  ✅ Tools called: {list(result.get('tool_results', {}).keys())}")
    print("✅ PASSED: Major drop guidance provided")


async def test_scenario_4_buy_button_good_dip():
    """Scenario 4: User hovering buy button, stock down 5% (dip opportunity)"""
    print("\n🧪 SCENARIO 4: Buy Button Hover - Dip Opportunity")
    print("=" * 60)
    
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1703123456789,
        "trading_data": {
            "ticker": {"symbol": "MSFT", "company": "Microsoft Corp", "last_update": 1703123456789},
            "price": 378.50,
            "volume": 950000,
            "platform": "tradingview"
        },
        "interactions": [
            {"target": "buy_button", "hover_ms": 2000, "clicked": False, "hovering": True}
        ]
    }
    
    integrator = DOMIntegrator()
    # Set previous price to simulate 5% drop
    integrator.previous_price = 398.42  # 5% higher
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': True},
        'use_mocks': False
    })
    
    message = result.get('message_content', {})
    
    # Verify response
    assert message.get('short_advice'), "Should have advice"
    assert message.get('show_overlay') == True, "Should show overlay"
    
    print(f"  ✅ Message Type: {message.get('message_type')}")
    print(f"  ✅ Advice: {message.get('short_advice')}")
    print(f"  ✅ Change: {context['dom_context'].get('change_pct')}%")
    print("✅ PASSED: Dip opportunity guidance provided")


async def test_scenario_5_ticker_hover_educational():
    """Scenario 5: User hovering ticker in educational mode"""
    print("\n🧪 SCENARIO 5: Ticker Hover - Educational Mode")
    print("=" * 60)
    
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1703123456789,
        "trading_data": {
            "ticker": {"symbol": "SPY", "company": "SPDR S&P 500 ETF", "last_update": 1703123456789},
            "price": 450.10,
            "volume": 2500000,
            "platform": "tradingview"
        }
        # No interactions - just monitoring
    }
    
    integrator = DOMIntegrator()
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [],
        'user_preferences': {
            'tool_calling_enabled': True,
            'educational_mode': True  # Educational mode ON
        },
        'use_mocks': False
    })
    
    message = result.get('message_content', {})
    
    # Verify response
    assert message.get('short_advice'), "Should have advice"
    
    print(f"  ✅ Message Type: {message.get('message_type')}")
    print(f"  ✅ Advice: {message.get('short_advice')}")
    print(f"  ✅ Educational mode: ON")
    print("✅ PASSED: Educational guidance provided")


async def test_scenario_6_no_interaction():
    """Scenario 6: No interaction (just monitoring)"""
    print("\n🧪 SCENARIO 6: No Interaction - Monitoring")
    print("=" * 60)
    
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1703123456789,
        "trading_data": {
            "ticker": {"symbol": "QQQ", "company": "Invesco QQQ Trust", "last_update": 1703123456789},
            "price": 385.45,
            "volume": 1800000,
            "platform": "tradingview"
        }
        # No interactions - just monitoring
    }
    
    integrator = DOMIntegrator()
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': False},
        'use_mocks': True
    })
    
    message = result.get('message_content', {})
    
    # Verify response
    assert message.get('short_advice'), "Should have advice"
    # Should be low priority or info
    assert message.get('message_type') in ['info', 'monitoring', None], f"Expected info/monitoring, got {message.get('message_type')}"
    
    print(f"  ✅ Message Type: {message.get('message_type')}")
    print(f"  ✅ Advice: {message.get('short_advice')}")
    print("✅ PASSED: Monitoring message provided")


async def test_scenario_7_with_evan_apis():
    """Scenario 7: Full pipeline with Evan's real APIs"""
    print("\n🧪 SCENARIO 7: Full Pipeline with Evan's APIs")
    print("=" * 60)
    
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1703123456789,
        "trading_data": {
            "ticker": {"symbol": "AAPL", "company": "Apple Inc", "last_update": 1703123456789},
            "price": 174.35,
            "volume": 520000,
            "platform": "tradingview"
        },
        "interactions": [
            {"target": "sell_button", "hover_ms": 3000, "clicked": False, "hovering": True}
        ]
    }
    
    integrator = DOMIntegrator()
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': True},
        'use_mocks': False  # Use Evan's real APIs!
    })
    
    message = result.get('message_content', {})
    tool_results = result.get('tool_results', {})
    
    # Verify response
    assert message.get('short_advice'), "Should have advice"
    
    print(f"  ✅ Message Type: {message.get('message_type')}")
    print(f"  ✅ Advice: {message.get('short_advice')}")
    print(f"  ✅ Tools called: {list(tool_results.keys())}")
    
    # Check if market data was fetched
    if 'market_data' in tool_results:
        market = tool_results['market_data']
        print(f"  ✅ Market data: {market.get('ticker')} @ ${market.get('last')}")
        print(f"  ✅ RSI: {market.get('indicators', {}).get('rsi_14')}")
        print(f"  ✅ Change: {market.get('change_pct')}%")
    
    print("✅ PASSED: Full pipeline with Evan's APIs works")


async def run_all_scenarios():
    """Run all scenario tests"""
    print("\n" + "=" * 60)
    print("🔥 COMPREHENSIVE SCENARIO TESTS")
    print("Testing ALL trading scenarios with Evan's APIs")
    print("=" * 60)
    
    scenarios = [
        test_scenario_1_rule_violation,
        test_scenario_2_rapid_clicking,
        test_scenario_3_sell_button_major_drop,
        test_scenario_4_buy_button_good_dip,
        test_scenario_5_ticker_hover_educational,
        test_scenario_6_no_interaction,
        test_scenario_7_with_evan_apis
    ]
    
    passed = 0
    failed = 0
    
    for scenario in scenarios:
        try:
            await scenario()
            passed += 1
        except AssertionError as e:
            print(f"❌ FAILED: {scenario.__name__}")
            print(f"   Error: {e}")
            failed += 1
        except Exception as e:
            print(f"❌ ERROR: {scenario.__name__}")
            print(f"   Error: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"📊 FINAL RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)
    
    if failed == 0:
        print("🎉 ALL SCENARIOS PASSED! System is production ready!")
    else:
        print(f"⚠️  {failed} scenarios need attention")
    
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(run_all_scenarios())
    sys.exit(0 if success else 1)
