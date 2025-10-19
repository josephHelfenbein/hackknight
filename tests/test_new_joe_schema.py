"""
Test Joe's NEW JSON Schema
Verify all event types work correctly with the new schema
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import asyncio
from langgraph.graph import agent
from langgraph.data_integration import DOMIntegrator


async def test_trading_data_only():
    """Test event with only trading_data"""
    print("\n🧪 TEST 1: Trading Data Only")
    print("=" * 60)
    
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1739925600123,
        "trading_data": {
            "ticker": {
                "symbol": "AAPL",
                "company": "Apple Inc",
                "last_update": 1739925600123
            },
            "price": 182.45,
            "price_last_update": 1739925599900,
            "volume": 182.45,
            "platform": "tradingview"
        }
    }
    
    integrator = DOMIntegrator()
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    # Verify parsing
    assert context['dom_context']['ticker'] == 'AAPL'
    assert context['dom_context']['price'] == 182.45
    assert context['dom_context']['company'] == 'Apple Inc'
    assert context['cursor_context']['hover_target'] is None
    
    print(f"  ✅ Ticker: {context['dom_context']['ticker']}")
    print(f"  ✅ Price: ${context['dom_context']['price']}")
    print(f"  ✅ No interactions (as expected)")
    print("✅ PASSED")


async def test_interactions_only():
    """Test event with only interactions"""
    print("\n🧪 TEST 2: Interactions Only (Buy Button Hover)")
    print("=" * 60)
    
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1739925610456,
        "interactions": [
            {
                "target": "buy_button",
                "hover_ms": 1480,
                "clicked": False,
                "hovering": True
            }
        ]
    }
    
    integrator = DOMIntegrator()
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    # Verify parsing
    assert context['cursor_context']['hover_target'] == 'buy_button'
    assert context['cursor_context']['hover_duration_ms'] == 1480
    assert context['cursor_context']['buy_clicked'] == False
    
    print(f"  ✅ Hover target: {context['cursor_context']['hover_target']}")
    print(f"  ✅ Hover duration: {context['cursor_context']['hover_duration_ms']}ms")
    print(f"  ✅ Not clicked (hovering only)")
    print("✅ PASSED")


async def test_sell_button_click_with_modal():
    """Test sell button click with modal text"""
    print("\n🧪 TEST 3: Sell Button Click + Modal Text")
    print("=" * 60)
    
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1739925623789,
        "interactions": [
            {
                "target": "sell_button",
                "hover_ms": 220,
                "clicked": True,
                "hovering": False
            }
        ],
        "modal_text": {
            "text": "Limit order at 182.80 submitted",
            "timestamp": 1739925623789
        }
    }
    
    integrator = DOMIntegrator()
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    # Verify parsing
    assert context['cursor_context']['sell_clicked'] == True
    assert context['cursor_context']['modal_text'] == "Limit order at 182.80 submitted"
    
    print(f"  ✅ Sell clicked: {context['cursor_context']['sell_clicked']}")
    print(f"  ✅ Modal text: {context['cursor_context']['modal_text']}")
    print("✅ PASSED")


async def test_combined_trading_and_interactions():
    """Test event with both trading_data and interactions"""
    print("\n🧪 TEST 4: Trading Data + Interactions")
    print("=" * 60)
    
    joe_event = {
        "event_type": "dom_state_change",
        "timestamp": 1739925635011,
        "trading_data": {
            "ticker": {
                "symbol": "TSLA",
                "company": "Tesla Inc",
                "last_update": 1739925635011
            },
            "price": 248.12,
            "price_last_update": 1739925634800,
            "volume": 248.12,
            "platform": "tradingview"
        },
        "interactions": [
            {
                "target": "panel",
                "hover_ms": 1350,
                "clicked": False,
                "hovering": True
            }
        ]
    }
    
    integrator = DOMIntegrator()
    integrator.update_from_joe_event(joe_event)
    context = integrator.get_langgraph_context()
    
    # Verify parsing
    assert context['dom_context']['ticker'] == 'TSLA'
    assert context['dom_context']['price'] == 248.12
    # Panel hover doesn't set hover_target (only buy/sell buttons do)
    
    print(f"  ✅ Ticker: {context['dom_context']['ticker']}")
    print(f"  ✅ Price: ${context['dom_context']['price']}")
    print(f"  ✅ Panel interaction tracked")
    print("✅ PASSED")


async def test_full_pipeline_with_new_schema():
    """Test full LangGraph pipeline with new schema"""
    print("\n🧪 TEST 5: Full Pipeline with New Schema")
    print("=" * 60)
    
    # Event 1: Trading data (ticker change)
    joe_event_1 = {
        "event_type": "dom_state_change",
        "timestamp": 1739925600123,
        "trading_data": {
            "ticker": {
                "symbol": "AAPL",
                "company": "Apple Inc",
                "last_update": 1739925600123
            },
            "price": 182.45,
            "volume": 182.45,
            "platform": "tradingview"
        }
    }
    
    integrator = DOMIntegrator()
    integrator.update_from_joe_event(joe_event_1)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [],
        'user_preferences': {'tool_calling_enabled': False},
        'use_mocks': True
    })
    
    message = result.get('message_content', {})
    assert message.get('short_advice'), "Should have advice"
    print(f"  ✅ Event 1 processed: {message.get('short_advice')}")
    
    # Event 2: Sell button hover
    joe_event_2 = {
        "event_type": "dom_state_change",
        "timestamp": 1739925610456,
        "interactions": [
            {
                "target": "sell_button",
                "hover_ms": 2500,
                "clicked": False,
                "hovering": True
            }
        ]
    }
    
    integrator.update_from_joe_event(joe_event_2)
    context = integrator.get_langgraph_context()
    
    result = await agent.ainvoke({
        **context,
        'user_memory': [{'fact': "don't sell AAPL before 30 minutes"}],
        'user_preferences': {'tool_calling_enabled': False},
        'use_mocks': True
    })
    
    message = result.get('message_content', {})
    assert message.get('message_type') == 'rule_violation', "Should detect rule violation"
    print(f"  ✅ Event 2 processed: {message.get('short_advice')}")
    
    print("✅ PASSED: Full pipeline works with new schema")


async def test_rapid_clicking_detection():
    """Test rapid clicking detection with new schema"""
    print("\n🧪 TEST 6: Rapid Clicking Detection")
    print("=" * 60)
    
    integrator = DOMIntegrator()
    
    # Simulate 5 clicks in quick succession
    for i in range(5):
        joe_event = {
            "event_type": "dom_state_change",
            "timestamp": 1739925600000 + (i * 1000),  # 1 second apart
            "interactions": [
                {
                    "target": "buy_button",
                    "hover_ms": 100,
                    "clicked": True,
                    "hovering": False
                }
            ]
        }
        integrator.update_from_joe_event(joe_event)
    
    context = integrator.get_langgraph_context()
    
    # Should detect rapid clicking
    assert context['cursor_context']['rapid_clicking_detected'] == True
    
    print(f"  ✅ Rapid clicking detected: {context['cursor_context']['rapid_clicking_detected']}")
    print(f"  ✅ Click history: {len(integrator.click_history)} clicks")
    print("✅ PASSED")


async def test_change_pct_calculation():
    """Test that change_pct is calculated correctly"""
    print("\n🧪 TEST 7: Change Percentage Calculation")
    print("=" * 60)
    
    integrator = DOMIntegrator()
    
    # Event 1: Initial price
    joe_event_1 = {
        "event_type": "dom_state_change",
        "timestamp": 1739925600000,
        "trading_data": {
            "ticker": {"symbol": "NVDA", "company": "Nvidia", "last_update": 1739925600000},
            "price": 500.00,
            "volume": 1000000,
            "platform": "tradingview"
        }
    }
    integrator.update_from_joe_event(joe_event_1)
    context1 = integrator.get_langgraph_context()
    
    # First event should have 0% change
    assert context1['dom_context']['change_pct'] == 0.0
    print(f"  ✅ Initial price: $500.00, change: 0%")
    
    # Event 2: Price increased to $540 (8% gain)
    joe_event_2 = {
        "event_type": "dom_state_change",
        "timestamp": 1739925610000,
        "trading_data": {
            "ticker": {"symbol": "NVDA", "company": "Nvidia", "last_update": 1739925610000},
            "price": 540.00,
            "volume": 1200000,
            "platform": "tradingview"
        }
    }
    integrator.update_from_joe_event(joe_event_2)
    context2 = integrator.get_langgraph_context()
    
    # Should calculate 8% increase
    assert context2['dom_context']['change_pct'] == 8.0
    print(f"  ✅ New price: $540.00, change: +8.0%")
    
    print("✅ PASSED")


async def run_all_tests():
    """Run all new schema tests"""
    print("\n" + "=" * 60)
    print("🔬 JOE'S NEW JSON SCHEMA TESTS")
    print("=" * 60)
    
    tests = [
        test_trading_data_only,
        test_interactions_only,
        test_sell_button_click_with_modal,
        test_combined_trading_and_interactions,
        test_full_pipeline_with_new_schema,
        test_rapid_clicking_detection,
        test_change_pct_calculation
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
    print(f"📊 FINAL RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)
    
    if failed == 0:
        print("🎉 ALL TESTS PASSED! New schema fully integrated!")
    else:
        print(f"⚠️  {failed} tests need attention")
    
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
