"""Bridge between Joe's middleware and your LangGraph agent"""

import asyncio
import json
import time
import aiohttp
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
    
    # CRITICAL FIX: Less aggressive filtering - focus on buy/sell detection
    trading_data = event.get('trading_data', {})
    interactions = event.get('interactions', [])
    
    # Skip if completely empty
    if not trading_data and not interactions:
        return {'success': True, 'skipped': True, 'reason': 'empty_event'}
    
    # PRIORITY 1: Buy/sell button hovers - NEVER filter these out
    has_buysell_hover = False
    if interactions:
        for interaction in interactions:
            target = interaction.get('target', '')
            hovering = interaction.get('hovering', False)
            
            # CRITICAL: Exact match for Joe's schema values
            if hovering and target in ['buy_button', 'sell_button']:
                has_buysell_hover = True
                print(f"🔥 CRITICAL: {target} hover detected - MUST process!")
                break
    
    # PRIORITY 2: Ticker changes - allow these through
    has_ticker_change = False
    current_ticker = None
    if trading_data:
        ticker_data = trading_data.get('ticker', {})
        if ticker_data and ticker_data.get('symbol'):
            current_ticker = ticker_data.get('symbol')
            has_ticker_change = True
    
    # PRIORITY 3: Other meaningful interactions (clicks, long hovers)
    has_meaningful_interaction = False
    if interactions:
        for interaction in interactions:
            clicked = interaction.get('clicked', False)
            hover_ms = interaction.get('hover_ms', 0)
            
            if clicked or hover_ms > 2000:  # Clicks or 2+ second hovers
                has_meaningful_interaction = True
                break
    
    # CRITICAL FIX: Process if ANY of these conditions are met
    should_process = has_buysell_hover or has_ticker_change or has_meaningful_interaction
    
    if not should_process:
        # Only skip if truly nothing meaningful
        return {'success': True, 'skipped': True, 'reason': 'no_meaningful_content'}
    
    print(f"\n📥 Event from Joe's middleware:")
    print(f"   Type: {event.get('event_type')}")
    print(f"   Timestamp: {event.get('timestamp')}")
    print(f"   Has trading_data: {bool(trading_data)}")
    print(f"   Has interactions: {bool(interactions)}")
    print(f"   Has ticker change: {has_ticker_change}")
    print(f"   Has buy/sell hover: {has_buysell_hover}")
    
    # Show interactions in detail
    for interaction in interactions:
        target = interaction.get('target')
        hovering = interaction.get('hovering')
        print(f"   - {target}: hover={interaction.get('hover_ms')}ms, "
              f"clicked={interaction.get('clicked')}, hovering={hovering}")
        
        # CRITICAL DEBUG: Show buy/sell detection
        if target in ['buy_button', 'sell_button'] and hovering:
            print(f"   🔥 DETECTED {target} HOVER - This should trigger LLM!")
    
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
        
        # CRITICAL FIX: Check for buy/sell interactions FIRST - both hovers AND clicks
        interactions = context.get('interactions', [])
        buy_sell_hover = None
        buy_sell_click = None
        
        for interaction in interactions:
            target = interaction.get('target', '')
            hovering = interaction.get('hovering', False)
            clicked = interaction.get('clicked', False)
            
            # CRITICAL FIX: Match exact Joe's schema values: "buy_button", "sell_button"
            if target in ['buy_button', 'sell_button']:
                action = 'buy' if target == 'buy_button' else 'sell'
                
                # Check for clicks first (actual trades)
                if clicked:
                    buy_sell_click = action
                    print(f"🚨 ACTUAL TRADE: {target} CLICKED!")
                    break
                # Then check for hovers (thinking about trades)
                elif hovering:
                    buy_sell_hover = action
        
        # CRITICAL: Handle actual buy/sell clicks FIRST (highest priority)
        if buy_sell_click and current_ticker:
            print(f"🚨 CRITICAL: Actual {buy_sell_click} trade executed for {current_ticker}!")
            
            # Add to trading memory - actual trade executed
            await add_to_trading_memory(f"executed {buy_sell_click} trade", current_ticker)
            
            # Show immediate confirmation message
            action_emoji = "💰" if buy_sell_click == 'buy' else "🛑"
            price = context.get('dom_context', {}).get('price', 0)
            
            await send_to_overlay({
                'message_type': 'trade_executed',
                'short_advice': f"{action_emoji} TRADE EXECUTED: {buy_sell_click.upper()} {current_ticker} at ${price:.2f}",
                'show_overlay': True,
                'confidence': 1.0
            })
            
            print(f"✅ Trade execution logged for {current_ticker}")
            return {'success': True, 'message': message}
        
        # Handle buy/sell hover if detected (and no click)
        elif buy_sell_hover and current_ticker:
            print(f"💰 PRIORITY: Detected {buy_sell_hover} button hover for {current_ticker}")
            
            # CRITICAL: Add to trading memory FIRST
            await add_to_trading_memory(f"was thinking about {buy_sell_hover}ing", current_ticker)
            
            # CRITICAL FIX: Try to get LLM analysis, but show SOMETHING even if it fails
            full_analysis = await get_full_buysell_analysis(current_ticker, buy_sell_hover, context)
            
            action_emoji = "💰" if buy_sell_hover == 'buy' else "🛑"
            
            if full_analysis:
                # Step 1: Show FULL LLM analysis in modal
                await send_to_overlay({
                    'message_type': 'buysell_analysis',
                    'short_advice': f"{action_emoji} {buy_sell_hover.upper()} {current_ticker}: {full_analysis}",
                    'show_overlay': True,
                    'confidence': 0.9
                })
                
                # Step 2: Also trigger background analysis for chat history
                await trigger_background_buysell_analysis(current_ticker, buy_sell_hover, context, full_analysis)
                
                print(f"✅ Buy/sell analysis complete for {current_ticker}")
            else:
                # CRITICAL FIX: Show fallback message if LLM analysis fails
                print(f"⚠️  LLM analysis failed, showing fallback message for {buy_sell_hover} {current_ticker}")
                
                # Get basic market data for fallback
                price = context.get('dom_context', {}).get('price', 0)
                change_pct = context.get('dom_context', {}).get('change_percent', 0)
                
                # Create intelligent fallback based on price action
                if buy_sell_hover == 'buy':
                    if change_pct < -3:
                        fallback_msg = f"📉 {current_ticker} down {abs(change_pct):.1f}% - potential dip buying opportunity?"
                    elif change_pct > 3:
                        fallback_msg = f"🚀 {current_ticker} up {change_pct:.1f}% - momentum play or chasing?"
                    else:
                        fallback_msg = f"💡 {current_ticker} at ${price:.2f} - check fundamentals before buying"
                else:  # sell
                    if change_pct < -3:
                        fallback_msg = f"📉 {current_ticker} down {abs(change_pct):.1f}% - cut losses or hold for recovery?"
                    elif change_pct > 3:
                        fallback_msg = f"📈 {current_ticker} up {change_pct:.1f}% - good time to take profits?"
                    else:
                        fallback_msg = f"💭 {current_ticker} at ${price:.2f} - consider your exit strategy"
                
                await send_to_overlay({
                    'message_type': 'buysell_analysis',
                    'short_advice': f"{action_emoji} {buy_sell_hover.upper()} {current_ticker}: {fallback_msg}",
                    'show_overlay': True,
                    'confidence': 0.6
                })
                
                print(f"✅ Fallback buy/sell message sent for {current_ticker}")
            
            # Return early - don't do ticker switching analysis for buy/sell hovers
            return {'success': True, 'message': message}
        
        # CRITICAL FIX: Enhanced ticker switching flow - USE FULL LLM TEXT (only if not buy/sell hover)
        if current_ticker and message.get('message_type') == 'info':
            # Step 1: Show default message first
            await send_to_overlay(message)
            
            # Step 2: Get FULL LLM analysis from chat server (not truncated)
            full_analysis = await get_full_ticker_analysis(current_ticker, context)
            
            # Step 3: Show FULL LLM analysis in modal if we got one
            if full_analysis:
                await send_to_overlay({
                    'message_type': 'custom_analysis',
                    'short_advice': f"🧠 {current_ticker}: {full_analysis}",
                    'show_overlay': True,
                    'confidence': 0.9
                })
            
            # Also trigger background analysis for chat history (same full analysis)
            await trigger_background_analysis(current_ticker, context, full_analysis)
        else:
            # Send regular message to overlay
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
            print("� Connected to overlay WebSocket")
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

async def get_full_ticker_analysis(ticker: str, context: Dict[str, Any]):
    """Get FULL LLM analysis for ticker switching (NO TRUNCATION)"""
    try:
        # Get user preferences for trading preferences text
        from langgraph.user_preferences import get_user_preferences
        user_prefs = get_user_preferences()
        
        # Extract market data from context
        dom_context = context.get('dom_context', {})
        market_data = {
            'last': dom_context.get('price', 0),
            'change_pct': dom_context.get('change_percent', 0)
        }
        
        # Get sentiment data if available
        sentiment_data = context.get('sentiment_data')
        
        # Prepare payload for FULL analysis
        payload = {
            'ticker': ticker,
            'market_data': market_data,
            'sentiment_data': sentiment_data,
            'trading_preferences': getattr(user_prefs, 'trading_preferences', 'Default trading preferences'),
            'background_analysis': True,  # Get full analysis, not shortened
            'timestamp': int(time.time() * 1000)
        }
        
        print(f"🎯 Getting FULL LLM analysis for {ticker}...")
        
        # Call chat server for FULL analysis
        async with aiohttp.ClientSession() as session:
            async with session.post(
                'http://localhost:8001/background-analysis',
                json=payload,
                timeout=aiohttp.ClientTimeout(total=5)  # Longer timeout for full analysis
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    analysis = result.get('analysis')
                    
                    if analysis:
                        print(f"✅ FULL analysis received: {len(analysis)} characters")
                        # Return FULL analysis - NO TRUNCATION
                        return analysis
                    else:
                        print(f"⚠️  No analysis returned for {ticker}")
                        return None
                else:
                    print(f"❌ Full analysis failed: HTTP {response.status}")
                    return None
                    
    except asyncio.TimeoutError:
        print(f"⏰ Full analysis timeout for {ticker}")
        return None
    except Exception as e:
        print(f"❌ Full analysis error for {ticker}: {e}")
        return None

async def trigger_background_analysis(ticker: str, context: Dict[str, Any], full_analysis: str = None):
    """Use the FULL LLM analysis for chat history (no additional API call needed)"""
    try:
        # If we already have the full analysis, use it directly
        if full_analysis:
            print(f"🧠 Using existing FULL analysis for chat history: {len(full_analysis)} characters")
            
            # Send FULL analysis to overlay for chat history
            await send_to_overlay({
                'overlay_command': {
                    'message_type': 'background_chat',
                    'short_advice': f"📊 {ticker}: {full_analysis}",
                    'show_overlay': False,  # Don't show as toast
                    'add_to_chat': True,    # Add to chat history
                    'confidence': 0.8
                },
                'timestamp': int(time.time() * 1000)
            })
            return
        
        # Fallback: If no analysis provided, make API call (shouldn't happen with new flow)
        print(f"⚠️  No analysis provided, making fallback API call for {ticker}")
        
        # Get user preferences for trading preferences text
        from langgraph.user_preferences import get_user_preferences
        user_prefs = get_user_preferences()
        
        # Extract market data from context
        dom_context = context.get('dom_context', {})
        market_data = {
            'last': dom_context.get('price', 0),
            'change_pct': dom_context.get('change_percent', 0)
        }
        
        # Get sentiment data if available
        sentiment_data = context.get('sentiment_data')
        
        # Prepare payload for background analysis
        payload = {
            'ticker': ticker,
            'market_data': market_data,
            'sentiment_data': sentiment_data,
            'trading_preferences': getattr(user_prefs, 'trading_preferences', 'Default trading preferences'),
            'background_analysis': True,
            'timestamp': int(time.time() * 1000)
        }
        
        # Call chat server for background analysis
        async with aiohttp.ClientSession() as session:
            async with session.post(
                'http://localhost:8001/background-analysis',
                json=payload,
                timeout=aiohttp.ClientTimeout(total=5)
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    analysis = result.get('analysis')
                    
                    if analysis:
                        print(f"✅ Fallback analysis: {analysis}")
                        
                        # Send to overlay for chat history
                        await send_to_overlay({
                            'overlay_command': {
                                'message_type': 'background_chat',
                                'short_advice': f"📊 {ticker}: {analysis}",
                                'show_overlay': False,  # Don't show as toast
                                'add_to_chat': True,    # Add to chat history
                                'confidence': 0.8
                            },
                            'timestamp': int(time.time() * 1000)
                        })
                    else:
                        print(f"⚠️  No analysis returned for {ticker}")
                else:
                    print(f"❌ Background analysis failed: HTTP {response.status}")
                    
    except asyncio.TimeoutError:
        print(f"⏰ Background analysis timeout for {ticker}")
    except Exception as e:
        print(f"❌ Background analysis error for {ticker}: {e}")

async def get_full_buysell_analysis(ticker: str, action: str, context: Dict[str, Any]):
    """Get FULL LLM analysis for buy/sell button hovers (NO TRUNCATION)"""
    try:
        # Get user preferences for trading preferences text
        from langgraph.user_preferences import get_user_preferences
        user_prefs = get_user_preferences()
        
        # Extract market data from context
        dom_context = context.get('dom_context', {})
        market_data = {
            'last': dom_context.get('price', 0),
            'change_pct': dom_context.get('change_percent', 0)
        }
        
        # Get sentiment data if available
        sentiment_data = context.get('sentiment_data')
        
        # Create specialized prompt for buy/sell analysis
        action_context = f"User is hovering over {action.upper()} button for {ticker}"
        
        # Prepare payload for FULL buy/sell analysis
        payload = {
            'ticker': ticker,
            'market_data': market_data,
            'sentiment_data': sentiment_data,
            'trading_preferences': getattr(user_prefs, 'trading_preferences', 'Default trading preferences'),
            'background_analysis': True,  # Get full analysis, not shortened
            'action_context': action_context,  # Add buy/sell context
            'timestamp': int(time.time() * 1000)
        }
        
        print(f"💰 Getting FULL LLM {action} analysis for {ticker}...")
        
        # Call chat server for FULL buy/sell analysis
        async with aiohttp.ClientSession() as session:
            async with session.post(
                'http://localhost:8001/background-analysis',
                json=payload,
                timeout=aiohttp.ClientTimeout(total=5)  # Longer timeout for full analysis
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    analysis = result.get('analysis')
                    
                    if analysis:
                        print(f"✅ FULL {action} analysis received: {len(analysis)} characters")
                        # Return FULL analysis - NO TRUNCATION
                        return analysis
                    else:
                        print(f"⚠️  No {action} analysis returned for {ticker}")
                        return None
                else:
                    print(f"❌ Full {action} analysis failed: HTTP {response.status}")
                    return None
                    
    except asyncio.TimeoutError:
        print(f"⏰ Full {action} analysis timeout for {ticker}")
        return None
    except Exception as e:
        print(f"❌ Full {action} analysis error for {ticker}: {e}")
        return None

async def add_to_trading_memory(action: str, ticker: str):
    """Add trading action to chat server memory"""
    try:
        payload = {
            'action': action,
            'ticker': ticker,
            'timestamp': int(time.time() * 1000)
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                'http://localhost:8001/add-trading-memory',
                json=payload,
                timeout=aiohttp.ClientTimeout(total=2)
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"📝 Added to trading memory: {action} for {ticker}")
                    return True
                else:
                    print(f"❌ Failed to add to trading memory: HTTP {response.status}")
                    return False
                    
    except asyncio.TimeoutError:
        print(f"⏰ Trading memory timeout for {action} {ticker}")
        return False
    except Exception as e:
        print(f"❌ Trading memory error: {e}")
        return False

async def trigger_background_buysell_analysis(ticker: str, action: str, context: Dict[str, Any], full_analysis: str = None):
    """Use the FULL LLM buy/sell analysis for chat history (no additional API call needed)"""
    try:
        # If we already have the full analysis, use it directly
        if full_analysis:
            print(f"💰 Using existing FULL {action} analysis for chat history: {len(full_analysis)} characters")
            
            action_emoji = "💰" if action == 'buy' else "🛑"
            
            # Send FULL analysis to overlay for chat history
            await send_to_overlay({
                'overlay_command': {
                    'message_type': 'background_chat',
                    'short_advice': f"{action_emoji} {action.upper()} {ticker}: {full_analysis}",
                    'show_overlay': False,  # Don't show as toast
                    'add_to_chat': True,    # Add to chat history
                    'confidence': 0.8
                },
                'timestamp': int(time.time() * 1000)
            })
            return
        
        # Fallback: If no analysis provided, make API call (shouldn't happen with new flow)
        print(f"⚠️  No {action} analysis provided, making fallback API call for {ticker}")
        
        # Get user preferences for trading preferences text
        from langgraph.user_preferences import get_user_preferences
        user_prefs = get_user_preferences()
        
        # Extract market data from context
        dom_context = context.get('dom_context', {})
        market_data = {
            'last': dom_context.get('price', 0),
            'change_pct': dom_context.get('change_percent', 0)
        }
        
        # Get sentiment data if available
        sentiment_data = context.get('sentiment_data')
        
        # Create specialized prompt for buy/sell analysis
        action_context = f"User is considering {action.upper()} action for {ticker}"
        
        # Prepare payload for background buy/sell analysis
        payload = {
            'ticker': ticker,
            'market_data': market_data,
            'sentiment_data': sentiment_data,
            'trading_preferences': getattr(user_prefs, 'trading_preferences', 'Default trading preferences'),
            'background_analysis': True,
            'action_context': action_context,
            'timestamp': int(time.time() * 1000)
        }
        
        # Call chat server for background buy/sell analysis
        async with aiohttp.ClientSession() as session:
            async with session.post(
                'http://localhost:8001/background-analysis',
                json=payload,
                timeout=aiohttp.ClientTimeout(total=5)
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    analysis = result.get('analysis')
                    
                    if analysis:
                        print(f"✅ Fallback {action} analysis: {analysis}")
                        
                        action_emoji = "💰" if action == 'buy' else "🛑"
                        
                        # Send to overlay for chat history
                        await send_to_overlay({
                            'overlay_command': {
                                'message_type': 'background_chat',
                                'short_advice': f"{action_emoji} {action.upper()} {ticker}: {analysis}",
                                'show_overlay': False,  # Don't show as toast
                                'add_to_chat': True,    # Add to chat history
                                'confidence': 0.8
                            },
                            'timestamp': int(time.time() * 1000)
                        })
                    else:
                        print(f"⚠️  No {action} analysis returned for {ticker}")
                else:
                    print(f"❌ Background {action} analysis failed: HTTP {response.status}")
                    
    except asyncio.TimeoutError:
        print(f"⏰ Background {action} analysis timeout for {ticker}")
    except Exception as e:
        print(f"❌ Background {action} analysis error for {ticker}: {e}")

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
