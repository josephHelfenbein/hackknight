#!/usr/bin/env python3
"""
COMPREHENSIVE PRODUCTION VALIDATION SUITE
Real-world testing with actual performance requirements and failure detection
"""

import asyncio
import time
import json
import sys
import os
import threading
import statistics
from typing import Dict, Any, List
from concurrent.futures import ThreadPoolExecutor
import psutil
import gc

# Add paths
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from langgraph.data_integration import DOMIntegrator
from langgraph.graph import agent, get_llm
from langgraph.user_preferences import PreferenceManager, apply_preset_configuration
from langgraph.nodes.memory_engine import check_memory_rules_node, build_rule_index
from langgraph.nodes.safety_checker import assess_safety_node
from langgraph.nodes.context_classifier import classify_context_node
from langgraph.nodes.message_generator import generate_contextual_message_node

class ComprehensiveProductionValidator:
    """
    COMPREHENSIVE PRODUCTION VALIDATION
    Tests every critical component with real performance requirements
    """
    
    def __init__(self):
        self.results = []
        self.critical_failures = []
        self.performance_metrics = {}
        self.integrator = DOMIntegrator()
        self.preference_manager = PreferenceManager()
        
        print("🔥 COMPREHENSIVE PRODUCTION VALIDATION SUITE")
        print("=" * 80)
        print("Testing ALL critical components for production readiness")
        print("=" * 80)
    
    def log_result(self, test_name: str, passed: bool, timing_ms: float, 
                   details: Dict = None, critical: bool = False):
        """Log test result with production criteria"""
        status = "✅ PASS" if passed else "❌ FAIL"
        memory_mb = psutil.Process().memory_info().rss / 1024 / 1024
        
        result = {
            "test": test_name,
            "passed": passed,
            "timing_ms": timing_ms,
            "memory_mb": memory_mb,
            "critical": critical,
            "details": details or {}
        }
        
        self.results.append(result)
        
        if critical and not passed:
            self.critical_failures.append(test_name)
        
        print(f"{status} {test_name} - {timing_ms:.1f}ms - {memory_mb:.1f}MB")
        if critical:
            print(f"    🚨 CRITICAL TEST")
        
        if details:
            for key, value in details.items():
                print(f"    {key}: {value}")
        print()
    
    # TEST 1: LLM Connection and Performance
    def test_llm_connection_performance(self):
        """Test LLM connection and response time"""
        print("🧠 TEST: LLM Connection & Performance")
        
        llm = get_llm()
        
        if llm is None:
            self.log_result("LLM Connection", False, 0, {
                "error": "LLM not available - check Ollama service"
            }, critical=True)
            return
        
        # Test simple prompt response time
        test_prompts = [
            "Generate JSON: {\"message\": \"test\", \"type\": \"info\"}",
            "Analyze: AAPL down 5%. JSON response.",
            "Safety check: rapid clicking detected. JSON."
        ]
        
        response_times = []
        successful_responses = 0
        
        for i, prompt in enumerate(test_prompts):
            try:
                start = time.time()
                response = llm.invoke(prompt)
                response_time = (time.time() - start) * 1000
                response_times.append(response_time)
                
                # Check if response is valid
                if response and len(response) > 10:
                    successful_responses += 1
                
                print(f"    Prompt {i+1}: {response_time:.0f}ms")
                
            except Exception as e:
                print(f"    Prompt {i+1}: FAILED - {e}")
                response_times.append(5000)  # Penalty
        
        if response_times:
            avg_time = statistics.mean(response_times)
            max_time = max(response_times)
            
            # Production requirements: <2s average, <5s max, 80% success
            avg_passed = avg_time < 2000
            max_passed = max_time < 5000
            success_passed = successful_responses >= len(test_prompts) * 0.8
            
            passed = avg_passed and max_passed and success_passed
            
            self.log_result("LLM Performance", passed, avg_time, {
                "avg_response_ms": f"{avg_time:.0f} (req: <2000ms)",
                "max_response_ms": f"{max_time:.0f} (req: <5000ms)",
                "success_rate": f"{successful_responses}/{len(test_prompts)} (req: 80%)",
                "model": "qwen2.5:14b"
            }, critical=True)
        else:
            self.log_result("LLM Performance", False, 0, {
                "error": "No successful responses"
            }, critical=True)
    
    # TEST 2: Memory Engine Performance
    def test_memory_engine_performance(self):
        """Test memory engine indexing and lookup performance"""
        print("🧠 TEST: Memory Engine Performance")
        
        # Create realistic memory dataset
        memory_items = []
        for i in range(1000):  # 1000 rules (realistic for power user)
            memory_items.extend([
                {"fact": f"don't sell AAPL{i} before 30 minutes", "usage_count": 10-i%10},
                {"fact": f"never buy TSLA{i} above $300", "usage_count": 8-i%8},
                {"fact": f"stop loss at {5+i%5}%", "usage_count": 6-i%6},
                {"fact": f"max {1000+i*100} per trade", "usage_count": 4-i%4}
            ])
        
        # Test indexing performance
        start = time.time()
        rule_index = build_rule_index(memory_items)
        indexing_time = (time.time() - start) * 1000
        
        # Test lookup performance (100 lookups)
        lookup_times = []
        for i in range(100):
            start = time.time()
            
            # Simulate realistic state
            state = {
                "context_classification": "sell_button_hover",
                "user_memory": memory_items,
                "ocr_context": {"ticker": f"AAPL{i%10}"}
            }
            
            result = check_memory_rules_node(state)
            lookup_time = (time.time() - start) * 1000
            lookup_times.append(lookup_time)
        
        avg_lookup = statistics.mean(lookup_times)
        max_lookup = max(lookup_times)
        
        # Production requirements: <1ms indexing per 100 rules, <0.5ms lookup
        indexing_per_100 = indexing_time / (len(memory_items) / 100)
        
        indexing_passed = indexing_per_100 < 1.0
        lookup_passed = avg_lookup < 0.5
        max_lookup_passed = max_lookup < 2.0
        
        passed = indexing_passed and lookup_passed and max_lookup_passed
        
        self.log_result("Memory Engine Performance", passed, avg_lookup, {
            "total_rules": len(memory_items),
            "indexing_per_100_rules_ms": f"{indexing_per_100:.3f} (req: <1ms)",
            "avg_lookup_ms": f"{avg_lookup:.3f} (req: <0.5ms)",
            "max_lookup_ms": f"{max_lookup:.3f} (req: <2ms)",
            "categories_indexed": len(rule_index)
        }, critical=True)
    
    # TEST 3: DOM Integration Real-Time Performance
    def test_dom_integration_realtime(self):
        """Test DOM integration at realistic trading speeds"""
        print("🖱️  TEST: DOM Integration Real-Time Performance")
        
        integrator = DOMIntegrator()
        
        # Setup realistic trading UI
        ui_setup = {
            "trading_data": {
                "ticker": "AAPL", "price": 174.35, "change_pct": -2.3,
                "volume": 52000000, "platform": "tradingview"
            },
            "ui_elements": {
                "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40},
                "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40},
                "ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50}
            }
        }
        
        integrator.update_dom_state(ui_setup)
        
        # Test cursor update performance (simulate 60 FPS for 10 seconds)
        cursor_times = []
        context_times = []
        
        for frame in range(600):  # 10 seconds at 60 FPS
            # Cursor update
            start = time.time()
            integrator.update_cursor_from_dom({
                "x": 920 + (frame % 50) - 25,  # Natural movement
                "y": 530 + (frame % 20) - 10,
                "timestamp": time.time(),
                "click_event": frame % 180 == 0  # Click every 3 seconds
            })
            cursor_time = (time.time() - start) * 1000
            cursor_times.append(cursor_time)
            
            # Context generation (every 5th frame = 12 FPS)
            if frame % 5 == 0:
                start = time.time()
                context = integrator.get_langgraph_context()
                context_time = (time.time() - start) * 1000
                context_times.append(context_time)
        
        # Performance analysis
        avg_cursor = statistics.mean(cursor_times)
        max_cursor = max(cursor_times)
        p95_cursor = statistics.quantiles(cursor_times, n=20)[18]
        
        avg_context = statistics.mean(context_times)
        max_context = max(context_times)
        
        # Production requirements for 60 FPS
        cursor_avg_passed = avg_cursor < 1.0      # <1ms average
        cursor_p95_passed = p95_cursor < 2.0      # <2ms 95th percentile
        cursor_max_passed = max_cursor < 5.0      # <5ms maximum
        context_passed = avg_context < 5.0        # <5ms context generation
        
        passed = cursor_avg_passed and cursor_p95_passed and cursor_max_passed and context_passed
        
        self.log_result("DOM Real-Time Performance", passed, avg_cursor, {
            "cursor_avg_ms": f"{avg_cursor:.3f} (req: <1ms)",
            "cursor_p95_ms": f"{p95_cursor:.3f} (req: <2ms)",
            "cursor_max_ms": f"{max_cursor:.3f} (req: <5ms)",
            "context_avg_ms": f"{avg_context:.3f} (req: <5ms)",
            "fps_capability": f"{1000/max(avg_cursor, 0.1):.0f} FPS",
            "frames_tested": len(cursor_times)
        }, critical=True)
    
    # TEST 4: End-to-End Trading Scenarios
    async def test_end_to_end_scenarios(self):
        """Test complete trading scenarios with real timing requirements"""
        print("🎯 TEST: End-to-End Trading Scenarios")
        
        scenarios = [
            {
                "name": "Critical Rule Violation",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "AAPL", "price": 174.35, "change_pct": -3.2},
                        "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                    },
                    "cursor": {"x": 920, "y": 530, "timestamp": time.time() - 2.5},
                    "memory": [{"fact": "don't sell AAPL before 30 minutes", "usage_count": 10}]
                },
                "expected": {
                    "max_time_ms": 100,  # Critical safety must be <100ms
                    "message_type": "rule_violation",
                    "show_overlay": True
                }
            },
            {
                "name": "Emotional Trading Detection",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "NVDA", "price": 456.78, "change_pct": -8.5},
                        "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                    },
                    "rapid_clicks": True
                },
                "expected": {
                    "max_time_ms": 50,   # Emotional trading must be instant
                    "message_type": "critical_warning",
                    "show_overlay": True
                }
            },
            {
                "name": "Educational Mode Ticker Hover",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "TSLA", "price": 245.67, "change_pct": 5.2},
                        "ui_elements": {"ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50}}
                    },
                    "cursor": {"x": 150, "y": 55, "timestamp": time.time() - 1.8},
                    "preferences": {"educational_mode": True}
                },
                "expected": {
                    "max_time_ms": 300,  # Educational can be slower
                    "message_type": "educational",
                    "show_overlay": True
                }
            },
            {
                "name": "Normal Market Monitoring",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "SPY", "price": 445.23, "change_pct": 0.8},
                        "ui_elements": {"ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50}}
                    },
                    "cursor": {"x": 500, "y": 300, "timestamp": time.time()}  # No hover
                },
                "expected": {
                    "max_time_ms": 50,   # Should be very fast
                    "show_overlay": False  # No message needed
                }
            }
        ]
        
        passed_scenarios = 0
        scenario_results = []
        
        for scenario in scenarios:
            print(f"    Testing: {scenario['name']}")
            
            # Setup integrator
            integrator = DOMIntegrator()
            setup = scenario["setup"]
            
            # Setup DOM state
            if "dom_state" in setup:
                integrator.update_dom_state(setup["dom_state"])
            
            # Setup cursor
            if "cursor" in setup:
                cursor_data = setup["cursor"]
                integrator.update_cursor_from_dom(cursor_data)
            
            # Setup rapid clicking
            if setup.get("rapid_clicks"):
                current_time = time.time()
                for i in range(5):
                    integrator.update_cursor_from_dom({
                        "x": 920, "y": 530,
                        "timestamp": current_time - (4-i),
                        "click_event": True
                    })
            
            try:
                start_time = time.time()
                
                # Get context
                context = integrator.get_langgraph_context()
                
                # Run full LangGraph pipeline
                result = await agent.ainvoke({
                    "cursor_context": context["cursor_context"],
                    "ocr_context": context["dom_context"],
                    "user_memory": setup.get("memory", []),
                    "user_preferences": setup.get("preferences", {}),
                    "use_mocks": True,
                    "processing_start_time": start_time
                })
                
                processing_time = (time.time() - start_time) * 1000
                
                # Validate results
                expected = scenario["expected"]
                message = result.get("message_content", {})
                
                timing_ok = processing_time < expected["max_time_ms"]
                message_type_ok = message.get("message_type") == expected.get("message_type", "")
                overlay_ok = message.get("show_overlay", False) == expected.get("show_overlay", False)
                
                # Special case: no message scenarios
                if not expected.get("show_overlay", True):
                    scenario_passed = timing_ok and not message.get("show_overlay", False)
                else:
                    scenario_passed = timing_ok and message_type_ok and overlay_ok
                
                scenario_results.append({
                    "name": scenario["name"],
                    "passed": scenario_passed,
                    "time_ms": processing_time,
                    "expected_time": expected["max_time_ms"],
                    "message_type": message.get("message_type", "none")
                })
                
                if scenario_passed:
                    passed_scenarios += 1
                    print(f"      ✅ {processing_time:.1f}ms")
                else:
                    issues = []
                    if not timing_ok:
                        issues.append(f"timing: {processing_time:.1f}ms > {expected['max_time_ms']}ms")
                    if not message_type_ok and expected.get("message_type"):
                        issues.append(f"message_type: got {message.get('message_type')}, expected {expected.get('message_type')}")
                    if not overlay_ok:
                        issues.append(f"overlay: got {message.get('show_overlay')}, expected {expected.get('show_overlay')}")
                    print(f"      ❌ {'; '.join(issues)}")
                
            except Exception as e:
                print(f"      ❌ Exception: {e}")
                scenario_results.append({
                    "name": scenario["name"],
                    "passed": False,
                    "error": str(e)
                })
        
        passed = passed_scenarios == len(scenarios)
        avg_time = statistics.mean([r["time_ms"] for r in scenario_results if "time_ms" in r])
        
        self.log_result("End-to-End Scenarios", passed, avg_time, {
            "passed_scenarios": f"{passed_scenarios}/{len(scenarios)}",
            "scenario_details": scenario_results,
            "requirement": "All scenarios must work with correct timing"
        }, critical=True)
    
    # TEST 5: Concurrent Load Testing
    def test_concurrent_load(self):
        """Test system under concurrent load"""
        print("⚡ TEST: Concurrent Load Performance")
        
        def simulate_trader_session(trader_id: int):
            """Simulate one active trader session"""
            integrator = DOMIntegrator()
            session_times = []
            
            # Setup trader environment
            integrator.update_dom_state({
                "trading_data": {"ticker": f"STOCK{trader_id}", "price": 100 + trader_id},
                "ui_elements": {
                    "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40},
                    "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40}
                }
            })
            
            # 60 operations (1 minute of active trading)
            for i in range(60):
                start = time.time()
                
                # Update cursor
                integrator.update_cursor_from_dom({
                    "x": 920 + (i % 40) - 20,
                    "y": 530 + (i % 20) - 10,
                    "timestamp": time.time(),
                    "click_event": i % 20 == 0
                })
                
                # Get context
                context = integrator.get_langgraph_context()
                
                operation_time = (time.time() - start) * 1000
                session_times.append(operation_time)
                
                time.sleep(0.5)  # 2 operations per second
            
            return session_times
        
        # Run 6 concurrent traders
        print("    Running 6 concurrent traders...")
        
        with ThreadPoolExecutor(max_workers=6) as executor:
            start_time = time.time()
            futures = [executor.submit(simulate_trader_session, i) for i in range(6)]
            
            all_times = []
            completed_sessions = 0
            
            for future in futures:
                try:
                    session_times = future.result(timeout=120)  # 2 minute timeout
                    all_times.extend(session_times)
                    completed_sessions += 1
                except Exception as e:
                    print(f"    Session failed: {e}")
        
        total_time = (time.time() - start_time) * 1000
        
        if all_times and completed_sessions > 0:
            avg_response = statistics.mean(all_times)
            max_response = max(all_times)
            p95_response = statistics.quantiles(all_times, n=20)[18]
            
            # Production requirements
            avg_passed = avg_response < 10.0      # <10ms average
            p95_passed = p95_response < 25.0      # <25ms 95th percentile
            completion_passed = completed_sessions >= 5  # At least 5/6 complete
            
            passed = avg_passed and p95_passed and completion_passed
            
            self.log_result("Concurrent Load", passed, total_time, {
                "concurrent_traders": 6,
                "completed_sessions": f"{completed_sessions}/6",
                "total_operations": len(all_times),
                "avg_response_ms": f"{avg_response:.2f} (req: <10ms)",
                "p95_response_ms": f"{p95_response:.2f} (req: <25ms)",
                "max_response_ms": f"{max_response:.2f}",
                "requirement": "Handle 6 concurrent active traders"
            }, critical=True)
        else:
            self.log_result("Concurrent Load", False, total_time, {
                "error": "No sessions completed successfully"
            }, critical=True)
    
    # TEST 6: Memory Stability Over Time
    def test_memory_stability(self):
        """Test memory stability during extended operation"""
        print("💾 TEST: Memory Stability Over Time")
        
        baseline_memory = psutil.Process().memory_info().rss / 1024 / 1024
        memory_samples = [baseline_memory]
        
        print("    Simulating 2-hour trading session...")
        
        integrator = DOMIntegrator()
        
        # Simulate 2 hours of trading (compressed to ~30 seconds)
        for minute in range(120):  # 2 hours
            # 10 cursor updates per minute (compressed)
            for update in range(10):
                integrator.update_cursor_from_dom({
                    "x": 920 + (update % 30) - 15,
                    "y": 530 + (update % 15) - 7,
                    "timestamp": time.time(),
                    "click_event": update % 25 == 0
                })
            
            # 2 DOM updates per minute
            for dom_update in range(2):
                integrator.update_dom_state({
                    "trading_data": {
                        "ticker": ["AAPL", "TSLA", "NVDA", "MSFT"][minute % 4],
                        "price": 100 + minute + dom_update,
                        "change_pct": (minute % 20) - 10
                    },
                    "ui_elements": {
                        "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}
                    }
                })
            
            # Sample memory every 30 minutes
            if minute % 30 == 0:
                current_memory = psutil.Process().memory_info().rss / 1024 / 1024
                memory_samples.append(current_memory)
                print(f"      {minute//30 * 30} min: {current_memory:.1f}MB")
        
        # Force garbage collection
        gc.collect()
        final_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        # Calculate memory metrics
        memory_increase = final_memory - baseline_memory
        
        if len(memory_samples) > 2:
            memory_trend = statistics.linear_regression(
                range(len(memory_samples)), memory_samples
            ).slope
        else:
            memory_trend = 0
        
        # Production requirements
        increase_passed = memory_increase < 100    # <100MB increase over 2 hours
        trend_passed = memory_trend < 2.0          # <2MB/30min trend
        
        passed = increase_passed and trend_passed
        
        self.log_result("Memory Stability", passed, 0, {
            "baseline_mb": f"{baseline_memory:.1f}",
            "final_mb": f"{final_memory:.1f}",
            "increase_mb": f"{memory_increase:.1f} (req: <100MB)",
            "trend_mb_per_30min": f"{memory_trend:.2f} (req: <2MB/30min)",
            "operations": "1,200 cursor + 240 DOM updates",
            "duration": "2 hours simulated"
        }, critical=True)
    
    def print_final_assessment(self):
        """Print comprehensive production readiness assessment"""
        print("\n" + "=" * 80)
        print("🏁 COMPREHENSIVE PRODUCTION ASSESSMENT")
        print("=" * 80)
        
        total_tests = len(self.results)
        passed_tests = sum(1 for r in self.results if r["passed"])
        critical_tests = [r for r in self.results if r["critical"]]
        critical_passed = sum(1 for r in critical_tests if r["passed"])
        
        print(f"📊 OVERALL RESULTS:")
        print(f"   Total Tests: {total_tests}")
        print(f"   Passed: {passed_tests}")
        print(f"   Failed: {total_tests - passed_tests}")
        print(f"   Success Rate: {passed_tests/total_tests*100:.1f}%")
        print()
        
        print(f"🚨 CRITICAL TESTS:")
        print(f"   Critical Tests: {len(critical_tests)}")
        print(f"   Critical Passed: {critical_passed}")
        print(f"   Critical Failed: {len(critical_tests) - critical_passed}")
        print()
        
        # Performance summary
        timing_results = [r for r in self.results if r["timing_ms"] > 0]
        if timing_results:
            avg_timing = statistics.mean([r["timing_ms"] for r in timing_results])
            max_timing = max([r["timing_ms"] for r in timing_results])
            
            print(f"⚡ PERFORMANCE SUMMARY:")
            print(f"   Average Processing: {avg_timing:.1f}ms")
            print(f"   Peak Processing: {max_timing:.1f}ms")
            print()
        
        # Memory summary
        memory_results = [r["memory_mb"] for r in self.results]
        if memory_results:
            max_memory = max(memory_results)
            min_memory = min(memory_results)
            
            print(f"💾 MEMORY SUMMARY:")
            print(f"   Peak Memory: {max_memory:.1f}MB")
            print(f"   Memory Range: {min_memory:.1f}MB - {max_memory:.1f}MB")
            print()
        
        # Critical failures
        if self.critical_failures:
            print(f"🚨 CRITICAL FAILURES:")
            for failure in self.critical_failures:
                print(f"   ❌ {failure}")
            print()
        
        # Component-specific assessment
        print(f"🔧 COMPONENT ASSESSMENT:")
        components = {
            "LLM": any("LLM" in r["test"] for r in self.results if r["passed"]),
            "Memory Engine": any("Memory Engine" in r["test"] for r in self.results if r["passed"]),
            "DOM Integration": any("DOM" in r["test"] for r in self.results if r["passed"]),
            "End-to-End": any("End-to-End" in r["test"] for r in self.results if r["passed"]),
            "Concurrent Load": any("Concurrent" in r["test"] for r in self.results if r["passed"]),
            "Memory Stability": any("Memory Stability" in r["test"] for r in self.results if r["passed"])
        }
        
        for component, status in components.items():
            status_icon = "✅" if status else "❌"
            print(f"   {status_icon} {component}")
        print()
        
        # Final production verdict
        if critical_passed == len(critical_tests) and passed_tests >= total_tests * 0.95:
            print("🎯 PRODUCTION STATUS: ✅ READY FOR PRODUCTION")
            print("   ✅ All critical tests passed")
            print("   ✅ System meets all performance requirements")
            print("   ✅ Ready for real trading workloads")
            print("   ✅ All components functioning correctly")
        elif critical_passed == len(critical_tests):
            print("⚠️  PRODUCTION STATUS: 🟡 MOSTLY READY")
            print("   ✅ Critical tests passed")
            print("   ⚠️  Minor issues detected in non-critical areas")
            print("   🟡 Safe for production with monitoring")
        else:
            print("❌ PRODUCTION STATUS: 🔴 NOT READY FOR PRODUCTION")
            print("   ❌ Critical performance issues detected")
            print("   🚨 Must fix critical failures before production")
            print("   🔧 Review failed components above")
        
        print("\n" + "=" * 80)

async def main():
    """Run comprehensive production validation"""
    validator = ComprehensiveProductionValidator()
    
    # Run all tests
    validator.test_llm_connection_performance()
    validator.test_memory_engine_performance()
    validator.test_dom_integration_realtime()
    await validator.test_end_to_end_scenarios()
    validator.test_concurrent_load()
    validator.test_memory_stability()
    
    # Final assessment
    validator.print_final_assessment()

if __name__ == "__main__":
    asyncio.run(main())