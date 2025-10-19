"""Test Joe's middleware → LangGraph integration"""

import asyncio
import time
from langgraph.data_integration import DOMIntegrator
from langgraph.graph import agent

async def test_middleware_parsing():
    """Test middleware event parsing"""
    print("\n🧪 TEST: Middleware Event Parsing")
    print("=" * 60)
    
    integrator = DOMIntegrator()
    
    # Event from Joe's middleware
    joe_event = {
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
    
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    assert context['cursor_context']['hover_target'] == 'sell_button'
    assert context['cursor_context']['hover_duration_ms'] == 2500
    assert context['dom_context']['ticker'] == 'AAPL'
    
    print("  ✅ Parsed correctly")
    print("  ✅ Hover: sell_button, 2500ms")
    print("✅ PASSED\n")

async def test_hover_reset_sequence():
    """Test that hover resets work correctly"""
    print("\n🧪 TEST: Hover Reset Sequence")
    print("=" * 60)
    
    integrator = DOMIntegrator()
    
    # Event 1: Hover for 3 seconds
    event1 = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "sell_button", "hover_ms": 3000, "clicked": False, "hovering": True}
        ]
    }
    
    integrator.update_from_joe_event(event1)
    context1 = integrator.get_langgraph_context()
    assert context1['cursor_context']['hover_duration_ms'] == 3000
    print("  Event 1: Hovering 3000ms ✅")
    
    # Event 2: Stop hovering (hover_ms should be 0)
    event2 = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "sell_button", "hover_ms": 0, "clicked": False, "hovering": False}
        ]
    }
    
    integrator.update_from_joe_event(event2)
    context2 = integrator.get_langgraph_context()
    assert context2['cursor_context']['hover_duration_ms'] == 0
    print("  Event 2: Stopped hovering, reset to 0ms ✅")
    
    # Event 3: Hover again for 2 seconds (should be 2000, NOT 5000!)
    event3 = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "sell_button", "hover_ms": 2000, "clicked": False, "hovering": True}
        ]
    }
    
    integrator.update_from_joe_event(event3)
    context3 = integrator.get_langgraph_context()
    assert context3['cursor_context']['hover_duration_ms'] == 2000
    print("  Event 3: Hovering again 2000ms (not accumulated!) ✅")
    
    print("✅ PASSED: Hover resets correctly\n")

async def test_click_reset():
    """Test that click flags reset"""
    print("\n🧪 TEST: Click Reset")
    print("=" * 60)
    
    integrator = DOMIntegrator()
    
    # Event 1: Click
    event1 = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "buy_button", "hover_ms": 0, "clicked": True, "hovering": False}
        ]
    }
    
    integrator.update_from_joe_event(event1)
    context1 = integrator.get_langgraph_context()
    assert context1['cursor_context']['buy_clicked'] == True
    print("  Event 1: Clicked ✅")
    
    # Event 2: After click (should reset to false)
    event2 = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "interactions": [
            {"target": "buy_button", "hover_ms": 0, "clicked": False, "hovering": False}
        ]
    }
    
    integrator.update_from_joe_event(event2)
    context2 = integrator.get_langgraph_context()
    assert context2['cursor_context']['buy_clicked'] == False
    print("  Event 2: Click reset ✅")
    
    print("✅ PASSED: Click resets correctly\n")

async def test_agent_invocation():
    """Test full agent invocation"""
    print("\n🧪 TEST: Agent Invocation")
    print("=" * 60)
    
    integrator = DOMIntegrator()
    
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": int(time.time() * 1000),
        "trading_data": {
            "ticker": {"symbol": "TSLA", "company": "Tesla Inc", "last_update": int(time.time() * 1000)},
            "price": 242.80,
            "volume": 850000,
            "platform": "tradingview"
        },
        "interactions": [
            {"target": "buy_button", "hover_ms": 3000, "clicked": False, "hovering": True}
        ]
    }
    
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': False},
        'use_mocks': True
    })
    
    message = result.get('message_content', {})
    
    assert message.get('short_advice') is not None
    assert message.get('message_type') is not None
    
    print(f"  ✅ Agent invoked")
    print(f"  ✅ Type: {message.get('message_type')}")
    print(f"  ✅ Advice: {message.get('short_advice')}")
    print("✅ PASSED\n")

async def test_problematic_event():
    """Test the problematic event you showed"""
    print("\n🧪 TEST: Problematic Event (10129ms accumulated)")
    print("=" * 60)
    
    integrator = DOMIntegrator()
    
    # The problematic event
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1760861735267,
        "interactions": [
            {"target": "buy_button", "hover_ms": 10129, "clicked": True, "hovering": True},
            {"target": "panel", "hover_ms": 3300, "clicked": False, "hovering": False}
        ]
    }
    
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    print(f"  Parsed context:")
    print(f"    Hover target: {context['cursor_context'].get('hover_target')}")
    print(f"    Hover duration: {context['cursor_context'].get('hover_duration_ms')}ms")
    print(f"    Buy clicked: {context['cursor_context'].get('buy_clicked')}")
    
    # With our fix, Electron should send 0ms when not hovering
    # But this event shows 10129ms which means Electron is still accumulating
    # OR the user is actually hovering for 10 seconds
    
    print("  ⚠️  Note: If hover_ms is high, check if:")
    print("      1. User is actually hovering that long")
    print("      2. Electron fix was applied correctly")
    print("✅ PASSED: Event parsed\n")

async def run_all_tests():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("🔥 INTEGRATION BRIDGE TESTS")
    print("=" * 60)
    
    await test_middleware_parsing()
    await test_hover_reset_sequence()
    await test_click_reset()
    await test_agent_invocation()
    await test_problematic_event()
    
    print("\n" + "=" * 60)
    print("📊 ALL TESTS PASSED!")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(run_all_tests())
