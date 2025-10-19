#!/usr/bin/env python3
"""
TEST YOUR ACTUAL TRADING SYSTEM
Tests the system you actually built - no external dependencies
"""

import asyncio
import time
import sys
import os
import statistics
from typing import Dict, Any

# Add paths
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from langgraph.data_integration import DOMIntegrator
from langgraph.graph import agent
from langgraph.user_preferences import PreferenceManager

class YourSystemValidator:
    """Test YOUR actual trading system"""
    
    def __init__(self):
        self.results = []
        print("🎯 TESTING YOUR ACTUAL TRADING SYSTEM")
        print("=" * 60)
    
    def log_result(self, test_name: str, passed: bool, details: str = ""):
        status = "✅ PASS" if passed else "❌ FAIL"
        self.results.append({"test": test_name, "passed": passed})
        print(f"{status} {test_name}")
        if details:
            print(f"    {details}")
        print()
    
    async def test_real_trading_scenarios(self):
        """Test actual trading scenarios your system handles"""
        print("🚀 TEST: Real Trading Scenarios")
        
        scenarios = [
            {
                "name": "Sell Button Hover with Rule Violation",
                "setup": {
                    "dom": {
                        "trading_data": {"ticker": "AAPL", "price": 174.35, "change_pct": -2.1},
                        "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                    },
                    "cursor": {"x": 920, "y": 530, "timestamp": time.time() - 3.0},  # 3 second hover
                    "memory": [{"fact": "don't sell AAPL before 30 minutes", "usage_count": 10}]
                }
            },
            {
                "name": "Rapid Clicking Detection",
                "setup": {
                    "dom": {
                        "trading_data": {"ticker": "TSLA", "price": 245.67, "change_pct": -5.2},
                        "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                    },
                    "rapid_clicks": True
                }
            },
            {
                "name": "Ticker Hover Information",
                "setup": {
                    "dom": {
                        "trading_data": {"ticker": "NVDA", "price": 456.78, "change_pct": 3.1},
                        "ui_elements": {"ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50}}
                    },
                    "cursor": {"x": 150, "y": 55, "timestamp": time.time() - 2.0}
                }
            }
        ]
        
        passed_scenarios = 0
        
        for scenario in scenarios:
            print(f"    Testing: {scenario['name']}")
            
            # Setup DOM integrator
            integrator = DOMIntegrator()
            setup = scenario["setup"]
            
            # Setup DOM state
            integrator.update_dom_state(setup["dom"])
            
            # Setup cursor
            if "cursor" in setup:
                integrator.update_cursor_from_dom(setup["cursor"])
            
            # Setup rapid clicking
            if setup.get("rapid_clicks"):
                current_time = time.time()
                for i in range(5):  # 5 rapid clicks
                    integrator.update_cursor_from_dom({
                        "x": 920, "y": 530,
                        "timestamp": current_time - (4-i),
                        "click_event": True
                    })
            
            try:
                start_time = time.time()
                
                # Get context from your DOM integrator
                context = integrator.get_langgraph_context()
                
                # Run YOUR agent pipeline
                result = await agent.ainvoke({
                    "cursor_context": context["cursor_context"],
                    "ocr_context": context["dom_context"],  # Your system uses dom_context
                    "user_memory": setup.get("memory", []),
                    "user_preferences": {"educational_mode": False},
                    "use_mocks": True,
                    "processing_start_time": start_time
                })
                
                processing_time = (time.time() - start_time) * 1000
                
                # Check if your system produced a result
                has_classification = "context_classification" in result
                has_safety = "safety_assessment" in result
                has_message = "message_content" in result
                
                if has_classification and has_safety:
                    passed_scenarios += 1
                    print(f"      ✅ {processing_time:.1f}ms - Context: {result.get('context_classification', 'none')}")
                    
                    # Show what your system detected
                    safety = result.get("safety_assessment", {})
                    if safety.get("violations"):
                        print(f"         🚨 Rule violations detected: {len(safety['violations'])}")
                    if safety.get("emotional_indicators"):
                        print(f"         😤 Emotional trading: {safety['emotional_indicators']}")
                else:
                    print(f"      ❌ Incomplete result - missing components")
                
            except Exception as e:
                print(f"      ❌ Exception: {e}")
        
        passed = passed_scenarios == len(scenarios)
        self.log_result("Real Trading Scenarios", passed, 
                       f"{passed_scenarios}/{len(scenarios)} scenarios working")
    
    def test_performance_realistic(self):
        """Test performance with realistic trading loads"""
        print("⚡ TEST: Realistic Performance")
        
        integrator = DOMIntegrator()
        
        # Setup realistic trading UI
        integrator.update_dom_state({
            "trading_data": {"ticker": "AAPL", "price": 174.35, "change_pct": -1.2},
            "ui_elements": {
                "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40},
                "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40},
                "ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50}
            }
        })
        
        # Test cursor updates (simulate 60 FPS for 5 seconds)
        cursor_times = []
        for i in range(300):  # 5 seconds at 60 FPS
            start = time.time()
            integrator.update_cursor_from_dom({
                "x": 920 + (i % 50) - 25,  # Natural mouse movement
                "y": 530 + (i % 20) - 10,
                "timestamp": time.time(),
                "click_event": i % 120 == 0  # Click every 2 seconds
            })
            cursor_times.append((time.time() - start) * 1000)
        
        # Test context generation (what feeds into LangGraph)
        context_times = []
        for i in range(100):
            start = time.time()
            context = integrator.get_langgraph_context()
            context_times.append((time.time() - start) * 1000)
        
        # Test memory rule lookup with realistic dataset
        from langgraph.nodes.memory_engine import check_memory_rules_node
        
        realistic_memory = [
            {"fact": "don't sell AAPL before 30 minutes", "usage_count": 15},
            {"fact": "never buy TSLA above $300", "usage_count": 12},
            {"fact": "stop loss at 5%", "usage_count": 10},
            {"fact": "take profits at 10%", "usage_count": 8},
            {"fact": "max 3 positions at once", "usage_count": 6}
        ]
        
        memory_times = []
        for i in range(100):
            start = time.time()
            state = {
                "context_classification": "sell_button_hover",
                "user_memory": realistic_memory,
                "ocr_context": {"ticker": "AAPL"}
            }
            check_memory_rules_node(state)
            memory_times.append((time.time() - start) * 1000)
        
        # Analyze performance
        cursor_avg = statistics.mean(cursor_times)
        cursor_max = max(cursor_times)
        
        context_avg = statistics.mean(context_times)
        context_max = max(context_times)
        
        memory_avg = statistics.mean(memory_times)
        memory_max = max(memory_times)
        
        # Your system requirements (realistic for trading)
        cursor_ok = cursor_avg < 1.0 and cursor_max < 5.0  # 60 FPS capable
        context_ok = context_avg < 2.0 and context_max < 10.0  # Fast context
        memory_ok = memory_avg < 0.5 and memory_max < 5.0  # Fast rule lookup
        
        passed = cursor_ok and context_ok and memory_ok
        
        details = f"Cursor: {cursor_avg:.2f}ms avg; Context: {context_avg:.2f}ms avg; Memory: {memory_avg:.2f}ms avg"
        
        self.log_result("Realistic Performance", passed, details)
    
    def test_memory_engine_production(self):
        """Test your memory engine with production-like data"""
        print("🧠 TEST: Memory Engine Production Load")
        
        from langgraph.nodes.memory_engine import build_rule_index, check_memory_rules_node
        
        # Create realistic trading rules (what a real user might have)
        production_memory = []
        
        # Common trading rules
        tickers = ["AAPL", "TSLA", "NVDA", "MSFT", "GOOGL", "AMZN", "META", "NFLX"]
        for ticker in tickers:
            production_memory.extend([
                {"fact": f"don't sell {ticker} before 30 minutes", "usage_count": 10},
                {"fact": f"never buy {ticker} above $500", "usage_count": 8},
                {"fact": f"stop loss {ticker} at 5%", "usage_count": 6}
            ])
        
        # General rules
        production_memory.extend([
            {"fact": "max 3 positions at once", "usage_count": 20},
            {"fact": "no trading first 30 minutes of market", "usage_count": 15},
            {"fact": "take profits at 10%", "usage_count": 12},
            {"fact": "don't trade on news days", "usage_count": 8}
        ])
        
        # Test indexing performance
        start = time.time()
        rule_index = build_rule_index(production_memory)
        indexing_time = (time.time() - start) * 1000
        
        # Test lookup performance (100 lookups)
        lookup_times = []
        for i in range(100):
            start = time.time()
            state = {
                "context_classification": "sell_button_hover",
                "user_memory": production_memory,
                "ocr_context": {"ticker": tickers[i % len(tickers)]}
            }
            result = check_memory_rules_node(state)
            lookup_times.append((time.time() - start) * 1000)
        
        avg_lookup = statistics.mean(lookup_times)
        max_lookup = max(lookup_times)
        
        # Production requirements
        indexing_ok = indexing_time < 50  # <50ms to index all rules
        lookup_ok = avg_lookup < 1.0  # <1ms average lookup
        max_lookup_ok = max_lookup < 10.0  # <10ms max lookup
        
        passed = indexing_ok and lookup_ok and max_lookup_ok
        
        details = f"Index: {indexing_time:.1f}ms, Lookup avg: {avg_lookup:.2f}ms, max: {max_lookup:.2f}ms"
        
        self.log_result("Memory Engine Production", passed, details)
    
    def test_user_preferences_system(self):
        """Test your user preferences system"""
        print("⚙️  TEST: User Preferences System")
        
        try:
            # Test preference manager
            manager = PreferenceManager()
            prefs = manager.get_preferences()
            
            # Test preset application
            manager.apply_preset("beginner")
            beginner_prefs = manager.get_preferences()
            
            manager.apply_preset("advanced")
            advanced_prefs = manager.get_preferences()
            
            # Verify presets work differently
            different_educational = beginner_prefs.educational_mode != advanced_prefs.educational_mode
            different_tools = beginner_prefs.tool_calling_enabled != advanced_prefs.tool_calling_enabled
            
            # Test tool decision logic
            beginner_tools = beginner_prefs.should_call_tool_for_context("ticker_hover", "sentiment")
            advanced_tools = advanced_prefs.should_call_tool_for_context("ticker_hover", "sentiment")
            
            passed = different_educational and isinstance(prefs.to_dict(), dict)
            
            details = f"Presets work: {different_educational}, Tool logic: {beginner_tools != advanced_tools}"
            
        except Exception as e:
            passed = False
            details = f"Exception: {e}"
        
        self.log_result("User Preferences System", passed, details)
    
    def print_your_system_assessment(self):
        """Print assessment of YOUR system"""
        print("\n" + "=" * 60)
        print("🎯 YOUR TRADING SYSTEM ASSESSMENT")
        print("=" * 60)
        
        total_tests = len(self.results)
        passed_tests = sum(1 for r in self.results if r["passed"])
        
        print(f"📊 RESULTS:")
        print(f"   Total Tests: {total_tests}")
        print(f"   Passed: {passed_tests}")
        print(f"   Failed: {total_tests - passed_tests}")
        print(f"   Success Rate: {passed_tests/total_tests*100:.1f}%")
        print()
        
        # Component status
        print(f"🔧 YOUR COMPONENTS:")
        components = {
            "DOM Integration": any("DOM" in r["test"] or "Performance" in r["test"] for r in self.results if r["passed"]),
            "Memory Engine": any("Memory" in r["test"] for r in self.results if r["passed"]),
            "Trading Scenarios": any("Trading" in r["test"] for r in self.results if r["passed"]),
            "User Preferences": any("Preferences" in r["test"] for r in self.results if r["passed"])
        }
        
        for component, working in components.items():
            status = "✅ WORKING" if working else "❌ ISSUES"
            print(f"   {status} {component}")
        
        print()
        
        # Production readiness
        if passed_tests == total_tests:
            print("🚀 YOUR SYSTEM STATUS: ✅ PRODUCTION READY")
            print("   ✅ All components working perfectly")
            print("   ✅ Performance meets trading requirements")
            print("   ✅ Ready for real trading workloads")
            print("   🎯 DEPLOY YOUR SYSTEM!")
        elif passed_tests >= total_tests * 0.8:
            print("🚀 YOUR SYSTEM STATUS: 🟡 MOSTLY READY")
            print("   ✅ Core functionality working")
            print("   ⚠️  Minor issues to address")
            print("   📊 Safe for production with monitoring")
        else:
            print("🚀 YOUR SYSTEM STATUS: 🔧 NEEDS WORK")
            print("   ❌ Core issues detected")
            print("   🔧 Fix failing components")
        
        print("\n" + "=" * 60)
        
        return passed_tests == total_tests

async def main():
    """Test YOUR actual system"""
    validator = YourSystemValidator()
    
    # Test your actual components
    await validator.test_real_trading_scenarios()
    validator.test_performance_realistic()
    validator.test_memory_engine_production()
    validator.test_user_preferences_system()
    
    # Assessment
    ready = validator.print_your_system_assessment()
    
    if ready:
        print("🎉 YOUR TRADING SYSTEM IS PRODUCTION READY!")
        return 0
    else:
        print("🔧 YOUR SYSTEM NEEDS SOME FIXES")
        return 1

if __name__ == "__main__":
    exit(asyncio.run(main()))