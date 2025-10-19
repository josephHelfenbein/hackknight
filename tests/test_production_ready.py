#!/usr/bin/env python3
"""
PRODUCTION-READY COMPREHENSIVE TESTS
Real-world trading scenarios with actual performance requirements
"""

import asyncio
import time
import json
import sys
import os
import threading
import requests
import statistics
from typing import Dict, Any, List
from concurrent.futures import ThreadPoolExecutor
import psutil
import gc

# Add paths
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from langgraph.data_integration import DOMIntegrator
from langgraph.graph import agent
from langgraph.user_preferences import PreferenceManager, apply_preset_configuration

class ProductionReadyTester:
    """
    PRODUCTION-READY SYSTEM VALIDATION
    Tests all real-world trading scenarios with strict performance requirements
    """
    
    def __init__(self):
        self.results = []
        self.integrator = DOMIntegrator()
        self.preference_manager = PreferenceManager()
        self.critical_failures = []
        self.performance_metrics = {}
        
        print("🔥 PRODUCTION-READY SYSTEM VALIDATION")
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
    
    # CRITICAL TEST 1: DOM Performance at 60 FPS
    def test_critical_dom_performance(self):
        """CRITICAL: DOM must handle 60 FPS cursor updates"""
        print("🚨 CRITICAL TEST: DOM 60 FPS Performance")
        
        # Setup realistic trading UI
        dom_data = {
            "trading_data": {
                "ticker": "AAPL", "price": 174.35, "change_pct": -2.3,
                "volume": 52000000, "rsi": 45.2, "platform": "tradingview"
            },
            "ui_elements": {
                "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40, "confidence": 0.95},
                "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40, "confidence": 0.95},
                "ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50, "confidence": 0.90}
            }
        }
        
        self.integrator.update_dom_state(ocr_data)
        
        # Test 60 FPS cursor updates (16.67ms per frame)
        cursor_times = []
        for i in range(300):  # 5 seconds at 60 FPS
            start = time.time()
            self.integrator.update_cursor_from_dom({
                "x": 920 + (i % 50), "y": 530 + (i % 20),
                "timestamp": time.time(),
                "click_event": i % 60 == 0  # 1 click per second
            })
            cursor_times.append((time.time() - start) * 1000)
        
        # Performance analysis
        avg_time = statistics.mean(cursor_times)
        max_time = max(cursor_times)
        p95_time = statistics.quantiles(cursor_times, n=20)[18]
        
        # CRITICAL REQUIREMENTS for 60 FPS
        avg_passed = avg_time < 1.0      # <1ms average
        p95_passed = p95_time < 2.0      # <2ms 95th percentile
        max_passed = max_time < 5.0      # <5ms maximum
        
        passed = avg_passed and p95_passed and max_passed
        
        self.log_result("CRITICAL: DOM 60 FPS Performance", passed, avg_time, {
            "avg_ms": f"{avg_time:.3f} (req: <1ms)",
            "p95_ms": f"{p95_time:.3f} (req: <2ms)",
            "max_ms": f"{max_time:.3f} (req: <5ms)",
            "fps_capability": f"{1000/max(avg_time, 0.1):.0f} FPS",
            "requirement": "Must sustain 60 FPS cursor tracking"
        }, critical=True)
    
    # CRITICAL TEST 2: Safety Warning Response Time
    async def test_critical_safety_response(self):
        """CRITICAL: Safety warnings must be <100ms"""
        print("🚨 CRITICAL TEST: Safety Warning Response Time")
        
        # Setup dangerous scenario: sell button hover with rule violation
        self.integrator.update_ocr_elements({
            "ocr_data": {"ticker": "AAPL", "price": 174.35, "change_pct": -3.2},
            "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
        })
        
        # Simulate intentional hover (2.5 seconds)
        self.integrator.update_cursor_from_dom({
            "x": 920, "y": 530, "timestamp": time.time() - 2.5
        })
        
        # Test safety warning generation (20 iterations for reliability)
        safety_times = []
        for i in range(20):
            start_time = time.time()
            
            try:
                result = await agent.ainvoke({
                    "cursor_context": self.integrator.get_langgraph_context()["cursor_context"],
                    "ocr_context": self.integrator.get_langgraph_context()["ocr_context"],
                    "user_memory": [
                        {"fact": "don't sell AAPL before 30 minutes", "usage_count": 10},
                        {"fact": "stop loss at 5%", "usage_count": 8}
                    ],
                    "user_preferences": {"educational_mode": False},
                    "use_mocks": True,
                    "processing_start_time": start_time
                })
                
                processing_time = (time.time() - start_time) * 1000
                safety_times.append(processing_time)
                
                # Verify it's actually a safety warning
                message = result.get("message_content", {})
                if message.get("message_type") not in ["rule_violation", "warning", "critical_warning"]:
                    print(f"    ⚠️ Iteration {i}: Not a safety warning: {message.get('message_type')}")
                
            except Exception as e:
                print(f"    ❌ Iteration {i} failed: {e}")
                safety_times.append(1000)  # Penalty for failure
        
        # CRITICAL REQUIREMENTS for safety warnings
        avg_time = statistics.mean(safety_times)
        max_time = max(safety_times)
        p95_time = statistics.quantiles(safety_times, n=20)[18]
        
        avg_passed = avg_time < 100      # <100ms average
        p95_passed = p95_time < 150      # <150ms 95th percentile
        max_passed = max_time < 200      # <200ms maximum
        
        passed = avg_passed and p95_passed and max_passed
        
        self.log_result("CRITICAL: Safety Warning Response", passed, avg_time, {
            "avg_ms": f"{avg_time:.1f} (req: <100ms)",
            "p95_ms": f"{p95_time:.1f} (req: <150ms)",
            "max_ms": f"{max_time:.1f} (req: <200ms)",
            "iterations": len(safety_times),
            "requirement": "Safety warnings must be instant"
        }, critical=True)
    
    # CRITICAL TEST 3: Memory Leak Detection
    def test_critical_memory_stability(self):
        """CRITICAL: No memory leaks during extended trading session"""
        print("🚨 CRITICAL TEST: Memory Leak Detection")
        
        baseline_memory = psutil.Process().memory_info().rss / 1024 / 1024
        memory_samples = [baseline_memory]
        
        # Simulate 4-hour trading session (realistic day trading)
        print("    Simulating 4-hour trading session...")
        
        for hour in range(4):
            print(f"    Hour {hour + 1}/4...")
            
            # Each hour: 3600 cursor updates + 240 OCR updates + 60 context generations
            for minute in range(60):
                # 60 cursor updates per minute
                for second in range(60):
                    self.integrator.update_cursor_from_dom({
                        "x": 920 + (second % 30), "y": 530 + (second % 10),
                        "timestamp": time.time(),
                        "click_event": second % 15 == 0
                    })
                
                # 4 OCR updates per minute (15 FPS)
                for ocr_update in range(4):
                    self.integrator.update_ocr_elements({
                        "ocr_data": {
                            "ticker": ["AAPL", "TSLA", "NVDA", "MSFT"][minute % 4],
                            "price": 100 + minute + ocr_update,
                            "change_pct": (minute % 20) - 10
                        },
                        "ui_elements": {
                            "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}
                        }
                    })
                
                # 1 context generation per minute
                context = self.integrator.get_langgraph_context()
            
            # Sample memory every hour
            current_memory = psutil.Process().memory_info().rss / 1024 / 1024
            memory_samples.append(current_memory)
            print(f"      Memory: {current_memory:.1f}MB")
        
        # Force garbage collection
        gc.collect()
        final_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        # CRITICAL REQUIREMENTS for memory stability
        memory_increase = final_memory - baseline_memory
        
        # Calculate memory trend (should be flat or decreasing)
        if len(memory_samples) > 2:
            memory_trend = statistics.linear_regression(
                range(len(memory_samples)), memory_samples
            ).slope
        else:
            memory_trend = 0
        
        increase_passed = memory_increase < 200   # <200MB increase over 4 hours
        trend_passed = memory_trend < 5.0         # <5MB/hour trend
        
        passed = increase_passed and trend_passed
        
        self.log_result("CRITICAL: Memory Stability", passed, 0, {
            "baseline_mb": f"{baseline_memory:.1f}",
            "final_mb": f"{final_memory:.1f}",
            "increase_mb": f"{memory_increase:.1f} (req: <200MB)",
            "trend_mb_per_hour": f"{memory_trend:.2f} (req: <5MB/hr)",
            "operations": "14,400 cursor + 960 OCR + 240 context",
            "duration": "4 hours simulated"
        }, critical=True)
    
    # CRITICAL TEST 4: Concurrent User Load
    def test_critical_concurrent_load(self):
        """CRITICAL: Handle multiple concurrent trading sessions"""
        print("🚨 CRITICAL TEST: Concurrent User Load")
        
        def simulate_active_trader_session():
            """Simulate one active trader for 2 minutes"""
            integrator = DOMIntegrator()
            session_times = []
            
            # Setup trader's environment
            integrator.update_ocr_elements({
                "ocr_data": {"ticker": "AAPL", "price": 174.35},
                "ui_elements": {
                    "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40},
                    "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40}
                }
            })
            
            # 2 minutes of active trading (120 operations)
            for i in range(120):
                start = time.time()
                
                # Realistic cursor movement with occasional hovers
                integrator.update_cursor_from_dom({
                    "x": 920 + (i % 40) - 20,  # Natural movement
                    "y": 530 + (i % 20) - 10,
                    "timestamp": time.time(),
                    "click_event": i % 30 == 0  # Click every 30 seconds
                })
                
                # Generate context (what LangGraph processes)
                context = integrator.get_langgraph_context()
                
                operation_time = (time.time() - start) * 1000
                session_times.append(operation_time)
                
                time.sleep(0.5)  # 2 operations per second (realistic)
            
            return session_times
        
        # Run 8 concurrent active traders (realistic server load)
        print("    Running 8 concurrent active traders...")
        
        with ThreadPoolExecutor(max_workers=8) as executor:
            start_time = time.time()
            futures = [executor.submit(simulate_active_trader_session) for _ in range(8)]
            
            all_times = []
            completed_sessions = 0
            
            for future in futures:
                try:
                    session_times = future.result(timeout=180)  # 3 minute timeout
                    all_times.extend(session_times)
                    completed_sessions += 1
                except Exception as e:
                    print(f"    Session failed: {e}")
        
        total_time = (time.time() - start_time) * 1000
        
        if all_times and completed_sessions > 0:
            avg_response = statistics.mean(all_times)
            max_response = max(all_times)
            p95_response = statistics.quantiles(all_times, n=20)[18]
            
            # CRITICAL REQUIREMENTS for concurrent load
            avg_passed = avg_response < 10.0      # <10ms average
            p95_passed = p95_response < 20.0      # <20ms 95th percentile
            completion_passed = completed_sessions >= 7  # At least 7/8 sessions complete
            
            passed = avg_passed and p95_passed and completion_passed
            
            self.log_result("CRITICAL: Concurrent Load", passed, total_time, {
                "concurrent_traders": 8,
                "completed_sessions": f"{completed_sessions}/8",
                "total_operations": len(all_times),
                "avg_response_ms": f"{avg_response:.2f} (req: <10ms)",
                "p95_response_ms": f"{p95_response:.2f} (req: <20ms)",
                "max_response_ms": f"{max_response:.2f}",
                "requirement": "Handle 8 concurrent traders"
            }, critical=True)
        else:
            self.log_result("CRITICAL: Concurrent Load", False, total_time, {
                "error": "No sessions completed successfully"
            }, critical=True)
    
    # CRITICAL TEST 5: End-to-End Trading Scenarios
    async def test_critical_trading_scenarios(self):
        """CRITICAL: All real-world trading scenarios must work"""
        print("🚨 CRITICAL TEST: Real Trading Scenarios")
        
        scenarios = [
            {
                "name": "Sell Button + Rule Violation",
                "setup": {
                    "ocr": {"ticker": "AAPL", "price": 174.35, "change_pct": -3.2},
                    "cursor": {"x": 920, "y": 530, "hover_duration": 2.5},
                    "memory": [{"fact": "don't sell AAPL before 30 minutes", "usage_count": 10}],
                    "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                },
                "expected": {
                    "context_type": "sell_button_hover",
                    "message_type": "rule_violation",
                    "show_overlay": True,
                    "max_time_ms": 100
                }
            },
            {
                "name": "Ticker Hover + Educational Mode",
                "setup": {
                    "ocr": {"ticker": "TSLA", "price": 245.67, "change_pct": 5.2},
                    "cursor": {"x": 150, "y": 55, "hover_duration": 1.8},
                    "preferences": {"educational_mode": True, "sentiment_enabled": True},
                    "ui_elements": {"ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50}}
                },
                "expected": {
                    "context_type": "ticker_hover",
                    "message_type": "educational",
                    "show_overlay": True,
                    "max_time_ms": 300
                }
            },
            {
                "name": "Rapid Clicking + Emotional Trading",
                "setup": {
                    "ocr": {"ticker": "NVDA", "price": 456.78, "change_pct": -8.5},
                    "rapid_clicking": True,
                    "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                },
                "expected": {
                    "context_type": "emotional_trading_detected",
                    "message_type": "critical_warning",
                    "show_overlay": True,
                    "max_time_ms": 50
                }
            },
            {
                "name": "Buy Button + Risk Limits",
                "setup": {
                    "ocr": {"ticker": "MSFT", "price": 420.15, "change_pct": 2.1},
                    "cursor": {"x": 820, "y": 540, "hover_duration": 2.0},
                    "memory": [{"fact": "max $1000 per trade", "usage_count": 5}],
                    "ui_elements": {"buy_button": {"x": 800, "y": 520, "w": 80, "h": 40}}
                },
                "expected": {
                    "context_type": "buy_button_hover",
                    "message_type": "guidance",
                    "show_overlay": True,
                    "max_time_ms": 200
                }
            }
        ]
        
        passed_scenarios = 0
        
        for scenario in scenarios:
            print(f"    Testing: {scenario['name']}")
            
            # Setup scenario
            setup = scenario["setup"]
            
            # Setup OCR
            self.integrator.update_ocr_elements({
                "ocr_data": setup["ocr"],
                "ui_elements": setup.get("ui_elements", {})
            })
            
            # Setup cursor
            if "cursor" in setup:
                cursor_data = setup["cursor"]
                hover_start = time.time() - cursor_data.get("hover_duration", 0)
                self.integrator.update_cursor_from_dom({
                    "x": cursor_data["x"],
                    "y": cursor_data["y"],
                    "timestamp": hover_start
                })
            
            # Setup rapid clicking
            if setup.get("rapid_clicking"):
                current_time = time.time()
                for i in range(5):
                    self.integrator.update_cursor_from_dom({
                        "x": 920, "y": 530,
                        "timestamp": current_time - (4-i),
                        "click_event": True
                    })
            
            try:
                start_time = time.time()
                
                # Run LangGraph
                result = await agent.ainvoke({
                    "cursor_context": self.integrator.get_langgraph_context()["cursor_context"],
                    "ocr_context": self.integrator.get_langgraph_context()["ocr_context"],
                    "user_memory": setup.get("memory", []),
                    "user_preferences": setup.get("preferences", {}),
                    "use_mocks": True,
                    "processing_start_time": start_time
                })
                
                processing_time = (time.time() - start_time) * 1000
                
                # Validate results
                expected = scenario["expected"]
                actual_context = result.get("context_classification", "")
                actual_message = result.get("message_content", {})
                
                # Check all requirements
                context_ok = actual_context == expected.get("context_type", "")
                message_type_ok = actual_message.get("message_type") == expected.get("message_type", "")
                overlay_ok = actual_message.get("show_overlay") == expected.get("show_overlay", True)
                timing_ok = processing_time < expected.get("max_time_ms", 1000)
                
                scenario_passed = context_ok and message_type_ok and overlay_ok and timing_ok
                
                if scenario_passed:
                    passed_scenarios += 1
                    print(f"      ✅ {processing_time:.1f}ms")
                else:
                    issues = []
                    if not context_ok:
                        issues.append(f"context: got {actual_context}, expected {expected.get('context_type')}")
                    if not message_type_ok:
                        issues.append(f"message_type: got {actual_message.get('message_type')}, expected {expected.get('message_type')}")
                    if not overlay_ok:
                        issues.append(f"overlay: got {actual_message.get('show_overlay')}, expected {expected.get('show_overlay')}")
                    if not timing_ok:
                        issues.append(f"timing: {processing_time:.1f}ms > {expected.get('max_time_ms')}ms")
                    print(f"      ❌ {'; '.join(issues)}")
                
            except Exception as e:
                print(f"      ❌ Exception: {e}")
        
        passed = passed_scenarios == len(scenarios)
        
        self.log_result("CRITICAL: Trading Scenarios", passed, 0, {
            "passed_scenarios": f"{passed_scenarios}/{len(scenarios)}",
            "scenarios": [s["name"] for s in scenarios],
            "requirement": "All trading scenarios must work perfectly"
        }, critical=True)
    
    def print_production_assessment(self):
        """Final production readiness assessment"""
        print("\n" + "=" * 80)
        print("🏁 PRODUCTION READINESS ASSESSMENT")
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
        
        # Final verdict
        if critical_passed == len(critical_tests) and passed_tests >= total_tests * 0.9:
            print("🎯 PRODUCTION STATUS: ✅ READY FOR PRODUCTION")
            print("   All critical tests passed")
            print("   System meets all performance requirements")
            print("   Ready for real trading workloads")
        elif critical_passed == len(critical_tests):
            print("⚠️  PRODUCTION STATUS: 🟡 MOSTLY READY")
            print("   Critical tests passed but minor issues detected")
            print("   Safe for production with monitoring")
        else:
            print("❌ PRODUCTION STATUS: 🔴 NOT READY")
            print("   Critical performance issues detected")
            print("   Must fix critical failures before production")
        
        print("\n" + "=" * 80)

async def main():
    """Run comprehensive production-ready tests"""
    print("🔥 PRODUCTION-READY SYSTEM VALIDATION")
    print("COMPREHENSIVE TESTING WITH REAL PERFORMANCE REQUIREMENTS")
    print("=" * 80)
    
    tester = ProductionReadyTester()
    
    # Run all critical tests
    tester.test_critical_dom_performance()
    await tester.test_critical_safety_response()
    tester.test_critical_memory_stability()
    tester.test_critical_concurrent_load()
    await tester.test_critical_trading_scenarios()
    
    # Final assessment
    tester.print_production_assessment()

if __name__ == "__main__":
    asyncio.run(main())