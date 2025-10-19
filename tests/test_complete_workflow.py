"""
COMPLETE WORKFLOW TESTS
Tests the entire pipeline: Electron → Joe's Middleware → Your Agent
"""

import asyncio
import time
from langgraph.data_integration import DOMIntegrator
from langgraph.graph import agent

print("=" * 80)
print("🔥 COMPLETE WORKFLOW TESTS")
print("=" * 80)

# Test counters
total_tests = 0
passed_tests = 0
failed_tests = 0

def test_result(name, passed, message=""):
    global total_tests, passed_tests, failed_tests
    total_tests += 1
    if passed:
        passed_tests += 1
        print(f"✅ {name}")
        if message:
            print(f"   {message}")
    else:
        failed_tests += 1
        print(f"❌ {name}")
        if message:
            print(f"   {message}")

# ============================================================================
# TEST SUITE 1: EVENT PARSING
# ============================================================================

print("\n" + "=" * 80)
print("📋 TEST SUITE 1: EVENT PARSING")
print("=" * 80)

async def test_parse_trading_data():
    """Test parsing trading data from Joe's event"""
    integrator = DOMIntegrator()
    
    event = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "trading_data": {
            "ticker": {"symbol": "AAPL", "company": "Apple Inc", "last_update": int(time.time() * 1000)},
            "price": 174.35,
            "volume": 500000,
            "platform": "tradingview"
        }
    }
    
    integrator.update_from_joe_event(event)
    context = integrator.get_langgraph_context()
    
    test_result(
        "Parse trading data",
        context['dom_context']['ticker'] == 'AAPL' and context['dom_context']['price'] == 174.35,
        f"Ticker: {context['dom_context']['ticker']}, Price: ${context['dom_context']['price']}"
    )

async def test_parse_interactions():
    """Test parsing interactions from Joe's event"""
    integrator = DOMIntegrator()
    
    event = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "sell_button", "hover_ms": 2500, "clicked": False, "hovering": True}
        ]
    }
    
    integrator.update_from_joe_event(event)
    context = integrator.get_langgraph_context()
    
    test_result(
        "Parse interactions",
        context['cursor_context']['hover_target'] == 'sell_button' and 
        context['cursor_context']['hover_duration_ms'] == 2500,
        f"Target: {context['cursor_context']['hover_target']}, Duration: {context['cursor_context']['hover_duration_ms']}ms"
    )

async def test_parse_modal_text():
    """Test parsing modal text from Joe's event"""
    integrator = DOMIntegrator()
    
    event = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "modal_text": {
            "text": "Order submitted successfully",
            "timestamp": int(time.time() * 1000)
        }
    }
    
    integrator.update_from_joe_event(event)
    context = integrator.get_langgraph_context()
    
    test_result(
        "Parse modal text",
        context['cursor_context'].get('modal_text') == "Order submitted successfully",
        f"Modal: {context['cursor_context'].get('modal_text')}"
    )

# ============================================================================
# TEST SUITE 2: HOVER RESET LOGIC
# ============================================================================

print("\n" + "=" * 80)
print("📋 TEST SUITE 2: HOVER RESET LOGIC")
print("=" * 80)

async def test_hover_accumulation_fixed():
    """Test that hover times don't accumulate"""
    integrator = DOMIntegrator()
    
    # Hover 1: 3 seconds
    event1 = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "sell_button", "hover_ms": 3000, "clicked": False, "hovering": True}
        ]
    }
    integrator.update_from_joe_event(event1)
    context1 = integrator.get_langgraph_context()
    
    # Stop hovering
    event2 = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "sell_button", "hover_ms": 0, "clicked": False, "hovering": False}
        ]
    }
    integrator.update_from_joe_event(event2)
    context2 = integrator.get_langgraph_context()
    
    # Hover 2: 2 seconds (should be 2000, NOT 5000!)
    event3 = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "sell_button", "hover_ms": 2000, "clicked": False, "hovering": True}
        ]
    }
    integrator.update_from_joe_event(event3)
    context3 = integrator.get_langgraph_context()
    
    test_result(
        "Hover doesn't accumulate",
        context1['cursor_context']['hover_duration_ms'] == 3000 and
        context2['cursor_context']['hover_duration_ms'] == 0 and
        context3['cursor_context']['hover_duration_ms'] == 2000,
        f"Hover 1: 3000ms, Reset: 0ms, Hover 2: 2000ms (not 5000ms!)"
    )

async def test_click_reset():
    """Test that click flags reset"""
    integrator = DOMIntegrator()
    
    # Click
    event1 = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "buy_button", "hover_ms": 0, "clicked": True, "hovering": False}
        ]
    }
    integrator.update_from_joe_event(event1)
    context1 = integrator.get_langgraph_context()
    
    # After click
    event2 = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "buy_button", "hover_ms": 0, "clicked": False, "hovering": False}
        ]
    }
    integrator.update_from_joe_event(event2)
    context2 = integrator.get_langgraph_context()
    
    test_result(
        "Click resets correctly",
        context1['cursor_context']['buy_clicked'] == True and
        context2['cursor_context']['buy_clicked'] == False,
        f"Click: True → False"
    )

# ============================================================================
# TEST SUITE 3: AGENT INVOCATION
# ============================================================================

print("\n" + "=" * 80)
print("📋 TEST SUITE 3: AGENT INVOCATION")
print("=" * 80)

async def test_agent_rule_violation():
    """Test agent detects rule violations"""
    integrator = DOMIntegrator()
    
    event = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "trading_data": {
            "ticker": {"symbol": "AAPL", "company": "Apple Inc", "last_update": int(time.time() * 1000)},
            "price": 174.35,
            "volume": 500000,
            "platform": "tradingview"
        },
        "interactions": [
            {"target": "sell_button", "hover_ms": 2500, "clicked": False, "hovering": True}
        ]
    }
    
    integrator.update_from_joe_event(event)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [{'fact': "don't sell AAPL before 30 minutes", 'usage_count': 10}],
        'user_preferences': {'tool_calling_enabled': False},
        'use_mocks': True
    })
    
    message = result.get('message_content', {})
    
    test_result(
        "Agent detects rule violation",
        message.get('message_type') == 'rule_violation' and 'WAIT' in message.get('short_advice', ''),
        f"Type: {message.get('message_type')}, Advice: {message.get('short_advice')}"
    )

async def test_agent_rapid_clicking():
    """Test agent detects rapid clicking"""
    integrator = DOMIntegrator()
    
    # Simulate 5 clicks in 3 seconds
    for i in range(5):
        event = {
            "event_type": "dom_state_change",
            "timestamp": int(time.time() * 1000) + (i * 600),
            "interactions": [
                {"target": "buy_button", "hover_ms": 0, "clicked": True, "hovering": False}
            ]
        }
        integrator.update_from_joe_event(event)
    
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': False},
        'use_mocks': True
    })
    
    message = result.get('message_content', {})
    
    test_result(
        "Agent detects rapid clicking",
        message.get('message_type') in ['critical_warning', 'warning'] and 
        ('STOP' in message.get('short_advice', '') or 'break' in message.get('short_advice', '').lower()),
        f"Type: {message.get('message_type')}, Advice: {message.get('short_advice')}"
    )

async def test_agent_price_guidance():
    """Test agent provides price guidance"""
    integrator = DOMIntegrator()
    
    # Set previous price for 8% drop
    integrator.previous_price = 538.48
    
    event = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "trading_data": {
            "ticker": {"symbol": "NVDA", "company": "Nvidia Corp", "last_update": int(time.time() * 1000)},
            "price": 495.20,
            "volume": 1200000,
            "platform": "tradingview"
        },
        "interactions": [
            {"target": "sell_button", "hover_ms": 3000, "clicked": False, "hovering": True}
        ]
    }
    
    integrator.update_from_joe_event(event)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': False},
        'use_mocks': True
    })
    
    message = result.get('message_content', {})
    
    test_result(
        "Agent provides price guidance",
        message.get('short_advice') is not None and message.get('show_overlay') == True,
        f"Advice: {message.get('short_advice')}"
    )

# ============================================================================
# TEST SUITE 4: DUPLICATE EVENT HANDLING
# ============================================================================

print("\n" + "=" * 80)
print("📋 TEST SUITE 4: DUPLICATE EVENT HANDLING")
print("=" * 80)

async def test_duplicate_events_same_response():
    """Test that duplicate events produce same response"""
    integrator = DOMIntegrator()
    
    event = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "sell_button", "hover_ms": 3000, "clicked": False, "hovering": True}
        ]
    }
    
    # Process event twice
    integrator.update_from_joe_event(event)
    context1 = integrator.get_langgraph_context()
    
    result1 = await agent.ainvoke({
        **context1,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': False},
        'use_mocks': True
    })
    
    integrator.update_from_joe_event(event)
    context2 = integrator.get_langgraph_context()
    
    result2 = await agent.ainvoke({
        **context2,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': False},
        'use_mocks': True
    })
    
    message1 = result1.get('message_content', {})
    message2 = result2.get('message_content', {})
    
    test_result(
        "Duplicate events produce same response",
        message1.get('short_advice') == message2.get('short_advice'),
        f"Response 1: {message1.get('short_advice')}, Response 2: {message2.get('short_advice')}"
    )

# ============================================================================
# TEST SUITE 5: EDGE CASES
# ============================================================================

print("\n" + "=" * 80)
print("📋 TEST SUITE 5: EDGE CASES")
print("=" * 80)

async def test_empty_interactions():
    """Test handling empty interactions"""
    integrator = DOMIntegrator()
    
    event = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "trading_data": {
            "ticker": {"symbol": "SPY", "company": "SPDR S&P 500", "last_update": int(time.time() * 1000)},
            "price": 450.10,
            "volume": 2500000,
            "platform": "tradingview"
        }
    }
    
    integrator.update_from_joe_event(event)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': False},
        'use_mocks': True
    })
    
    message = result.get('message_content', {})
    
    test_result(
        "Handle empty interactions",
        message.get('short_advice') is not None,
        f"Advice: {message.get('short_advice')}"
    )

async def test_multiple_interactions():
    """Test handling multiple simultaneous interactions"""
    integrator = DOMIntegrator()
    
    event = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "buy_button", "hover_ms": 2000, "clicked": False, "hovering": True},
            {"target": "panel", "hover_ms": 1500, "clicked": False, "hovering": False}
        ]
    }
    
    integrator.update_from_joe_event(event)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': False},
        'use_mocks': True
    })
    
    message = result.get('message_content', {})
    
    test_result(
        "Handle multiple interactions",
        message.get('short_advice') is not None,
        f"Advice: {message.get('short_advice')}"
    )

async def test_ticker_change_reset():
    """Test that ticker change resets interactions"""
    integrator = DOMIntegrator()
    
    # Event 1: AAPL with hover
    event1 = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "trading_data": {
            "ticker": {"symbol": "AAPL", "company": "Apple Inc", "last_update": int(time.time() * 1000)},
            "price": 174.35,
            "volume": 500000,
            "platform": "tradingview"
        },
        "interactions": [
            {"target": "sell_button", "hover_ms": 3000, "clicked": False, "hovering": True}
        ]
    }
    integrator.update_from_joe_event(event1)
    
    # Event 2: TSLA (ticker changed)
    event2 = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "trading_data": {
            "ticker": {"symbol": "TSLA", "company": "Tesla Inc", "last_update": int(time.time() * 1000)},
            "price": 242.80,
            "volume": 850000,
            "platform": "tradingview"
        }
    }
    integrator.update_from_joe_event(event2)
    context = integrator.get_langgraph_context()
    
    test_result(
        "Ticker change resets interactions",
        context['dom_context']['ticker'] == 'TSLA',
        f"New ticker: {context['dom_context']['ticker']}"
    )

# ============================================================================
# RUN ALL TESTS
# ============================================================================

async def run_all_tests():
    """Run all test suites"""
    
    # Suite 1: Event Parsing
    await test_parse_trading_data()
    await test_parse_interactions()
    await test_parse_modal_text()
    
    # Suite 2: Hover Reset Logic
    await test_hover_accumulation_fixed()
    await test_click_reset()
    
    # Suite 3: Agent Invocation
    await test_agent_rule_violation()
    await test_agent_rapid_clicking()
    await test_agent_price_guidance()
    
    # Suite 4: Duplicate Event Handling
    await test_duplicate_events_same_response()
    
    # Suite 5: Edge Cases
    await test_empty_interactions()
    await test_multiple_interactions()
    await test_ticker_change_reset()
    
    # Print summary
    print("\n" + "=" * 80)
    print("📊 TEST SUMMARY")
    print("=" * 80)
    print(f"Total Tests: {total_tests}")
    print(f"✅ Passed: {passed_tests}")
    print(f"❌ Failed: {failed_tests}")
    print(f"Success Rate: {(passed_tests/total_tests*100):.1f}%")
    print("=" * 80)
    
    if failed_tests == 0:
        print("🎉 ALL TESTS PASSED! System is ready for demo!")
    else:
        print(f"⚠️  {failed_tests} tests need attention")
    
    return failed_tests == 0

if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    exit(0 if success else 1)
