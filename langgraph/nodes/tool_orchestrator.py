"""
Tool Orchestration Node - Intelligent tool selection based on context and preferences
"""
from typing import Dict, Any, List

def decide_tool_calls_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Intelligent tool selection based on context and granular user preferences
    Speed target: <3ms (optimized with preference-based filtering)
    """
    from ..user_preferences import get_user_preferences, UserPreferences
    
    context_type = state.get("context_classification", "")
    safety = state.get("safety_assessment", {})
    dom = state.get("dom_context", {})
    ticker = dom.get("ticker", "")
    
    # Get user preferences from state (if provided) or use defaults
    user_prefs_dict = state.get("user_preferences", {})
    if user_prefs_dict and isinstance(user_prefs_dict, dict):
        # Use preferences from state
        prefs = UserPreferences.from_dict(user_prefs_dict)
    else:
        # Fall back to global preferences
        prefs = get_user_preferences()
    
    tool_decisions = []
    
    # CRITICAL: Skip tools for currency/index tickers BEFORE making any API calls
    if not is_valid_stock_ticker(ticker):
        print(f"⏭️  Skipping tools for unsupported ticker: {ticker}")
        return {**state, "tool_decisions": []}
    
    # Skip tools if safety override needed or tool calling disabled
    if safety.get("override_needed") or not prefs.tool_calling_enabled:
        return {**state, "tool_decisions": []}
    
    # Check for major price movement (triggers news)
    price_change = state.get("market_context", {}).get("change_pct", 0)
    if abs(price_change) > 5:
        context_type = "major_price_move"  # Special context for big moves
    
    # Determine tools based on context and preferences
    potential_tools = ["market_data", "sentiment", "web_search", "position_data"]
    
    for tool in potential_tools:
        if prefs.should_call_tool_for_context(context_type, tool):
            tool_decisions.append(tool)
    
    # Special cases based on context
    if context_type == "emotional_trading_detected":
        # No tools needed for emotional trading - immediate template response
        tool_decisions = []
    
    elif context_type == "ticker_hover" and prefs.educational_mode:
        # Educational mode always gets market data for explanations
        if "market_data" not in tool_decisions:
            tool_decisions.append("market_data")
    
    return {
        **state,
        "tool_decisions": tool_decisions,
        "user_preferences": prefs.to_dict()  # Pass preferences to other nodes
    }

def is_valid_stock_ticker(ticker: str) -> bool:
    """Check if ticker is a valid stock (not currency/index)"""
    if not ticker:
        return False
    ticker = ticker.upper().strip()
    # Currency and index tickers that don't work with stock APIs
    CURRENCY_INDICES = {'DXY', 'USDX', 'EURUSD', 'GBPUSD', 'USDJPY', 'VIX', 'TNX'}
    if ticker in CURRENCY_INDICES:
        return False
    # Filter out forex pairs (usually have / or are 6+ chars)
    if '/' in ticker or len(ticker) > 5:
        return False
    return True

async def execute_tools_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute selected tools in parallel with preference-based optimization
    CRITICAL FIX: Optimized for speed - Evan's APIs are fast, processing after is slow
    """
    from ..tools.tool_wrapper import (
        call_market_tool, call_websearch_tool, call_profile_tool,
        mock_market_data, mock_profile_data
    )
    from ..tools.sentiment_tool import call_sentiment_tool, mock_sentiment_data
    import asyncio
    import time
    
    start_time = time.time()
    tool_decisions = state.get("tool_decisions", [])
    dom = state.get("dom_context", {})
    ticker = dom.get("ticker", "AAPL")
    use_mocks = state.get("use_mocks", True)
    
    tool_results = {}
    
    if not tool_decisions:
        print(f"⚡ No tools needed - {(time.time() - start_time)*1000:.1f}ms")
        return {**state, "tool_results": tool_results}
    
    print(f"🔧 Executing tools: {tool_decisions}")
    
    # CRITICAL OPTIMIZATION: Execute tools in parallel with aggressive timeout
    tasks = []
    
    # Market data tool (Evan's API - fast)
    if "market_data" in tool_decisions:
        if use_mocks:
            tool_results["market_data"] = mock_market_data(ticker)
        else:
            tasks.append(("market_data", call_market_tool(ticker)))
    
    # Sentiment analysis tool (Evan's API - fast)
    if "sentiment" in tool_decisions:
        if use_mocks:
            tool_results["sentiment"] = mock_sentiment_data(ticker)
        else:
            tasks.append(("sentiment", call_sentiment_tool(ticker)))
    
    # Web search tool (potentially slow - limit this)
    if "web_search" in tool_decisions:
        if use_mocks:
            tool_results["web_search"] = {
                "ticker": ticker,
                "news_summary": f"Recent news for {ticker}",
                "articles": [],
                "sentiment": 0.0,
                "mock": True
            }
        else:
            tasks.append(("web_search", call_websearch_tool(ticker)))
    
    # Position tracking tool (local - fast)
    if "position_data" in tool_decisions:
        if use_mocks:
            tool_results["position_data"] = mock_profile_data()
        else:
            tasks.append(("position_data", call_profile_tool()))
    
    # CRITICAL FIX: Execute async tasks with very aggressive timeout
    if tasks:
        try:
            # Reduced timeout from 3s to 1.5s - Evan's APIs are fast
            results = await asyncio.wait_for(
                asyncio.gather(*[task[1] for task in tasks], return_exceptions=True),
                timeout=1.5  # Aggressive timeout - if APIs are slow, use fallback
            )
            
            for i, (tool_name, _) in enumerate(tasks):
                result = results[i]
                if not isinstance(result, Exception):
                    tool_results[tool_name] = result
                    print(f"✅ {tool_name}: success")
                else:
                    print(f"❌ {tool_name} failed: {result}")
                    # Add fallback data for failed tools
                    if tool_name == "market_data":
                        tool_results[tool_name] = mock_market_data(ticker)
                    elif tool_name == "sentiment":
                        tool_results[tool_name] = mock_sentiment_data(ticker)
                    
        except asyncio.TimeoutError:
            print("⚠️  Tool execution timeout - using fallback data")
            # Provide fallback data for timeout
            if "market_data" in tool_decisions:
                tool_results["market_data"] = mock_market_data(ticker)
            if "sentiment" in tool_decisions:
                tool_results["sentiment"] = mock_sentiment_data(ticker)
    
    execution_time = (time.time() - start_time) * 1000
    print(f"⚡ Tools completed in {execution_time:.1f}ms")
    
    return {
        **state,
        "tool_results": tool_results
    }
