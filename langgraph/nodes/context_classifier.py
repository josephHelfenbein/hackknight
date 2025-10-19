"""
Context Classification Node - Fast DOM-based situation detection
Optimized for <5ms response time
"""
from typing import Dict, Any

# Pre-computed classification rules for speed
CLASSIFICATION_RULES = {
    "sell_button": "sell_button_hover",
    "buy_button": "buy_button_hover", 
    "ticker_display": "ticker_hover",
    "price_display": "price_hover"
}

def classify_context_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Ultra-fast context classification for DOM-based trading
    Speed target: <3ms (critical path)
    """
    cursor = state.get("cursor_context", {})
    ocr = state.get("ocr_context", {})
    
    hover_target = cursor.get("hover_target")
    hover_duration = cursor.get("hover_duration_ms", 0)
    rapid_clicking = cursor.get("rapid_clicking_detected", False)
    
    # Priority 1: Emotional trading (immediate response)
    if rapid_clicking:
        context_type = "emotional_trading_detected"
    
    # Priority 2: Intentional hover (>500ms for testing, >1500ms for production)
    # BUT: Only if currently hovering (not clicked and moved away)
    elif hover_target and hover_duration > 500 and cursor.get("currently_hovering"):
        context_type = CLASSIFICATION_RULES.get(hover_target, "unknown_hover")
    
    # Priority 3: Ticker change detection - CRITICAL for showing ticker toast
    elif ocr.get("ticker_changed") or cursor.get("context_override") == "new_chart_opened":
        context_type = "new_chart_opened"  # Triggers tools and ticker toast
    
    # Priority 5: Any hover target (even short duration)
    elif hover_target:
        context_type = CLASSIFICATION_RULES.get(hover_target, "unknown_hover")
    
    # Default: monitoring mode - NO tools, just monitoring
    else:
        context_type = "monitoring"  # Don't trigger tools for every event
    
    return {
        **state,
        "context_classification": context_type
    }