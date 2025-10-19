"""
Message Generation Node - Creates contextual, personalized messages
"""
from typing import Dict, Any
import json

# Currency and index tickers that don't work with stock APIs
CURRENCY_INDICES = {'DXY', 'USDX', 'EURUSD', 'GBPUSD', 'USDJPY', 'VIX', 'TNX'}

def is_valid_stock_ticker(ticker: str) -> bool:
    """Check if ticker is a valid stock (not currency/index)"""
    if not ticker:
        return False
    ticker = ticker.upper().strip()
    # Filter out currency indices and forex pairs
    if ticker in CURRENCY_INDICES:
        return False
    # Filter out forex pairs (usually have / or are 6+ chars)
    if '/' in ticker or len(ticker) > 5:
        return False
    return True

def generate_contextual_message_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate personalized message based on context, safety, and preferences
    Speed target: <50ms (without LLM), <2s (with LLM)
    """
    context_type = state.get("context_classification", "")
    safety = state.get("safety_assessment", {})
    applicable_rules = state.get("applicable_rules", [])
    tool_results = state.get("tool_results", {})
    user_prefs = state.get("user_preferences", {})
    dom = state.get("dom_context", {})
    cursor = state.get("cursor_context", {})
    
    # Priority 1: Rule violations (fast template-based) - CHECK FIRST
    violations = safety.get("violations", [])
    if violations:
        return generate_rule_violation_message(state)
    
    # Priority 2: Safety warnings for emotional trading (no LLM needed - instant)
    if safety.get("emotional_indicators"):
        return generate_safety_message(state)
    
    # Priority 3: Context-specific messages
    if context_type == "ticker_hover":
        return generate_ticker_hover_message(state)
    elif context_type == "new_chart_opened":
        return generate_new_chart_message(state)
    elif context_type in ["sell_button_hover", "buy_button_hover"]:
        return generate_trading_button_message(state)
    elif context_type == "monitoring":
        # Monitoring mode - don't show toasts
        return {
            **state,
            "message_content": {
                "short_advice": "monitoring",
                "message_type": "info",
                "confidence": 0.1,
                "show_overlay": False,
                "display_duration": 0
            }
        }
    
    # Default: Show ticker info ONCE when chart opens
    ticker = dom.get('ticker', 'Unknown')
    price = dom.get('price', 0)
    
    # Skip currencies and indices - they don't work with stock APIs
    if not is_valid_stock_ticker(ticker):
        return {
            **state,
            "message_content": {
                "short_advice": f"{ticker} - currency/index not supported",
                "message_type": "info",
                "confidence": 0.1,
                "show_overlay": False,  # Don't show toast for unsupported tickers
                "display_duration": 0
            }
        }
    
    return {
        **state,
        "message_content": {
            "short_advice": f"{ticker} - monitoring" if price == 0 else f"{ticker}: ${price:.2f}",
            "message_type": "info",
            "confidence": 0.3,
            "show_overlay": True,  # Show once when ticker changes
            "display_duration": 3
        }
    }

def generate_safety_message(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate critical safety warnings - instant response with smart templates"""
    safety = state.get("safety_assessment", {})
    context_type = state.get("context_classification", "")
    dom = state.get("dom_context", {})
    ticker = dom.get("ticker", "")
    
    # CRITICAL SAFETY - Must be instant
    if "rapid_clicking" in safety.get("emotional_indicators", []):
        message = {
            "short_advice": "🛑 STOP - Take a 30-second break",
            "message_type": "critical_warning",
            "confidence": 1.0,
            "reasoning": "Rapid clicking detected - emotional trading pattern",
            "show_overlay": True,
            "display_duration": 5,
            "priority": "critical"
        }
    elif "extended_hover" in safety.get("emotional_indicators", []):
        message = {
            "short_advice": f"⚠️ You've been hovering over {ticker} for 5+ seconds - take a breath",
            "message_type": "warning",
            "confidence": 0.9,
            "reasoning": "Extended hover suggests hesitation or uncertainty",
            "show_overlay": True,
            "display_duration": 3,
            "priority": "high"
        }
    else:
        # No emotional indicators - should not reach here if logic is correct
        message = {"show_overlay": False}
    
    return {**state, "message_content": message}

def generate_rule_violation_message(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate rule violation warnings - smart template-based, instant"""
    safety = state.get("safety_assessment", {})
    applicable_rules = state.get("applicable_rules", [])
    dom = state.get("dom_context", {})
    ticker = dom.get("ticker", "")
    context_type = state.get("context_classification", "")
    
    # CRITICAL FIX: Check for violations in safety assessment FIRST
    violations = safety.get("violations", [])
    
    # If no violations but we have applicable rules with critical priority
    if not violations and applicable_rules:
        # Check if safety marked this as critical (rule violation scenario)
        if safety.get("priority") == "critical":
            violations = applicable_rules
    
    # If still no violations, check if we should treat applicable rules as violations
    if not violations and applicable_rules and context_type in ["sell_button_hover", "buy_button_hover"]:
        violations = applicable_rules
    
    if violations or applicable_rules:
        # Get the violation or rule
        if violations:
            violation = violations[0] if isinstance(violations, list) else violations
            rule_text = violation.get("rule", "") if "rule" in violation else violation.get("fact", "")
        else:
            violation = applicable_rules[0]
            rule_text = violation.get("fact", "")
        
        # Smart rule violation messages based on context
        if "don't sell" in rule_text.lower() or "never sell" in rule_text.lower():
            message = {
                "short_advice": f"🛑 WAIT - You said don't sell {ticker} yet",
                "message_type": "rule_violation",
                "confidence": 0.98,
                "reasoning": f"Your rule: {rule_text}",
                "based_on_memory": [rule_text],
                "show_overlay": True,
                "display_duration": 4,
                "priority": "critical"
            }
        elif "never buy" in rule_text.lower() or "don't buy" in rule_text.lower():
            price = dom.get("price", 0)
            message = {
                "short_advice": f"⚠️ {ticker} at ${price} - you said never buy above limit",
                "message_type": "rule_violation",
                "confidence": 0.95,
                "reasoning": f"Your rule: {rule_text}",
                "based_on_memory": [rule_text],
                "show_overlay": True,
                "display_duration": 4,
                "priority": "high"
            }
        else:
            # Generic rule violation for any other rule
            message = {
                "short_advice": f"⚠️ Wait - you said: {rule_text[:50]}...",
                "message_type": "rule_violation",
                "confidence": 0.95,
                "reasoning": f"Violates your personal rule",
                "based_on_memory": [rule_text],
                "show_overlay": True,
                "display_duration": 4,
                "priority": "high"
            }
    else:
        # Fallback - should not happen
        message = {
            "short_advice": f"⚠️ Check your {ticker} rule",
            "message_type": "rule_violation",
            "confidence": 0.7,
            "show_overlay": True,
            "display_duration": 3
        }
    
    return {**state, "message_content": message}

def generate_ticker_hover_message(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate ticker hover information with sentiment analysis - OPTIMIZED FOR SPEED"""
    dom = state.get("dom_context", {})
    tool_results = state.get("tool_results", {})
    user_prefs = state.get("user_preferences", {})
    
    ticker = dom.get("ticker", "")
    
    # Skip currencies and indices
    if not is_valid_stock_ticker(ticker):
        return {
            **state,
            "message_content": {
                "short_advice": f"{ticker} - currency/index not supported",
                "message_type": "info",
                "confidence": 0.1,
                "show_overlay": False,
                "display_duration": 0
            }
        }
    
    # CRITICAL FIX: Use tool results efficiently - don't wait for slow processing
    market_data = tool_results.get("market_data", {})
    sentiment_data = tool_results.get("sentiment", {})
    
    # Prefer market data for accurate change_pct (Evan's API has real data)
    price = market_data.get("last", dom.get("price", 0))
    change = market_data.get("change_pct", dom.get("change_pct", 0))
    
    # SPEED OPTIMIZATION: Build message immediately with available data
    if sentiment_data and sentiment_data.get("sentiment"):
        # Evan's sentiment API returned data - use it
        sentiment = sentiment_data.get("sentiment", {})
        signal = sentiment.get("trading_signal", "neutral")
        
        # Quick emoji mapping
        emoji_map = {"bullish": "🟢", "bearish": "🔴", "neutral": "⚪"}
        emoji = emoji_map.get(signal, "⚪")
        
        message = {
            "short_advice": f"{ticker}: ${price:.2f} ({change:+.1f}%) {emoji} {signal}",
            "message_type": "info_with_sentiment",
            "confidence": 0.8,
            "show_overlay": True,
            "display_duration": user_prefs.get("message_duration", 3)
        }
    else:
        # Fast fallback - just show price and change
        message = {
            "short_advice": f"{ticker}: ${price:.2f} ({change:+.1f}%)",
            "message_type": "info",
            "confidence": 0.7,
            "show_overlay": True,
            "display_duration": user_prefs.get("message_duration", 2)
        }
    
    return {**state, "message_content": message}

def generate_new_chart_message(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate new chart analysis"""
    dom = state.get("dom_context", {})
    tool_results = state.get("tool_results", {})
    user_prefs = state.get("user_preferences", {})
    
    ticker = dom.get("ticker", "")
    
    # Skip currencies and indices
    if not is_valid_stock_ticker(ticker):
        return {
            **state,
            "message_content": {
                "short_advice": f"{ticker} - currency/index not supported",
                "message_type": "info",
                "confidence": 0.1,
                "show_overlay": False,
                "display_duration": 0
            }
        }
    
    market_data = tool_results.get("market_data", {})
    news_data = tool_results.get("web_search", {})
    
    # Build analysis message - prefer market data for accurate change_pct
    price = market_data.get("last", dom.get("price", 0))
    change = market_data.get("change_pct", dom.get("change_pct", 0))
    sentiment = news_data.get("sentiment", 0)
    
    if abs(change) > 3:  # Significant movement
        direction = "up" if change > 0 else "down"
        message = {
            "short_advice": f"{ticker} {direction} {abs(change):.1f}% - check news and volume",
            "message_type": "analysis",
            "confidence": 0.8,
            "show_overlay": True,
            "display_duration": 4
        }
    else:
        message = {
            "short_advice": f"{ticker} monitoring - ${price:.2f} ({change:+.1f}%)",
            "message_type": "info",
            "confidence": 0.6,
            "show_overlay": True,
            "display_duration": 2
        }
    
    return {**state, "message_content": message}

def generate_trading_button_message(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate smart buy/sell button guidance with personalized trading strategy"""
    context_type = state.get("context_classification", "")
    applicable_rules = state.get("applicable_rules", [])
    tool_results = state.get("tool_results", {})
    dom = state.get("dom_context", {})
    user_prefs = state.get("user_preferences", {})
    
    ticker = dom.get("ticker", "")
    
    # Skip currencies and indices
    if not is_valid_stock_ticker(ticker):
        return {
            **state,
            "message_content": {
                "short_advice": f"{ticker} - currency/index not supported",
                "message_type": "info",
                "confidence": 0.1,
                "show_overlay": False,
                "display_duration": 0
            }
        }
    
    # Get market data and news if available
    market_data = tool_results.get("market_data", {})
    sentiment_data = tool_results.get("sentiment", {})
    news_data = tool_results.get("web_search", {})
    
    # Prefer market data for accurate price and change_pct
    price = market_data.get("last", dom.get("price", 0))
    change_pct = market_data.get("change_pct", dom.get("change_pct", 0))
    
    # Extract news sentiment if available
    news_sentiment = "neutral"
    news_score = 0
    if news_data and "sentiment" in news_data:
        news_score = news_data.get("sentiment", 0)
        if news_score > 0.3:
            news_sentiment = "bullish"
        elif news_score < -0.3:
            news_sentiment = "bearish"
    
    # Get user's trading strategy and rules
    trading_strategy = user_prefs.get("trading_strategy", "")
    personal_rules = user_prefs.get("personal_rules", "")
    common_mistakes = user_prefs.get("common_mistakes", "")
    
    # SELL BUTTON HOVER - Smart template guidance with news sentiment
    if context_type == "sell_button_hover":
        
        # Major drop - immediate guidance
        if change_pct < -5:
            if news_sentiment == "bearish":
                message = {
                    "short_advice": f"🔴 {ticker} down {abs(change_pct):.1f}% with bad news - cut losses now",
                    "message_type": "guidance",
                    "confidence": 0.95,
                    "show_overlay": True,
                    "display_duration": 4
                }
            else:
                message = {
                    "short_advice": f"📉 {ticker} down {abs(change_pct):.1f}% - check your stop loss level",
                    "message_type": "guidance",
                    "confidence": 0.9,
                    "show_overlay": True,
                    "display_duration": 4
                }
        
        # Good profit - suggest taking gains
        elif change_pct > 5:
            if news_sentiment == "bearish":
                message = {
                    "short_advice": f"⚠️ {ticker} up {change_pct:.1f}% but news turning negative - take profits",
                    "message_type": "guidance",
                    "confidence": 0.9,
                    "show_overlay": True,
                    "display_duration": 3
                }
            else:
                message = {
                    "short_advice": f"📈 {ticker} up {change_pct:.1f}% - good time to take profits?",
                    "message_type": "guidance",
                    "confidence": 0.8,
                    "show_overlay": True,
                    "display_duration": 3
                }
        
        # Small loss - hold or cut?
        elif -3 < change_pct < -1:
            if news_sentiment == "bullish":
                message = {
                    "short_advice": f"{ticker} down {abs(change_pct):.1f}% but news positive - hold for recovery",
                    "message_type": "guidance",
                    "confidence": 0.7,
                    "show_overlay": True,
                    "display_duration": 3
                }
            else:
                message = {
                    "short_advice": f"{ticker} down {abs(change_pct):.1f}% - small dip or bigger drop?",
                    "message_type": "guidance",
                    "confidence": 0.6,
                    "show_overlay": True,
                    "display_duration": 3
                }
        
        # No significant movement - still provide guidance
        else:
            if news_sentiment == "bearish":
                message = {
                    "short_advice": f"⚠️ {ticker} at ${price:.2f} - negative news, consider exit",
                    "message_type": "guidance",
                    "confidence": 0.7,
                    "show_overlay": True,
                    "display_duration": 3
                }
            else:
                message = {
                    "short_advice": f"💭 {ticker} at ${price:.2f} - consider your exit strategy",
                    "message_type": "guidance",
                    "confidence": 0.5,
                    "show_overlay": True,
                    "display_duration": 2
                }
    
    # BUY BUTTON HOVER - Smart template guidance with news sentiment
    elif context_type == "buy_button_hover":
        
        # Major drop - potential opportunity
        if change_pct < -5:
            if news_sentiment == "bullish":
                message = {
                    "short_advice": f"📉 {ticker} down {abs(change_pct):.1f}% but news is positive - dip opportunity?",
                    "message_type": "guidance",
                    "confidence": 0.8,
                    "show_overlay": True,
                    "display_duration": 4
                }
            elif news_sentiment == "bearish":
                message = {
                    "short_advice": f"⚠️ {ticker} down {abs(change_pct):.1f}% with negative news - falling knife risk",
                    "message_type": "guidance",
                    "confidence": 0.9,
                    "show_overlay": True,
                    "display_duration": 4
                }
            else:
                message = {
                    "short_advice": f"📉 {ticker} down {abs(change_pct):.1f}% - dip buying opportunity or falling knife?",
                    "message_type": "guidance",
                    "confidence": 0.7,
                    "show_overlay": True,
                    "display_duration": 4
                }
        
        # Strong uptrend - momentum or FOMO?
        elif change_pct > 5:
            if news_sentiment == "bullish":
                message = {
                    "short_advice": f"🚀 {ticker} up {change_pct:.1f}% with positive news - strong momentum!",
                    "message_type": "guidance",
                    "confidence": 0.8,
                    "show_overlay": True,
                    "display_duration": 3
                }
            else:
                message = {
                    "short_advice": f"⚠️ {ticker} up {change_pct:.1f}% - momentum play or chasing?",
                    "message_type": "guidance",
                    "confidence": 0.6,
                    "show_overlay": True,
                    "display_duration": 3
                }
        
        # Moderate gain - good entry?
        elif 2 < change_pct < 5:
            if news_sentiment == "bullish":
                message = {
                    "short_advice": f"📈 {ticker} up {change_pct:.1f}% with good news - trend confirmed",
                    "message_type": "guidance",
                    "confidence": 0.8,
                    "show_overlay": True,
                    "display_duration": 3
                }
            else:
                message = {
                    "short_advice": f"📈 {ticker} up {change_pct:.1f}% - confirm trend before buying",
                    "message_type": "guidance",
                    "confidence": 0.7,
                    "show_overlay": True,
                    "display_duration": 3
                }
        
        # Small movement or no change - use news sentiment
        else:
            if news_sentiment == "bullish" and news_score > 0.5:
                message = {
                    "short_advice": f"💡 {ticker} at ${price:.2f} - positive news sentiment, good entry",
                    "message_type": "guidance",
                    "confidence": 0.7,
                    "show_overlay": True,
                    "display_duration": 3
                }
            elif news_sentiment == "bearish":
                message = {
                    "short_advice": f"⚠️ {ticker} at ${price:.2f} - negative news, wait for better entry",
                    "message_type": "guidance",
                    "confidence": 0.7,
                    "show_overlay": True,
                    "display_duration": 3
                }
            else:
                message = {
                    "short_advice": f"💡 {ticker} at ${price:.2f} - check fundamentals before buying",
                    "message_type": "guidance",
                    "confidence": 0.6,
                    "show_overlay": True,
                    "display_duration": 3
                }
    
    else:
        message = {"show_overlay": False}
    
    return {**state, "message_content": message}

def get_simple_explanation(ticker: str, market_data: Dict) -> str:
    """Generate simple explanations for educational mode"""
    explanations = {
        "AAPL": "Apple Inc - iPhone maker, tech stock",
        "TSLA": "Tesla - Electric car company, high volatility",
        "NVDA": "NVIDIA - AI chip maker, growth stock",
        "SPY": "S&P 500 ETF - tracks overall market"
    }
    
    base_explanation = explanations.get(ticker, f"{ticker} - Stock symbol")
    price = market_data.get("last", 0)
    change = market_data.get("change_pct", 0)
    
    return f"{base_explanation}. Currently ${price:.2f} ({change:+.1f}%)"
