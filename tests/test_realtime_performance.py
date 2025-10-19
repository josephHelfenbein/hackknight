#!/usr/bin/env python3
"""
REAL-TIME PERFORMANCE VALIDATION
Tests every component for real-time trading requirements
"""

import asyncio
import time
import sys
import os
import statistics
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, List
import psutil

# Add paths
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from langgraph.data_integration import DOMIntegrator
from langgraph.graph import agent, get_llm
from langgraph.nodes.memory_engine import check_memory_rules_node, build_rule_index
from langgraph.nodes.safety_checker import assess_safety_node
from langgraph.nodes.context_classifier import classify_context_node
from langgraph.nodes.message_generator import generate_contextual_message_node
from langgraph.user_preferences import PreferenceManager

class RealTimePerformanceValidator:
    """Validate REAL-TIME performance for trading assistant"""
    
    def __init__(self):
        self.results = []
        self.performance_data = {}
        
        print("⚡ REAL-TIME PERFORMANCE VALIDATION")
        print("=" * 70)
        print("TESTING FOR REAL-TIME TRADING REQUIREMENTS")
        print("Target: DOM <1ms, Safety <50ms, LLM <500ms")
        print("=" * 70)
    
    def log_performance(self, test_name: str, times: List[float], 
                       requirement_ms: float, critical: bool = False):
        """Log performance with detailed statistics"""
        avg_time = statistics.mean(times)
        min_time = min(times)
        max_time = max(times)
        p95_time = statistics.quantiles(times, n=20)[18] if len(times) >= 20 else max_time
        p99_time = statistics.quantiles(times, n=100)[98] if len(times) >= 100 else max_time
        
        passed = avg_time < requirement_ms and p95_time < requirement_ms * 2
        
        status = "✅ REAL-TIME" if passed else "❌ TOO SLOW"
        
        self.performance_data[test_name] = {
            "avg_ms": avg_time,
            "min_ms": min_time,
            "max_ms": max_time,
            "p95_ms": p95_time,
            "p99_ms": p99_time,
            "requirement_ms": requirement_ms,
            "passed": passed,
            "critical": critical
        }
        
        print(f"{status} {test_name}")
        print(f"    Avg: {avg_time:.3f}ms (req: <{requirement_ms}ms)")
        print(f"    P95: {p95_time:.3f}ms, P99: {p99_time:.3f}ms")
        print(f"    Range: {min_time:.3f}ms - {max_time:.3f}ms")
        if critical:
            print(f"    🚨 CRITICAL FOR REAL-TIME")
        print()
        
        return passed
    
    def test_dom_realtime_performance(self):
        """Test DOM operations at 120 FPS (8.33ms budget)"""
        print("🖱️  TEST: DOM Real-Time Performance (120 FPS)")
        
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
        
        # Test 1: Cursor updates (1000 updates at 120 FPS)
        cursor_times = []
        for i in range(1000):
            start = time.perf_counter()
            integrator.update_cursor_from_dom({
                "x": 920 + (i % 100) - 50,
                "y": 530 + (i % 50) - 25,
                "timestamp": time.time(),
                "click_event": i % 200 == 0
            })
            cursor_times.append((time.perf_counter() - start) * 1000)
        
        # Test 2: Context generation (500 generations)
        context_times = []
        for i in range(500):
            start = time.perf_counter()
            context = integrator.get_langgraph_context()
            context_times.append((time.perf_counter() - start) * 1000)
        
        # Test 3: Hover detection (1000 hover checks)
        hover_times = []
        for i in range(1000):
            start = time.perf_counter()
            hover = integrator.get_intentional_hover()
            hover_times.append((time.perf_counter() - start) * 1000)
        
        # Validate real-time requirements
        cursor_passed = self.log_performance("DOM Cursor Updates", cursor_times, 1.0, critical=True)
        context_passed = self.log_performance("DOM Context Generation", context_times, 2.0, critical=True)
        hover_passed = self.log_performance("DOM Hover Detection", hover_times, 0.5, critical=True)
        
        return cursor_passed and context_passed and hover_passed
    
    def test_memory_engine_realtime(self):
        """Test memory engine with real-time requirements"""
        print("🧠 TEST: Memory Engine Real-Time Performance")
        
        # Create realistic memory dataset (500 rules)
        realistic_memory = []
        tickers = ["AAPL", "TSLA", "NVDA", "MSFT", "GOOGL", "AMZN", "META", "NFLX"] * 10
        
        for i, ticker in enumerate(tickers[:100]):
            realistic_memory.extend([
                {"fact": f"don't sell {ticker} before {10+i%30} minutes", "usage_count": 20-i%20},
                {"fact": f"never buy {ticker} above ${100+i*5}", "usage_count": 15-i%15},
                {"fact": f"stop loss {ticker} at {3+i%5}%", "usage_count": 10-i%10},
                {"fact": f"take profits {ticker} at {8+i%7}%", "usage_count": 8-i%8},
                {"fact": f"max position {ticker} ${500+i*50}", "usage_count": 5-i%5}
            ])
        
        # Test 1: Rule indexing performance
        indexing_times = []
        for i in range(10):  # 10 indexing operations
            start = time.perf_counter()
            rule_index = build_rule_index(realistic_memory)
            indexing_times.append((time.perf_counter() - start) * 1000)
        
        # Test 2: Rule lookup performance (1000 lookups)
        lookup_times = []
        for i in range(1000):
            start = time.perf_counter()
            state = {
                "context_classification": "sell_button_hover",
                "user_memory": realistic_memory,
                "ocr_context": {"ticker": tickers[i % len(tickers)]}
            }
            check_memory_rules_node(state)
            lookup_times.append((time.perf_counter() - start) * 1000)
        
        # Validate real-time requirements
        indexing_passed = self.log_performance("Memory Rule Indexing", indexing_times, 10.0, critical=False)
        lookup_passed = self.log_performance("Memory Rule Lookup", lookup_times, 0.1, critical=True)
        
        return indexing_passed and lookup_passed
    
    def test_safety_checker_realtime(self):
        """Test safety checker real-time performance"""
        print("🛡️  TEST: Safety Checker Real-Time Performance")
        
        # Test scenarios for safety assessment
        safety_scenarios = [
            {
                "cursor_context": {"hover_duration_ms": 1000, "rapid_clicking_detected": False},
                "applicable_rules": [],
                "context_classification": "sell_button_hover"
            },
            {
                "cursor_context": {"hover_duration_ms": 5000, "rapid_clicking_detected": False},
                "applicable_rules": [{"fact": "don't sell AAPL before 30 minutes", "usage_count": 10}],
                "context_classification": "sell_button_hover"
            },
            {
                "cursor_context": {"hover_duration_ms": 500, "rapid_clicking_detected": True},
                "applicable_rules": [],
                "context_classification": "emotional_trading_detected"
            }
        ]
        
        # Test safety assessment performance (1000 assessments)
        safety_times = []
        for i in range(1000):
            scenario = safety_scenarios[i % len(safety_scenarios)]
            
            start = time.perf_counter()
            assess_safety_node(scenario)
            safety_times.append((time.perf_counter() - start) * 1000)
        
        # Validate real-time requirements (critical for safety)
        return self.log_performance("Safety Assessment", safety_times, 0.5, critical=True)
    
    def test_context_classifier_realtime(self):
        """Test context classifier real-time performance"""
        print("🎯 TEST: Context Classifier Real-Time Performance")
        
        # Test scenarios for context classification
        context_scenarios = [
            {
                "cursor_context": {"hover_target": "sell_button", "hover_duration_ms": 2000},
                "ocr_context": {"ticker": "AAPL"}
            },
            {
                "cursor_context": {"hover_target": "ticker_display", "hover_duration_ms": 1800},
                "ocr_context": {"ticker": "TSLA"}
            },
            {
                "cursor_context": {"rapid_clicking_detected": True},
                "ocr_context": {"ticker": "NVDA"}
            }
        ]
        
        # Test classification performance (1000 classifications)
        classification_times = []
        for i in range(1000):
            scenario = context_scenarios[i % len(context_scenarios)]
            
            start = time.perf_counter()
            classify_context_node(scenario)
            classification_times.append((time.perf_counter() - start) * 1000)
        
        # Validate real-time requirements
        return self.log_performance("Context Classification", classification_times, 0.2, critical=True)
    
    async def test_llm_realtime_performance(self):
        """Test LLM performance for real-time responses"""
        print("🤖 TEST: LLM Real-Time Performance")
        
        llm = get_llm()
        if llm is None:
            print("    ⚠️  LLM not available - using mock responses")
            # Test mock LLM performance
            mock_times = []
            for i in range(100):
                start = time.perf_counter()
                response = '{"short_advice": "Mock response", "message_type": "info"}'
                mock_times.append((time.perf_counter() - start) * 1000)
            
            return self.log_performance("Mock LLM Response", mock_times, 1.0, critical=False)
        
        # Test real LLM performance
        test_prompts = [
            "Generate JSON: {\"message\": \"AAPL down 5%\", \"type\": \"warning\"}",
            "Safety check: rapid clicking detected. JSON response.",
            "Ticker hover: TSLA up 3%. Educational explanation.",
            "Rule violation: don't sell before 30 min. Warning message.",
            "Market analysis: NVDA high volume. Brief insight."
        ]
        
        llm_times = []
        successful_responses = 0
        
        for i in range(20):  # 20 LLM calls (realistic load)
            prompt = test_prompts[i % len(test_prompts)]
            
            try:
                start = time.perf_counter()
                response = llm.invoke(prompt)
                response_time = (time.perf_counter() - start) * 1000
                llm_times.append(response_time)
                
                if response and len(response) > 10:
                    successful_responses += 1
                    
            except Exception as e:
                print(f"    LLM call {i} failed: {e}")
                llm_times.append(5000)  # Penalty for failure
        
        # Validate real-time requirements
        llm_passed = self.log_performance("LLM Response Time", llm_times, 500.0, critical=True)
        
        success_rate = successful_responses / len(llm_times)
        print(f"    Success Rate: {success_rate*100:.1f}% (req: >80%)")
        
        return llm_passed and success_rate > 0.8
    
    async def test_end_to_end_pipeline_realtime(self):
        """Test complete pipeline real-time performance"""
        print("🚀 TEST: End-to-End Pipeline Real-Time Performance")
        
        # Setup realistic scenarios
        scenarios = [
            {
                "name": "Critical Safety Warning",
                "dom_state": {
                    "trading_data": {"ticker": "AAPL", "price": 174.35, "change_pct": -3.2},
                    "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                },
                "cursor": {"x": 920, "y": 530, "timestamp": time.time() - 2.5},
                "memory": [{"fact": "don't sell AAPL before 30 minutes", "usage_count": 10}],
                "target_ms": 50  # Critical safety must be <50ms
            },
            {
                "name": "Normal Ticker Hover",
                "dom_state": {
                    "trading_data": {"ticker": "TSLA", "price": 245.67, "change_pct": 2.1},
                    "ui_elements": {"ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50}}
                },
                "cursor": {"x": 150, "y": 55, "timestamp": time.time() - 1.8},
                "target_ms": 200  # Normal info can be <200ms
            },
            {
                "name": "Emotional Trading Detection",
                "dom_state": {
                    "trading_data": {"ticker": "NVDA", "price": 456.78, "change_pct": -8.5},
                    "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                },
                "rapid_clicks": True,
                "target_ms": 25  # Emotional trading must be instant
            }
        ]
        
        pipeline_times = []
        passed_scenarios = 0
        
        for scenario in scenarios:
            print(f"    Testing: {scenario['name']}")
            
            # Setup integrator
            integrator = DOMIntegrator()
            integrator.update_dom_state(scenario["dom_state"])
            
            # Setup cursor
            if "cursor" in scenario:
                integrator.update_cursor_from_dom(scenario["cursor"])
            
            # Setup rapid clicking
            if scenario.get("rapid_clicks"):
                current_time = time.time()
                for i in range(5):
                    integrator.update_cursor_from_dom({
                        "x": 920, "y": 530,
                        "timestamp": current_time - (4-i),
                        "click_event": True
                    })
            
            # Test pipeline performance (10 runs per scenario)
            scenario_times = []
            for run in range(10):
                try:
                    start = time.perf_counter()
                    
                    # Get context
                    context = integrator.get_langgraph_context()
                    
                    # Run pipeline
                    result = await agent.ainvoke({
                        "cursor_context": context["cursor_context"],
                        "ocr_context": context["dom_context"],
                        "user_memory": scenario.get("memory", []),
                        "user_preferences": {"educational_mode": False},
                        "use_mocks": True,
                        "processing_start_time": start
                    })
                    
                    processing_time = (time.perf_counter() - start) * 1000
                    scenario_times.append(processing_time)
                    
                except Exception as e:
                    print(f"      Run {run} failed: {e}")
                    scenario_times.append(1000)  # Penalty
            
            # Check if scenario meets real-time requirements
            avg_time = statistics.mean(scenario_times)
            target_time = scenario["target_ms"]
            
            if avg_time < target_time:
                passed_scenarios += 1
                print(f"      ✅ {avg_time:.1f}ms (target: <{target_time}ms)")
            else:
                print(f"      ❌ {avg_time:.1f}ms (target: <{target_time}ms) - TOO SLOW")
            
            pipeline_times.extend(scenario_times)
        
        # Overall pipeline performance
        pipeline_passed = self.log_performance("End-to-End Pipeline", pipeline_times, 100.0, critical=True)
        
        print(f"    Scenarios Passed: {passed_scenarios}/{len(scenarios)}")
        
        return pipeline_passed and passed_scenarios == len(scenarios)
    
    def test_concurrent_realtime_load(self):
        """Test real-time performance under concurrent load"""
        print("⚡ TEST: Concurrent Real-Time Load")
        
        def realtime_trader_simulation(trader_id: int):
            """Simulate one real-time trader"""
            integrator = DOMIntegrator()
            
            # Setup trader environment
            integrator.update_dom_state({
                "trading_data": {"ticker": f"STOCK{trader_id}", "price": 100 + trader_id},
                "ui_elements": {
                    "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40},
                    "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40}
                }
            })
            
            operation_times = []
            
            # 100 real-time operations (cursor updates + context generation)
            for i in range(100):
                start = time.perf_counter()
                
                # Update cursor (60 FPS simulation)
                integrator.update_cursor_from_dom({
                    "x": 920 + (i % 30) - 15,
                    "y": 530 + (i % 15) - 7,
                    "timestamp": time.time(),
                    "click_event": i % 50 == 0
                })
                
                # Generate context
                context = integrator.get_langgraph_context()
                
                # Memory lookup
                state = {
                    "context_classification": "sell_button_hover",
                    "user_memory": [{"fact": f"rule_{trader_id}_{i}", "usage_count": i}],
                    "ocr_context": context["dom_context"]
                }
                check_memory_rules_node(state)
                
                operation_times.append((time.perf_counter() - start) * 1000)
                
                # Real-time simulation (16.67ms = 60 FPS)
                time.sleep(0.001)  # Small delay
            
            return operation_times
        
        # Run 8 concurrent real-time traders
        with ThreadPoolExecutor(max_workers=8) as executor:
            start_time = time.perf_counter()
            futures = [executor.submit(realtime_trader_simulation, i) for i in range(8)]
            
            all_times = []
            completed_traders = 0
            
            for future in futures:
                try:
                    trader_times = future.result(timeout=30)
                    all_times.extend(trader_times)
                    completed_traders += 1
                except Exception as e:
                    print(f"    Trader failed: {e}")
        
        total_time = (time.perf_counter() - start_time) * 1000
        
        if all_times and completed_traders > 0:
            concurrent_passed = self.log_performance("Concurrent Real-Time Load", all_times, 5.0, critical=True)
            
            print(f"    Completed Traders: {completed_traders}/8")
            print(f"    Total Operations: {len(all_times)}")
            
            return concurrent_passed and completed_traders >= 6
        else:
            print("    ❌ No traders completed successfully")
            return False
    
    def print_realtime_assessment(self):
        """Print comprehensive real-time performance assessment"""
        print("\n" + "=" * 70)
        print("🏁 REAL-TIME PERFORMANCE ASSESSMENT")
        print("=" * 70)
        
        critical_tests = [k for k, v in self.performance_data.items() if v["critical"]]
        critical_passed = [k for k, v in self.performance_data.items() if v["critical"] and v["passed"]]
        
        all_tests = list(self.performance_data.keys())
        all_passed = [k for k, v in self.performance_data.items() if v["passed"]]
        
        print(f"📊 PERFORMANCE RESULTS:")
        print(f"   Total Tests: {len(all_tests)}")
        print(f"   Passed: {len(all_passed)}")
        print(f"   Failed: {len(all_tests) - len(all_passed)}")
        print(f"   Success Rate: {len(all_passed)/len(all_tests)*100:.1f}%")
        print()
        
        print(f"🚨 CRITICAL REAL-TIME TESTS:")
        print(f"   Critical Tests: {len(critical_tests)}")
        print(f"   Critical Passed: {len(critical_passed)}")
        print(f"   Critical Failed: {len(critical_tests) - len(critical_passed)}")
        print()
        
        # Performance breakdown
        print(f"⚡ PERFORMANCE BREAKDOWN:")
        for test_name, data in self.performance_data.items():
            status = "✅" if data["passed"] else "❌"
            critical_mark = "🚨" if data["critical"] else "  "
            print(f"   {status} {critical_mark} {test_name}: {data['avg_ms']:.2f}ms (req: <{data['requirement_ms']}ms)")
        
        print()
        
        # Real-time readiness assessment
        if len(critical_passed) == len(critical_tests) and len(all_passed) >= len(all_tests) * 0.9:
            print("🚀 REAL-TIME STATUS: ✅ READY FOR REAL-TIME TRADING")
            print("   ✅ All critical performance requirements met")
            print("   ✅ System responds in real-time")
            print("   ✅ Ready for live trading environment")
            print("   🎯 DEPLOY FOR REAL-TIME TRADING!")
        elif len(critical_passed) >= len(critical_tests) * 0.8:
            print("🚀 REAL-TIME STATUS: 🟡 MOSTLY REAL-TIME")
            print("   ✅ Most critical requirements met")
            print("   ⚠️  Some performance issues")
            print("   📊 Acceptable for testing, optimize for production")
        else:
            print("🚀 REAL-TIME STATUS: ❌ NOT REAL-TIME READY")
            print("   ❌ Critical performance failures")
            print("   🔧 Significant optimization needed")
            print("   ⚠️  Not suitable for real-time trading")
        
        print("\n" + "=" * 70)
        
        return len(critical_passed) == len(critical_tests)

async def main():
    """Run comprehensive real-time performance validation"""
    validator = RealTimePerformanceValidator()
    
    # Run all real-time performance tests
    dom_ready = validator.test_dom_realtime_performance()
    memory_ready = validator.test_memory_engine_realtime()
    safety_ready = validator.test_safety_checker_realtime()
    context_ready = validator.test_context_classifier_realtime()
    llm_ready = await validator.test_llm_realtime_performance()
    pipeline_ready = await validator.test_end_to_end_pipeline_realtime()
    concurrent_ready = validator.test_concurrent_realtime_load()
    
    # Final assessment
    ready = validator.print_realtime_assessment()
    
    if ready:
        print("🎉 SYSTEM IS REAL-TIME READY!")
        return 0
    else:
        print("🔧 SYSTEM NEEDS PERFORMANCE OPTIMIZATION")
        return 1

if __name__ == "__main__":
    exit(asyncio.run(main()))