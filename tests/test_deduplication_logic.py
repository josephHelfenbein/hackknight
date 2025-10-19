"""Test deduplication logic in integration bridge"""

import asyncio
import sys
import os
from unittest.mock import AsyncMock, patch, MagicMock

# Add parent directory to path to import langgraph modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from langgraph.integration_bridge import _process_event_async

async def test_ticker_deduplication():
    """Test that ticker notifications show once per ticker"""
    print("\n🧪 TEST: Ticker Deduplication")
    print("=" * 60)
    
    # Reset global state
    import langgraph.integration_bridge as bridge
    bridge.last_ticker_shown = None
    bridge.last_message_sent = {}
    
    # Mock agent response
    mock_agent_result = {
        'message_content': {
            'short_advice': 'AAPL $174.35 · Up 2.3%',
            'message_type': 'info',
            'show_overlay': True,
            'confidence': 0.8
        }
    }
    
    # Mock send_to_overlay
    with patch('langgraph.integration_bridge.agent.ainvoke', new_callable=AsyncMock) as mock_agent, \
         patch('langgraph.integration_bridge.send_to_overlay', new_callable=AsyncMock) as mock_send:
        
        mock_agent.return_value = mock_agent_result
        
        # Event 1: First AAPL notification
        context1 = {
            'dom_context': {'ticker': 'AAPL'},
            'timestamp': 1000,
            'cursor_context': {}
        }
        
        result1 = await _process_event_async(context1)
        assert result1['success'] == True
        assert result1.get('skipped') != True
        assert mock_send.call_count == 1
        print("  ✅ First AAPL notification sent")
        
        # Event 2: Second AAPL notification (should be skipped)
        context2 = {
            'dom_context': {'ticker': 'AAPL'},
            'timestamp': 2000,
            'cursor_context': {}
        }
        
        result2 = await _process_event_async(context2)
        assert result2['success'] == True
        assert result2.get('skipped') == True
        assert mock_send.call_count == 1  # Still 1, not 2
        print("  ✅ Second AAPL notification skipped (duplicate)")
        
        # Event 3: TSLA notification (should be sent)
        context3 = {
            'dom_context': {'ticker': 'TSLA'},
            'timestamp': 3000,
            'cursor_context': {}
        }
        
        result3 = await _process_event_async(context3)
        assert result3['success'] == True
        assert result3.get('skipped') != True
        assert mock_send.call_count == 2
        print("  ✅ TSLA notification sent (new ticker)")
        
        # Event 4: Back to AAPL (should be sent again)
        context4 = {
            'dom_context': {'ticker': 'AAPL'},
            'timestamp': 4000,
            'cursor_context': {}
        }
        
        result4 = await _process_event_async(context4)
        assert result4['success'] == True
        assert result4.get('skipped') != True
        assert mock_send.call_count == 3
        print("  ✅ AAPL notification sent again (ticker changed back)")
    
    print("✅ PASSED: Ticker deduplication works correctly\n")

async def test_guidance_cooldown():
    """Test that guidance messages have 5-second cooldown"""
    print("\n🧪 TEST: Guidance Cooldown")
    print("=" * 60)
    
    # Reset global state
    import langgraph.integration_bridge as bridge
    bridge.last_ticker_shown = None
    bridge.last_message_sent = {}
    
    # Mock agent response
    mock_agent_result = {
        'message_content': {
            'short_advice': 'Consider waiting for better entry',
            'message_type': 'guidance',
            'show_overlay': True,
            'confidence': 0.7
        }
    }
    
    with patch('langgraph.integration_bridge.agent.ainvoke', new_callable=AsyncMock) as mock_agent, \
         patch('langgraph.integration_bridge.send_to_overlay', new_callable=AsyncMock) as mock_send:
        
        mock_agent.return_value = mock_agent_result
        
        # Event 1: First guidance message
        context1 = {
            'dom_context': {'ticker': 'AAPL'},
            'timestamp': 1000,
            'cursor_context': {}
        }
        
        result1 = await _process_event_async(context1)
        assert result1['success'] == True
        assert result1.get('skipped') != True
        assert mock_send.call_count == 1
        print("  ✅ First guidance sent")
        
        # Event 2: Same guidance 2 seconds later (should be skipped)
        context2 = {
            'dom_context': {'ticker': 'AAPL'},
            'timestamp': 3000,  # 2 seconds later
            'cursor_context': {}
        }
        
        result2 = await _process_event_async(context2)
        assert result2['success'] == True
        assert result2.get('skipped') == True
        assert mock_send.call_count == 1
        print("  ✅ Second guidance skipped (cooldown active)")
        
        # Event 3: Same guidance 6 seconds later (should be sent)
        context3 = {
            'dom_context': {'ticker': 'AAPL'},
            'timestamp': 7000,  # 6 seconds after first
            'cursor_context': {}
        }
        
        result3 = await _process_event_async(context3)
        assert result3['success'] == True
        assert result3.get('skipped') != True
        assert mock_send.call_count == 2
        print("  ✅ Third guidance sent (cooldown expired)")
    
    print("✅ PASSED: Guidance cooldown works correctly\n")

async def test_warning_cooldown():
    """Test that warning messages have 5-second cooldown"""
    print("\n🧪 TEST: Warning Cooldown")
    print("=" * 60)
    
    # Reset global state
    import langgraph.integration_bridge as bridge
    bridge.last_ticker_shown = None
    bridge.last_message_sent = {}
    
    # Mock agent response
    mock_agent_result = {
        'message_content': {
            'short_advice': 'Take a breath - you\'ve been hovering for 5+ seconds',
            'message_type': 'warning',
            'show_overlay': True,
            'confidence': 0.9
        }
    }
    
    with patch('langgraph.integration_bridge.agent.ainvoke', new_callable=AsyncMock) as mock_agent, \
         patch('langgraph.integration_bridge.send_to_overlay', new_callable=AsyncMock) as mock_send:
        
        mock_agent.return_value = mock_agent_result
        
        # Event 1: First warning
        context1 = {
            'dom_context': {'ticker': 'AAPL'},
            'timestamp': 1000,
            'cursor_context': {}
        }
        
        result1 = await _process_event_async(context1)
        assert result1['success'] == True
        assert result1.get('skipped') != True
        assert mock_send.call_count == 1
        print("  ✅ First warning sent")
        
        # Event 2: Same warning 3 seconds later (should be skipped)
        context2 = {
            'dom_context': {'ticker': 'AAPL'},
            'timestamp': 4000,
            'cursor_context': {}
        }
        
        result2 = await _process_event_async(context2)
        assert result2['success'] == True
        assert result2.get('skipped') == True
        assert mock_send.call_count == 1
        print("  ✅ Second warning skipped (cooldown active)")
        
        # Event 3: Same warning 6 seconds later (should be sent)
        context3 = {
            'dom_context': {'ticker': 'AAPL'},
            'timestamp': 7000,
            'cursor_context': {}
        }
        
        result3 = await _process_event_async(context3)
        assert result3['success'] == True
        assert result3.get('skipped') != True
        assert mock_send.call_count == 2
        print("  ✅ Third warning sent (cooldown expired)")
    
    print("✅ PASSED: Warning cooldown works correctly\n")

async def test_critical_messages_always_send():
    """Test that critical messages always send (no cooldown)"""
    print("\n🧪 TEST: Critical Messages Always Send")
    print("=" * 60)
    
    # Reset global state
    import langgraph.integration_bridge as bridge
    bridge.last_ticker_shown = None
    bridge.last_message_sent = {}
    
    # Mock agent response
    mock_agent_result = {
        'message_content': {
            'short_advice': 'RULE VIOLATION: Position size exceeds 5%',
            'message_type': 'rule_violation',
            'show_overlay': True,
            'confidence': 1.0
        }
    }
    
    with patch('langgraph.integration_bridge.agent.ainvoke', new_callable=AsyncMock) as mock_agent, \
         patch('langgraph.integration_bridge.send_to_overlay', new_callable=AsyncMock) as mock_send:
        
        mock_agent.return_value = mock_agent_result
        
        # Event 1: First critical message
        context1 = {
            'dom_context': {'ticker': 'AAPL'},
            'timestamp': 1000,
            'cursor_context': {}
        }
        
        result1 = await _process_event_async(context1)
        assert result1['success'] == True
        assert mock_send.call_count == 1
        print("  ✅ First critical message sent")
        
        # Event 2: Same critical message 1 second later (should still send)
        context2 = {
            'dom_context': {'ticker': 'AAPL'},
            'timestamp': 2000,
            'cursor_context': {}
        }
        
        result2 = await _process_event_async(context2)
        assert result2['success'] == True
        assert mock_send.call_count == 2
        print("  ✅ Second critical message sent (no cooldown)")
    
    print("✅ PASSED: Critical messages always send\n")

async def test_rapid_ticker_switches():
    """Test rapid ticker switches"""
    print("\n🧪 TEST: Rapid Ticker Switches")
    print("=" * 60)
    
    # Reset global state
    import langgraph.integration_bridge as bridge
    bridge.last_ticker_shown = None
    bridge.last_message_sent = {}
    
    # Mock agent response
    mock_agent_result = {
        'message_content': {
            'short_advice': 'Ticker info',
            'message_type': 'info',
            'show_overlay': True,
            'confidence': 0.8
        }
    }
    
    with patch('langgraph.integration_bridge.agent.ainvoke', new_callable=AsyncMock) as mock_agent, \
         patch('langgraph.integration_bridge.send_to_overlay', new_callable=AsyncMock) as mock_send:
        
        mock_agent.return_value = mock_agent_result
        
        tickers = ['AAPL', 'TSLA', 'NVDA', 'MSFT', 'GOOGL']
        
        for i, ticker in enumerate(tickers):
            context = {
                'dom_context': {'ticker': ticker},
                'timestamp': 1000 + (i * 100),
                'cursor_context': {}
            }
            
            result = await _process_event_async(context)
            assert result['success'] == True
            assert result.get('skipped') != True
            print(f"  ✅ {ticker} notification sent")
        
        assert mock_send.call_count == len(tickers)
        print(f"  ✅ All {len(tickers)} ticker switches sent correctly")
    
    print("✅ PASSED: Rapid ticker switches work correctly\n")

async def test_show_overlay_false():
    """Test that messages with show_overlay=False are skipped"""
    print("\n🧪 TEST: show_overlay=False Skipped")
    print("=" * 60)
    
    # Reset global state
    import langgraph.integration_bridge as bridge
    bridge.last_ticker_shown = None
    bridge.last_message_sent = {}
    
    # Mock agent response with show_overlay=False
    mock_agent_result = {
        'message_content': {
            'short_advice': 'Monitoring...',
            'message_type': 'info',
            'show_overlay': False,
            'confidence': 0.5
        }
    }
    
    with patch('langgraph.integration_bridge.agent.ainvoke', new_callable=AsyncMock) as mock_agent, \
         patch('langgraph.integration_bridge.send_to_overlay', new_callable=AsyncMock) as mock_send:
        
        mock_agent.return_value = mock_agent_result
        
        context = {
            'dom_context': {'ticker': 'AAPL'},
            'timestamp': 1000,
            'cursor_context': {}
        }
        
        result = await _process_event_async(context)
        assert result['success'] == True
        assert result.get('skipped') == True
        assert mock_send.call_count == 0
        print("  ✅ Message with show_overlay=False skipped")
    
    print("✅ PASSED: show_overlay=False handling works\n")

async def run_all_tests():
    """Run all deduplication tests"""
    print("\n" + "=" * 60)
    print("🔥 DEDUPLICATION LOGIC TESTS")
    print("=" * 60)
    
    await test_ticker_deduplication()
    await test_guidance_cooldown()
    await test_warning_cooldown()
    await test_critical_messages_always_send()
    await test_rapid_ticker_switches()
    await test_show_overlay_false()
    
    print("\n" + "=" * 60)
    print("📊 ALL DEDUPLICATION TESTS PASSED!")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(run_all_tests())
