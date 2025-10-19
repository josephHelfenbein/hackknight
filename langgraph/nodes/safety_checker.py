"""
Safety Assessment Node - Evaluates risk and emotional trading patterns
Optimized for DOM-based cursor detection with correct timing assumptions
"""
from typing import Dict, Any

def assess_safety_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Assess safety risks and emotional trading patterns
    Speed target: <2ms (critical path optimization)
    """
    cursor = state.get("cursor_context", {})
    applicable_rules = state.get("applicable_rules", [])
    context_type = state.get("context_classification", "")
    
    safety_assessment = {
        "risk_level": "low",
        "violations": [],
        "emotional_indicators": [],
        "override_needed": False,
        "priority": "normal"
    }
    
    # Fast safety checks for DOM-based system
    hover_duration = cursor.get("hover_duration_ms", 0)
    
    # Critical: Rapid clicking detection (DOM events)
    if cursor.get("rapid_clicking_detected"):
        safety_assessment.update({
            "emotional_indicators": ["rapid_clicking"],
            "risk_level": "critical",
            "priority": "critical",
            "override_needed": True
        })
        return {**state, "safety_assessment": safety_assessment}
    
    # Extended hover detection (DOM timing)
    # ONLY trigger if CURRENTLY hovering (not just has hover duration from past)
    hover_target = cursor.get("hover_target")
    if hover_duration > 5000 and hover_target:  # 5 seconds = hesitation, and must be actively hovering
        safety_assessment["emotional_indicators"].append("extended_hover")
        safety_assessment["risk_level"] = "medium"
    
    # Rule violation checks (only for sell/buy actions)
    if context_type in ["sell_button_hover", "buy_button_hover"] and applicable_rules:
        dom = state.get("dom_context", {})
        ticker = dom.get("ticker", "").lower()
        price = dom.get("price", 0)
        
        for rule in applicable_rules:
            fact = rule.get("fact", "").lower()
            
            # Time-based rules for selling (broader matching)
            if (context_type == "sell_button_hover" and 
                ("don't sell" in fact or "never sell" in fact or "wait to sell" in fact)):
                # Check if rule applies to this ticker or is general
                if ticker in fact or not any(t in fact for t in ["aapl", "tsla", "nvda", "msft"]):
                    safety_assessment["violations"].append({
                        "rule": rule.get("fact", ""),
                        "severity": "high"
                    })
                    safety_assessment["risk_level"] = "high"
                    safety_assessment["priority"] = "critical"
                    break
            
            # Price-based rules for buying (broader matching)
            elif (context_type == "buy_button_hover" and 
                  ("never buy" in fact or "don't buy" in fact or "avoid buying" in fact)):
                # Check if rule applies to this ticker or is general
                if ticker in fact or not any(t in fact for t in ["aapl", "tsla", "nvda", "msft"]):
                    safety_assessment["violations"].append({
                        "rule": rule.get("fact", ""),
                        "severity": "high"
                    })
                    safety_assessment["risk_level"] = "high"
                    safety_assessment["priority"] = "critical"
                    break
    
    # Market volatility override (simplified)
    market = state.get("market_context", {})
    if abs(market.get("change_pct", 0)) > 8:  # Extreme movement
        safety_assessment["override_needed"] = True
        safety_assessment["priority"] = "high"
    
    return {**state, "safety_assessment": safety_assessment}