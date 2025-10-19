"""Bridge between Joe's middleware and your LangGraph agent"""

import asyncio
import json
import time
from typing import Dict, Any
from langgraph.graph import agent
from langgraph.data_integration import DOMIntegrator
from langgraph.tools.get_user_actions import set_agent_invoker, start_tradingview_listener
import websockets

# Global state
integrator = DOMIntegrator()
session_events = []
last_ticker_shown = None  # Track last ticker to show notification only once
last_message_sent = {}  # Track last message per type with timestamp for cooldown (message_key -> timestamp)

# CRITICAL FIX: Persistent WebSocket connection to avoid connection overhead
overlay_websocket = None

def updatePreferences(preferences: Dict[str, Any]):
    """Update user preferences from UI"""
    from langgraph.user_preferences import preference_manager
    
    try:
        # Update each preference
        for key, value in preferences.items():
            if hasattr(preference_manager.preferences, key):
                setattr(preference_manager.preferences, key, value)
        
        # CRITICAL FIX: Also handle trading preferences text
        if 'trading_preferences' in preferences:
            preference_manager.preferences.trading_preferences = preferences['trading_preferences']
        
        # Save to file
        preference_manager.save_preferences()
        
        print(f"✅ Preferences updated: {len(preferences)} settings")
        return {'success': True}
    except Exception as e:
        print(f"❌ Error updating preferences: {e}")
        return {'success': False, 'error': str(e)}

def handleEvent(event: Dict[str, Any]):
    """Handle event from Joe's middleware (sync wrapper)"""
    
    # CRITICAL FIX: More aggressive filtering to stop DOM spam
    trading_data = event.get('trading_data', {})
    interactions = event.get('interactions', [])
    
    # Skip if no trading data and no interactions
    if not trading_data and not interactions:
        return {'success': True, 'skipped': True, 'reason': 'empty_event'}
    
    # FILTER: Skip events with only "show: false" or empty interactions
    if interactions:
        meaningful_interactions = [i for i in interactions if i.get('hovering') or i.get('clicked') or i.get('hover_ms', 0) > 500]
        if not meaningful_interactions and not trading_data:
            return {'success': True, 'skipped': True, 'reason': 'no_meaningful_interactions'}
    
    # CRITICAL FIX: Skip if only DOM state changes with no user interaction
    if trading_data and not interactions:
        # Only process if there's a ticker change or significant price change
        current_ticker = trading_data.get('ticker')
        current_price = trading_data.get('price', 0)
        
        # Skip if just DOM updates without user interaction
        if not current_ticker or current_price == 0:
            return {'success': True, 'skipped': True, 'reason': 'dom_state_only'}
    
    print(f"\n📥 Event from Joe's middleware:")
    print(f"   Type: {event.get('event_type')}")
    print(f"   Timestamp: {event.get('timestamp')}")
    
    # Show interactions
    for interaction in interactions:
        print(f"   - {interaction.get('target')}: hover={interaction.get('hover_ms')}ms, "
              f"clicked={interaction.get('clicked')}, hovering={interaction.get('hovering')}")
    
    # Track event
    session_events.append(event)
    
    # Parse event
    integrator.update_from_joe_event(event)
    context = integrator.get_langgraph_context()
    
    # Schedule async agent invocation
    try:
        loop = asyncio.get_event_loop()
        loop.create_task(_process_event_async(context))
        return {'success': True, 'scheduled': True}
    except Exception as e:
        print(f"❌ Error scheduling: {e}")
        return {'success': False, 'error': str(e)}

async def _process_event_async(context: Dict[str, Any]):
    """Async helper to invoke agent with smart deduplication"""
    global last_ticker_shown, last_message_sent
    
    pipeline_start = time.time()
    
    try:
        # Get user preferences from UI (will be passed from frontend)
        # For now, use defaults - will be updated when UI sends preferences
        from langgraph.user_preferences import get_user_preferences
        user_prefs = get_user_preferences()
        
        prefs_time = (time.time() - pipeline_start) * 1000
        
        agent_start = time.time()
        result = await agent.ainvoke({
            **context,
            'user_memory': [],
            'user_preferences': user_prefs.to_dict(),
            'use_mocks': False
        })
        
        agent_time = (time.time() - agent_start) * 1000
        
        message = result.get('message_content', {})
        
        print(f"📤 Agent response (took {agent_time:.1f}ms):")
        print(f"   Type: {message.get('message_type')}")
        print(f"   Advice: {message.get('short_advice')}")
        print(f"   Show: {message.get('show_overlay')}")
        
        # Only apply deduplication if show_overlay is True
        if not message.get('show_overlay'):
            return {'success': True, 'message': message, 'skipped': True}
        
        current_ticker = context.get('dom_context', {}).get('ticker')
        current_time = context.get('timestamp', 0)
        
        # 1. TICKER INFO DEDUPLICATION - Show once per ticker
        if message.get('message_type') == 'info':
            # Check if this is a ticker notification (not a monitoring message)
            if 'monitoring' not in message.get('short_advice', '').lower():
                if current_ticker:
                    # If ticker changed, reset and allow notification
                    if current_ticker != last_ticker_shown:
                        last_ticker_shown = current_ticker
                        print(f"✅ New ticker: {current_ticker} - showing notification")
                    else:
                        # Same ticker - skip duplicate
                        print(f"⏭️  Skipping duplicate ticker notification for {current_ticker}")
                        return {'success': True, 'message': message, 'skipped': True}
        
        # 2. GUIDANCE/WARNING COOLDOWN - 5 second window per message type + context
        if message.get('message_type') in ['guidance', 'warning', 'critical_warning']:
            # Create message key from type + ticker (not full content)
            # This allows different messages for different tickers but prevents spam for same ticker
            message_key = f"{message.get('message_type')}:{current_ticker}"
            last_sent_time = last_message_sent.get(message_key, 0)
            
            # Check if cooldown period has passed
            if last_sent_time > 0 and current_time - last_sent_time < 5000:
                cooldown_remaining = (5000 - (current_time - last_sent_time)) / 1000
                print(f"⏭️  Cooldown active for '{message.get('message_type')}' on {current_ticker} - {cooldown_remaining:.1f}s remaining")
                return {'success': True, 'message': message, 'skipped': True}
            
            # Update last sent time
            last_message_sent[message_key] = current_time
            print(f"✅ Sending '{message.get('message_type')}' for {current_ticker}")
        
        # 3. CRITICAL MESSAGES - Always send (rule_violation, etc.)
        if message.get('message_type') in ['rule_violation']:
            print(f"✅ Critical message - always send")
        
        # Send to Electron overlay
        await send_to_overlay(message)
        
        return {'success': True, 'message': message}
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return {'success': False, 'error': str(e)}

async def ensure_overlay_connection():
    """Ensure we have a persistent connection to overlay"""
    global overlay_websocket
    
    # Check if connection is None or closed (handle different websockets versions)
    needs_connection = (overlay_websocket is None or 
                       getattr(overlay_websocket, 'closed', True) or
                       overlay_websocket.close_code is not None)
    
    if needs_connection:
        try:
            # CRITICAL FIX: Add aggressive timeout to prevent 3.5 second delays
            overlay_websocket = await asyncio.wait_for(
                websockets.connect('ws://localhost:9320/overlay'),
                timeout=0.5  # 500ms timeout - fail fast if overlay not ready
            )
            print("🔗 Connected to overlay WebSocket")
        except asyncio.TimeoutError:
            print(f"❌ Overlay connection timeout (500ms) - overlay may not be running")
            overlay_websocket = None
        except Exception as e:
            print(f"❌ Failed to connect to overlay: {e}")
            overlay_websocket = None
    
    return overlay_websocket

async def send_to_overlay(message: Dict[str, Any]):
    """Send message to Electron overlay via persistent WebSocket - OPTIMIZED FOR SPEED"""
    send_start = time.time()
    
    try:
        # Use persistent connection instead of creating new one each time
        ws = await ensure_overlay_connection()
        
        if ws is None:
            print(f"⚠️  No overlay connection available")
            return
        
        connection_time = (time.time() - send_start) * 1000
        
        # Send message
        message_data = json.dumps({
            'overlay_command': message,
            'timestamp': int(time.time() * 1000)
        })
        
        await ws.send(message_data)
        
        total_time = (time.time() - send_start) * 1000
        print(f"⚡ Sent to overlay UI in {total_time:.1f}ms (connection: {connection_time:.1f}ms)")
        
    except websockets.exceptions.ConnectionClosed:
        print("🔄 Overlay connection closed, reconnecting...")
        overlay_websocket = None
        # Retry once with new connection
        try:
            ws = await ensure_overlay_connection()
            if ws:
                await ws.send(json.dumps({
                    'overlay_command': message,
                    'timestamp': int(time.time() * 1000)
                }))
                total_time = (time.time() - send_start) * 1000
                print(f"⚡ Sent to overlay UI (retry) in {total_time:.1f}ms")
        except Exception as e:
            print(f"⚠️  Failed to send after retry: {e}")
    except Exception as e:
        print(f"⚠️  Failed to send to overlay: {e}")

async def start_integration():
    """Start the integration bridge"""
    print("🚀 Starting integration bridge...")
    print("=" * 60)
    
    set_agent_invoker(handleEvent)
    await start_tradingview_listener()
    
    print("✅ Bridge active!")
    print("   Listening: ws://localhost:9312/tradingview")
    print("   Sending to: ws://localhost:9320/overlay")
    print("=" * 60)
    
    try:
        while True:
            await asyncio.sleep(60)
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")

if __name__ == "__main__":
    asyncio.run(start_integration())
