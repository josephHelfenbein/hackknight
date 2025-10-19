"""
Comprehensive decision engine covering all edge cases
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json

class DecisionEngine:
    """Handles all decision logic for the trading assistant"""
    
    def __init__(self):
        self.decision_history = []
    
    def analyze_situation(self, scene: Dict, market: Dict, profile: Dict, event: Dict) -> Dict[str, Any]:
        """
        Master decision function covering ALL cases
        """
        # 1. SAFETY CHECKS FIRST
        safety_check = self._check_safety_rules(scene, profile)
        if safety_check:
            return safety_check
        
        # 2. MEMORY CONFLICT DETECTION
        memory_conflict = self._check_memory_conflicts(scene, profile, event)
        if memory_conflict:
            return memory_conflict
        
        # 3. MARKET CONDITION ANALYSIS
        market_analysis = self._analyze_market_conditions(market, profile)
        
        # 4. USER BEHAVIOR PATTERN ANALYSIS
        behavior_analysis = self._analyze_user_behavior(scene, profile)
        
        # 5. GENERATE FINAL RECOMMENDATION
        return self._generate_recommendation(
            scene, market, profile, event,
            market_analysis, behavior_analysis
        )
    
    def _check_safety_rules(self, scene: Dict, profile: Dict) -> Optional[Dict]:
        """Check for immediate safety violations"""
        
        # CASE 1: User hovering over buttons too long (panic selling)
        hover = scene.get("hover", {})
        if hover.get("over_button") == "sell" and hover.get("duration_ms", 0) > 5000:
            return {
                "short_advice": "⚠️ Take a breath - you've been hovering over SELL for 5+ seconds",
                "recommended_action": "warning",
                "confidence": 0.95,
                "reasoning": "Extended hover suggests emotional decision-making",
                "show_overlay": True,
                "priority": "high"
            }
        
        # CASE 2: Rapid clicking detection (from event history)
        if self._detect_rapid_clicking():
            return {
                "short_advice": "🛑 STOP - Detected rapid clicking. Take a 30-second break.",
                "recommended_action": "warning", 
                "confidence": 1.0,
                "reasoning": "Rapid clicking indicates emotional trading",
                "show_overlay": True,
                "priority": "critical"
            }
        
        # CASE 3: After-hours trading warning
        if self._is_after_hours() and hover.get("over_button"):
            return {
                "short_advice": "⏰ Markets are closed - this is after-hours trading",
                "recommended_action": "warning",
                "confidence": 0.8,
                "reasoning": "After-hours trading has different risks",
                "show_overlay": True
            }
        
        return None
    
    def _check_memory_conflicts(self, scene: Dict, profile: Dict, event: Dict) -> Optional[Dict]:
        """Check if current action conflicts with user's stated rules"""
        
        memory_items = profile.get("memory_items", [])
        hover = scene.get("hover", {})
        ticker = scene.get("ticker", "")
        
        for memory in memory_items:
            fact = memory.get("fact", "").lower()
            
            # CASE 1: Time-based rules
            if "don't sell" in fact and "minutes" in fact:
                if hover.get("over_button") == "sell":
                    # Extract time from memory (e.g., "don't sell AAPL before 30 minutes")
                    time_match = self._extract_time_from_memory(fact)
                    if time_match and not self._time_rule_satisfied(time_match, ticker):
                        memory["usage_count"] = memory.get("usage_count", 0) + 1
                        return {
                            "short_advice": f"⚠️ Wait - you said {fact}",
                            "recommended_action": "warning",
                            "confidence": 0.9,
                            "reasoning": f"Violates your rule: {fact}",
                            "based_on_memory": [fact],
                            "show_overlay": True
                        }
            
            # CASE 2: Ticker-specific rules
            if ticker.lower() in fact and "never" in fact:
                if ("sell" in fact and hover.get("over_button") == "sell") or \
                   ("buy" in fact and hover.get("over_button") == "buy"):
                    memory["usage_count"] = memory.get("usage_count", 0) + 1
                    return {
                        "short_advice": f"🚫 Remember: {fact}",
                        "recommended_action": "warning", 
                        "confidence": 0.95,
                        "based_on_memory": [fact],
                        "show_overlay": True
                    }
            
            # CASE 3: Strategy conflicts
            strategy = profile.get("strategy", "")
            if strategy == "breakout" and "volume" in fact:
                volume_ok = market.get("volume_1m", 0) > market.get("avg_volume", 0) * 1.5
                if hover.get("over_button") == "buy" and not volume_ok:
                    memory["usage_count"] = memory.get("usage_count", 0) + 1
                    return {
                        "short_advice": "📊 Low volume - wait for breakout confirmation",
                        "recommended_action": "hold",
                        "confidence": 0.8,
                        "reasoning": "Your strategy requires volume confirmation",
                        "based_on_memory": [fact],
                        "show_overlay": True
                    }
        
        return None
    
    def _analyze_market_conditions(self, market: Dict, profile: Dict) -> Dict:
        """Analyze current market conditions"""
        
        analysis = {
            "trend": "neutral",
            "volatility": "normal", 
            "risk_level": "medium",
            "signals": []
        }
        
        # Price movement analysis
        change_pct = market.get("change_pct", 0)
        if abs(change_pct) > 3:
            analysis["volatility"] = "high"
            analysis["risk_level"] = "high"
        
        # Technical indicators
        indicators = market.get("indicators", {})
        rsi = indicators.get("rsi_14", 50)
        
        if rsi > 70:
            analysis["signals"].append("overbought")
        elif rsi < 30:
            analysis["signals"].append("oversold")
        
        # Volume analysis
        volume_ratio = market.get("volume_1m", 0) / max(market.get("avg_volume", 1), 1)
        if volume_ratio > 2:
            analysis["signals"].append("volume_spike")
        
        return analysis
    
    def _analyze_user_behavior(self, scene: Dict, profile: Dict) -> Dict:
        """Analyze user's current behavior patterns"""
        
        behavior = {
            "confidence_level": "normal",
            "decision_speed": "normal",
            "risk_appetite": profile.get("risk_tolerance", "moderate")
        }
        
        # Hover duration analysis
        hover = scene.get("hover", {})
        duration = hover.get("duration_ms", 0)
        
        if duration > 3000:
            behavior["confidence_level"] = "hesitant"
        elif duration < 500 and hover.get("over_button"):
            behavior["decision_speed"] = "impulsive"
        
        return behavior
    
    def _generate_recommendation(self, scene: Dict, market: Dict, profile: Dict, 
                               event: Dict, market_analysis: Dict, behavior_analysis: Dict) -> Dict:
        """Generate final recommendation based on all analysis"""
        
        hover = scene.get("hover", {})
        ticker = scene.get("ticker", "UNKNOWN")
        
        # DEFAULT: No action needed
        if not hover.get("over_button") and event.get("type") != "price_swing":
            return {
                "short_advice": f"Monitoring {ticker}",
                "recommended_action": "monitor",
                "confidence": 0.6,
                "show_overlay": False  # Don't show unless needed
            }
        
        # CASE: User hovering over BUY button
        if hover.get("over_button") == "buy":
            return self._generate_buy_recommendation(scene, market, profile, market_analysis)
        
        # CASE: User hovering over SELL button  
        if hover.get("over_button") == "sell":
            return self._generate_sell_recommendation(scene, market, profile, market_analysis)
        
        # CASE: Price swing event
        if event.get("type") == "price_swing":
            return self._generate_price_swing_recommendation(event, market, profile)
        
        # FALLBACK
        return {
            "short_advice": "Monitoring market conditions",
            "recommended_action": "monitor",
            "confidence": 0.5,
            "show_overlay": False
        }
    
    def _generate_buy_recommendation(self, scene: Dict, market: Dict, profile: Dict, analysis: Dict) -> Dict:
        """Generate buy-specific recommendation"""
        
        ticker = scene.get("ticker", "")
        signals = analysis.get("signals", [])
        
        # Check if conditions are good for buying
        good_signals = ["oversold", "volume_spike"]
        bad_signals = ["overbought"]
        
        confidence = 0.5
        advice = f"Consider buying {ticker}"
        action = "buy"
        
        if any(signal in signals for signal in good_signals):
            confidence += 0.2
            advice = f"Good entry point for {ticker}"
        
        if any(signal in signals for signal in bad_signals):
            confidence -= 0.3
            advice = f"Wait - {ticker} may be overbought"
            action = "hold"
        
        # Risk tolerance adjustment
        if profile.get("risk_tolerance") == "conservative" and analysis.get("volatility") == "high":
            confidence -= 0.2
            advice += " (high volatility - be cautious)"
        
        return {
            "short_advice": advice,
            "recommended_action": action,
            "confidence": max(0.1, min(0.9, confidence)),
            "reasoning": f"Market signals: {', '.join(signals) if signals else 'neutral'}",
            "show_overlay": True
        }
    
    def _generate_sell_recommendation(self, scene: Dict, market: Dict, profile: Dict, analysis: Dict) -> Dict:
        """Generate sell-specific recommendation"""
        
        ticker = scene.get("ticker", "")
        change_pct = market.get("change_pct", 0)
        
        # Default: neutral on selling
        confidence = 0.5
        advice = f"Consider your exit strategy for {ticker}"
        action = "hold"
        
        # Strong sell signals
        if change_pct < -5:  # Down 5%+
            confidence = 0.8
            advice = f"Consider cutting losses on {ticker}"
            action = "sell"
        elif "overbought" in analysis.get("signals", []):
            confidence = 0.7
            advice = f"Good time to take profits on {ticker}"
            action = "sell"
        
        return {
            "short_advice": advice,
            "recommended_action": action,
            "confidence": confidence,
            "reasoning": f"Price change: {change_pct:.1f}%",
            "show_overlay": True
        }
    
    def _generate_price_swing_recommendation(self, event: Dict, market: Dict, profile: Dict) -> Dict:
        """Handle price swing events"""
        
        magnitude = event.get("magnitude_pct", 0)
        direction = event.get("direction", "")
        ticker = event.get("ticker", "")
        
        if abs(magnitude) > 5:  # Major swing
            return {
                "short_advice": f"🚨 {ticker} {direction} {abs(magnitude):.1f}% - check news",
                "recommended_action": "monitor",
                "confidence": 0.9,
                "reasoning": "Significant price movement detected",
                "show_overlay": True,
                "priority": "high"
            }
        
        return {
            "short_advice": f"{ticker} {direction} {abs(magnitude):.1f}%",
            "recommended_action": "monitor", 
            "confidence": 0.6,
            "show_overlay": True
        }
    
    # Helper methods
    def _detect_rapid_clicking(self) -> bool:
        """Detect if user is clicking rapidly (emotional trading)"""
        # Check last 10 seconds for multiple click events
        recent_decisions = [d for d in self.decision_history 
                          if (datetime.now() - d.get("timestamp", datetime.now())).seconds < 10]
        return len(recent_decisions) > 3
    
    def _is_after_hours(self) -> bool:
        """Check if markets are closed"""
        now = datetime.now()
        # Simple check: weekends or outside 9:30-16:00 ET
        if now.weekday() >= 5:  # Weekend
            return True
        # TODO: Add proper market hours check
        return False
    
    def _extract_time_from_memory(self, fact: str) -> Optional[int]:
        """Extract time in minutes from memory fact"""
        import re
        match = re.search(r'(\d+)\s*minutes?', fact)
        return int(match.group(1)) if match else None
    
    def _time_rule_satisfied(self, minutes: int, ticker: str) -> bool:
        """Check if enough time has passed since entry"""
        # TODO: Track entry times per ticker
        # For now, assume rule is not satisfied
        return False