"""
Memory Engine Node - Sub-millisecond rule retrieval for DOM-based trading
Optimized with pre-computed indexes and fast lookups
"""
from typing import Dict, Any, List

# Global rule cache with context-based indexing
RULE_CACHE = {}
CONTEXT_RULE_MAP = {
    "sell_button_hover": ["sell_warnings", "position_rules", "time_constraints"],
    "buy_button_hover": ["buy_warnings", "position_rules", "risk_limits"],
    "ticker_hover": ["watchlist_rules", "analysis_preferences"],
    "emotional_trading_detected": ["safety_rules"],
    "new_chart_opened": ["analysis_preferences", "notification_rules"]
}

def build_rule_index(memory_items: List[Dict]) -> Dict:
    """Build optimized rule index for trading overlay specs"""
    index = {
        "sell_warnings": [],      # "don't sell AAPL before 30 minutes"
        "buy_warnings": [],       # "never buy TSLA above $300"
        "position_rules": [],     # "max 3 positions at once"
        "risk_limits": [],        # "stop loss at 5%", "max $1000 per trade"
        "time_constraints": [],   # "no trading first 30 min of market"
        "watchlist_rules": [],    # "only trade FAANG stocks"
        "analysis_preferences": [], # "always check RSI before buying"
        "safety_rules": [],       # "take break after 5 trades"
        "notification_rules": []  # "alert me on 10% moves"
    }
    
    for item in memory_items:
        fact = item.get("fact", "").lower()
        
        # Categorize by trading-specific patterns
        if "don't sell" in fact or "never sell" in fact or "wait to sell" in fact:
            index["sell_warnings"].append(item)
        
        elif "don't buy" in fact or "never buy" in fact or "avoid buying" in fact:
            index["buy_warnings"].append(item)
        
        elif "max position" in fact or "limit position" in fact or "only hold" in fact:
            index["position_rules"].append(item)
        
        elif "stop loss" in fact or "max loss" in fact or "risk" in fact:
            index["risk_limits"].append(item)
        
        elif "minutes" in fact or "hours" in fact or "market open" in fact or "before" in fact:
            index["time_constraints"].append(item)
        
        elif "only trade" in fact or "watchlist" in fact or "focus on" in fact:
            index["watchlist_rules"].append(item)
        
        elif "check" in fact or "analyze" in fact or "rsi" in fact or "volume" in fact:
            index["analysis_preferences"].append(item)
        
        elif "break" in fact or "stop trading" in fact or "calm down" in fact:
            index["safety_rules"].append(item)
        
        elif "alert" in fact or "notify" in fact or "tell me" in fact:
            index["notification_rules"].append(item)
        
        else:
            # Default to sell warnings for safety
            index["sell_warnings"].append(item)
    
    # Sort all categories by usage (most used first)
    for category in index:
        index[category].sort(key=lambda x: x.get("usage_count", 0), reverse=True)
    
    return index

def check_memory_rules_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Lightning-fast rule lookup for DOM-based trading
    Speed target: <0.5ms
    """
    context_type = state.get("context_classification", "")
    user_memory = state.get("user_memory", [])
    dom = state.get("dom_context", {})
    ticker = dom.get("ticker", "").lower()
    
    # Build index if not cached (only happens once per session)
    memory_hash = hash(str(sorted([item.get("fact", "") for item in user_memory])))
    if memory_hash not in RULE_CACHE:
        RULE_CACHE[memory_hash] = build_rule_index(user_memory)
    
    rule_index = RULE_CACHE[memory_hash]
    applicable_rules = []
    
    # Fast context-based rule retrieval
    rule_categories = CONTEXT_RULE_MAP.get(context_type, [])
    
    for category in rule_categories:
        # Get rules from category and filter by ticker
        category_rules = rule_index.get(category, [])
        for rule in category_rules:
            fact = rule.get("fact", "").lower()
            # Check if rule applies to current ticker
            if ticker and ticker in fact:
                applicable_rules.append(rule)
            # Also include general rules (no specific ticker mentioned)
            elif not any(t in fact for t in ["aapl", "tsla", "nvda", "msft", "spy", "qqq"]):
                applicable_rules.append(rule)
    
    # Remove duplicates while preserving order
    seen = set()
    unique_rules = []
    for rule in applicable_rules:
        rule_id = rule.get("fact", "")
        if rule_id not in seen:
            seen.add(rule_id)
            unique_rules.append(rule)
    
    return {
        **state,
        "applicable_rules": unique_rules[:3]  # Max 3 rules for speed
    }