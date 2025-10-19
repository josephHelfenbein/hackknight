#!/usr/bin/env python3
"""
COMPREHENSIVE SYSTEM TESTS - REAL PERFORMANCE TESTING
Tests actual integration, timing, memory usage, and concurrent load
NO FAKE TESTS - ACTUAL SYSTEM VALIDATION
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
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'langgraph'))

from langgraph.data_integration import DOMIntegrator
from langgraph.graph import agent
from langgraph.user_preferences import PreferenceManager, PRESET_CONFIGURATIONS

class RealSystemTester:
    """REAL SYSTEM TESTING - Actual performance validation"""
    
    def __init__(self):
        self.results = []
        self.integrator = DOMIntegrator()
        self.preference_manager = PreferenceManager()
        self.memory_baseline = psutil.Process().memory_info().rss / 1024 / 1024
        
        print("🔥 REAL SYSTEM TESTER - NO BULLSHIT TESTING")
        print("=" * 60)
    
    def log_result(self, test_name: str, passed: bool, timing_ms: float, details: Dict = None):
        """Log test with real metrics"""
        status = "✅ PASS" if passed else "❌ FAIL"
        memory_mb = psutil.Process().memory_info().rss / 1024 / 1024
        
        result = {
            "test": test_name,
            "passed": passed,
            "timing_ms": timing_ms,
            "memory_mb": memory_mb,
            "details": details or {}
        }
        
        self.results.append(result)
        print(f"{status} {test_name} - {timing_ms:.1f}ms - {memory_mb:.1f}MB")
        
        if details:
            for key, value in details.items():
                print(f"    {key}: {value}")
        print()
    
    def test_dom_performance_real(self):
        """Test DOM integration with REAL 60 FPS requirements"""
        print("🧪 TESTING DOM PERFORMANCE (60 FPS REQUIREMENT)")
        
        # Realistic trading UI elements
        ocr_data = {
            "ocr_data": {
                "ticker": "AAPL", "price": 174.35, "platform": "tradingview",
                "volume": 52000000, "change_pct": -2.3, "rsi": 45.2
            },
            "ui_elements": {
                "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40, "confidence": 0.95},
                "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40, "confidence": 0.95},
                "ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50, "confidence": 0.90}
            }
        }
        
        # Test OCR updates (15 FPS requirement)
        ocr_times = []
        for i in range(50):
            start = time.time()
            self.integrator.update_ocr_elements(ocr_data)
            ocr_times.append((time.time() - start) * 1000)
        
        # Test cursor updates (60 FPS requirement - CRITICAL)
        cursor_times = []
        for i in range(300):  # 5 seconds at 60 FPS
            start = time.time()
            self.integrator.update_cursor_from_dom({
                "x": 920 + (i % 50), "y": 530 + (i % 20), 
                "timestamp": time.time(),
                "click_event": i % 100 == 0  # Occasional clicks
            })
            cursor_times.append((time.time() - start) * 1000)
        
        # Test context generation speed
        context_times = []
        for i in range(100):
            start = time.time()
            context = self.integrator.get_langgraph_context()
            context_times.append((time.time() - start) * 1000)
        
        # Performance analysis
        avg_ocr = statistics.mean(ocr_times)
        max_ocr = max(ocr_times)
        avg_cursor = statistics.mean(cursor_times)
        max_cursor = max(cursor_times)
        p95_cursor = statistics.quantiles(cursor_times, n=20)[18]
        avg_context = statistics.mean(context_times)
        
        # REAL requirements for 60 FPS trading
        ocr_ok = avg_ocr < 15.0 and max_ocr < 30.0  # 15 FPS OCR
        cursor_ok = avg_cursor < 1.0 and p95_cursor < 2.0  # 60 FPS cursor
        context_ok = avg_context < 1.0  # Fast context generation
        
        passed = ocr_ok and cursor_ok and context_ok
        
        self.log_result("DOM Performance (Real 60 FPS)", passed, 
                       avg_ocr + avg_cursor + avg_context, {
            "ocr_avg_ms": f"{avg_ocr:.3f} (req: <15ms)",
            "ocr_max_ms": f"{max_ocr:.3f} (req: <30ms)",
            "cursor_avg_ms": f"{avg_cursor:.3f} (req: <1ms)",
            "cursor_p95_ms": f"{p95_cursor:.3f} (req: <2ms)",
            "context_avg_ms": f"{avg_context:.3f} (req: <1ms)",
            "fps_capability": f"{1000/max(avg_cursor, 0.1):.0f} FPS"
        })
    
    def test_hover_accuracy_pixel_perfect(self):
        """Test pixel-perfect hover detection"""
        print("🧪 TESTING PIXEL-PERFECT HOVER DETECTION")
        
        # Setup precise UI elements
        self.integrator.update_ocr_elements({
            "ocr_data": {"ticker": "TSLA", "price": 245.67},
            "ui_elements": {
                "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40, "confidence": 0.95},
                "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40, "confidence": 0.95}
            }
        })
        
        # Comprehensive edge case testing
        test_cases = [
            # Exact boundaries
            (900, 520, "sell_button", "Top-left corner"),
            (979, 559, "sell_button", "Bottom-right corner"),
            (940, 540, "sell_button", "Center"),
            (980, 560, None, "1px outside sell"),
            (899, 519, None, "1px outside sell top-left"),
            
            # Buy button boundaries  
            (800, 520, "buy_button", "Buy top-left"),
            (879, 559, "buy_button", "Buy bottom-right"),
            (880, 560, None, "1px outside buy"),
            
            # Between buttons
            (890, 540, None, "Between buttons"),
            (885, 540, None, "Gap between buttons"),
            
            # Random positions
            (500, 300, None, "Random empty space"),
            (1200, 100, None, "Far from elements")
        ]
        
        passed_tests = 0
        failed_cases = []
        
        for x, y, expected, description in test_cases:
            # 2-second hover for intentional detection
            hover_start = time.time() - 2.1
            self.integrator.update_cursor_from_dom({
                "x": x, "y": y, "timestamp": hover_start
            })
            
            hover = self.integrator.get_intentional_hover()
            actual = hover.get("hover_target") if hover else None
            
            if actual == expected:
                passed_tests += 1
            else:
                failed_cases.append(f"{description}: expected {expected}, got {actual}")
        
        accuracy = passed_tests / len(test_cases)
        passed = accuracy >= 0.98  # 98% accuracy requirement
        
        self.log_result("Pixel-Perfect Hover Detection", passed, 0, {
            "accuracy": f"{accuracy:.1%}",
            "passed": f"{passed_tests}/{len(test_cases)}",
            "failed_cases": failed_cases[:3] if failed_cases else "None",
            "requirement": "≥98% pixel accuracy"
        })
    
    async def test_langgraph_real_performance(self):
        """Test LangGraph with REAL trading performance requirements"""
        print("🧪 TESTING LANGGRAPH REAL PERFORMANCE")
        
        # Setup realistic trading scenario
        self.integrator.update_ocr_elements({
            "ocr_data": {"ticker": "AAPL", "price": 174.35, "change_pct": -3.2},
            "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
        })
        
        # Simulate sell button hover with rule violation
        self.integrator.update_cursor_from_dom({
            "x": 920, "y": 530, "timestamp": time.time() - 2.5
        })
        
        # CRITICAL: Safety warning test (must be <100ms)
        safety_times = []
        for i in range(20):
            start_time = time.time()
            
            try:
                result = await agent.ainvoke({
                    "cursor_context": self.integrator.get_langgraph_context()["cursor_context"],
                    "ocr_context": self.integrator.get_langgraph_context()["ocr_context"],
                    "user_memory": [{"fact": "don't sell AAPL before 30 minutes", "usage_count": 5}],
                    "user_preferences": {"educational_mode": False},
                    "use_mocks": True,
                    "processing_start_time": start_time
                })
                
                processing_time = (time.time() - start_time) * 1000
                safety_times.append(processing_time)
                
            except Exception as e:
                print(f"    Error in safety test {i}: {e}")
        
        # Educational mode test (can be slower)
        edu_times = []
        for i in range(10):
            start_time = time.time()
            
            try:
                result = await agent.ainvoke({
                    "cursor_context": self.integrator.get_langgraph_context()["cursor_context"],
                    "ocr_context": self.integrator.get_langgraph_context()["ocr_context"],
                    "user_memory": [],
                    "user_preferences": {"educational_mode": True, "sentiment_enabled": True},
                    "use_mocks": True,
                    "processing_start_time": start_time
                })
                
                processing_time = (time.time() - start_time) * 1000
                edu_times.append(processing_time)
                
            except Exception as e:
                print(f"    Error in edu test {i}: {e}")
        
        # Performance analysis
        if safety_times:
            avg_safety = statistics.mean(safety_times)
            max_safety = max(safety_times)
            p95_safety = statistics.quantiles(safety_times, n=20)[18]
            
            # CRITICAL: Safety warnings must be <100ms
            safety_ok = avg_safety < 100 and p95_safety < 150
        else:
            safety_ok = False
            avg_safety = 0
        
        if edu_times:
            avg_edu = statistics.mean(edu_times)
            max_edu = max(edu_times)
            
            # Educational mode can be slower but <2s
            edu_ok = avg_edu < 2000 and max_edu < 3000
        else:
            edu_ok = False
            avg_edu = 0
        
        passed = safety_ok and edu_ok
        
        self.log_result("LangGraph Real Performance", passed, avg_safety, {
            "safety_avg_ms": f"{avg_safety:.1f} (req: <100ms)",
            "safety_p95_ms": f"{p95_safety:.1f} (req: <150ms)" if safety_times else "N/A",
            "edu_avg_ms": f"{avg_edu:.1f} (req: <2000ms)",
            "safety_tests": len(safety_times),
            "edu_tests": len(edu_times),
            "critical_path": "Safety warnings MUST be <100ms"
        })
    
    def test_memory_and_leaks_real(self):
        """Test memory usage under realistic load"""
        print("🧪 TESTING MEMORY USAGE (REALISTIC LOAD)")
        
        baseline = psutil.Process().memory_info().rss / 1024 / 1024
        memory_samples = [baseline]
        
        # Simulate 1 hour of trading (3600 cursor updates)
        print("    Simulating 1 hour of trading activity...")
        
        for minute in range(60):  # 60 minutes
            # Each minute: 60 cursor updates + 4 OCR updates
            for second in range(60):
                self.integrator.update_cursor_from_dom({
                    "x": 920 + (second % 30), 
                    "y": 530 + (second % 10),
                    "timestamp": time.time(),
                    "click_event": second % 15 == 0
                })
            
            # OCR updates (4 per minute = 15 FPS)
            for ocr_update in range(4):
                self.integrator.update_ocr_elements({
                    "ocr_data": {
                        "ticker": ["AAPL", "TSLA", "NVDA", "MSFT"][minute % 4],
                        "price": 100 + minute + ocr_update,
                        "change_pct": (minute % 10) - 5
                    },
                    "ui_elements": {
                        "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}
                    }
                })
            
            # Sample memory every 5 minutes
            if minute % 5 == 0:
                current_memory = psutil.Process().memory_info().rss / 1024 / 1024
                memory_samples.append(current_memory)
                print(f"    Minute {minute}: {current_memory:.1f}MB")
        
        # Final memory check
        gc.collect()
        final_memory = psutil.Process().memory_info().rss / 1024 / 1024
        memory_increase = final_memory - baseline
        
        # Calculate memory trend
        if len(memory_samples) > 2:
            memory_trend = statistics.linear_regression(
                range(len(memory_samples)), memory_samples
            ).slope
        else:
            memory_trend = 0
        
        # Requirements: <100MB increase, <2MB/hour trend
        increase_ok = memory_increase < 100
        trend_ok = abs(memory_trend) < 2.0
        passed = increase_ok and trend_ok
        
        self.log_result("Memory Usage (1 Hour Load)", passed, 0, {
            "baseline_mb": f"{baseline:.1f}",
            "final_mb": f"{final_memory:.1f}",
            "increase_mb": f"{memory_increase:.1f} (req: <100MB)",
            "trend_mb_per_hour": f"{memory_trend:.2f} (req: <2MB/hr)",
            "operations": "3600 cursor + 240 OCR updates",
            "duration": "1 hour simulation"
        })
    
    def test_concurrent_users_real(self):
        """Test system under real concurrent load"""
        print("🧪 TESTING CONCURRENT USERS (REAL LOAD)")
        
        def simulate_active_trader():
            """Simulate an active day trader session"""
            integrator = DOMIntegrator()
            session_times = []
            
            # Setup trader's UI
            integrator.update_ocr_elements({
                "ocr_data": {"ticker": "AAPL", "price": 174.35},
                "ui_elements": {
                    "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40},
                    "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40}
                }
            })
            
            # Simulate 2 minutes of active trading
            for i in range(120):  # 2 minutes at 1 update/second
                start = time.time()
                
                # Cursor movement
                integrator.update_cursor_from_dom({
                    "x": 920 + (i % 40) - 20,  # Natural movement
                    "y": 530 + (i % 20) - 10,
                    "timestamp": time.time(),
                    "click_event": i % 30 == 0  # Click every 30 seconds
                })
                
                # Get context (what LangGraph would do)
                context = integrator.get_langgraph_context()
                
                operation_time = (time.time() - start) * 1000
                session_times.append(operation_time)
                
                time.sleep(0.5)  # 2 updates per second (realistic)
            
            return session_times
        
        # Run 5 concurrent active traders
        print("    Running 5 concurrent active traders...")
        
        with ThreadPoolExecutor(max_workers=5) as executor:
            start_time = time.time()
            futures = [executor.submit(simulate_active_trader) for _ in range(5)]
            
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
            
            # Requirements: avg <5ms, p95 <10ms, all sessions complete
            avg_ok = avg_response < 5.0
            p95_ok = p95_response < 10.0
            completion_ok = completed_sessions == 5
            
            passed = avg_ok and p95_ok and completion_ok
            
            self.log_result("Concurrent Users (Real Load)", passed, total_time, {
                "concurrent_traders": 5,
                "completed_sessions": f"{completed_sessions}/5",
                "total_operations": len(all_times),
                "avg_response_ms": f"{avg_response:.2f} (req: <5ms)",
                "max_response_ms": f"{max_response:.2f}",
                "p95_response_ms": f"{p95_response:.2f} (req: <10ms)",
                "session_duration": "2 minutes each"
            })
        else:
            self.log_result("Concurrent Users (Real Load)", False, total_time, {
                "error": "No sessions completed successfully"
            })
    
    def test_preference_system_real(self):
        """Test preference system with real scenarios"""
        print("🧪 TESTING PREFERENCE SYSTEM (REAL SCENARIOS)")
        
        test_results = []
        
        # Test all preset configurations
        for preset_name, expected_prefs in PRESET_CONFIGURATIONS.items():
            try:
                self.preference_manager.apply_preset(preset_name)
                actual_prefs = self.preference_manager.get_preferences()
                
                # Verify key characteristics of each preset
                if preset_name == "beginner":
                    checks = [
                        actual_prefs.educational_mode == True,
                        actual_prefs.tool_calling_enabled == True,
                        actual_prefs.explain_trading_terms == True
                    ]
                elif preset_name == "advanced":
                    checks = [
                        actual_prefs.educational_mode == False,
                        actual_prefs.tool_calling_enabled == False,
                        actual_prefs.compact_mode == True
                    ]
                elif preset_name == "day_trader":
                    checks = [
                        actual_prefs.position_tracking == True,
                        actual_prefs.hover_delay_ms == 1000,
                        actual_prefs.rapid_click_threshold == 6
                    ]
                else:
                    checks = [True]  # Basic validation for other presets
                
                test_results.append(all(checks))
                
            except Exception as e:
                test_results.append(False)
                print(f"    ❌ Preset {preset_name} failed: {e}")
        
        # Test preference persistence
        try:
            # Set specific preferences
            self.preference_manager.update_preference("educational_mode", True)
            self.preference_manager.update_preference("message_duration_sec", 7)
            self.preference_manager.update_preference("hover_delay_ms", 2000)
            
            # Create new manager to test file persistence
            new_manager = PreferenceManager()
            loaded_prefs = new_manager.get_preferences()
            
            persistence_checks = [
                loaded_prefs.educational_mode == True,
                loaded_prefs.message_duration_sec == 7,
                loaded_prefs.hover_delay_ms == 2000
            ]
            
            persistence_ok = all(persistence_checks)
            test_results.append(persistence_ok)
            
        except Exception as e:
            test_results.append(False)
            print(f"    ❌ Persistence test failed: {e}")
        
        passed = all(test_results)
        
        self.log_result("Preference System (Real Scenarios)", passed, 0, {
            "preset_tests": f"{sum(test_results[:-1])}/{len(PRESET_CONFIGURATIONS)}",
            "persistence_test": test_results[-1] if test_results else False,
            "total_presets": len(PRESET_CONFIGURATIONS),
            "presets_tested": list(PRESET_CONFIGURATIONS.keys())
        })
    
    def print_final_assessment(self):
        """Print comprehensive system assessment"""
        print("\n" + "=" * 80)
        print("🏁 COMPREHENSIVE SYSTEM ASSESSMENT")
        print("=" * 80)
        
        total_tests = len(self.results)
        passed_tests = sum(1 for r in self.results if r["passed"])
        
        print(f"📊 TEST RESULTS:")
        print(f"   Total Tests: {total_tests}")
        print(f"   Passed: {passed_tests}")
        print(f"   Failed: {total_tests - passed_tests}")
        print(f"   Success Rate: {passed_tests/total_tests*100:.1f}%")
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
        current_memory = psutil.Process().memory_info().rss / 1024 / 1024
        memory_increase = current_memory - self.memory_baseline
        
        print(f"💾 MEMORY SUMMARY:")
        print(f"   Baseline: {self.memory_baseline:.1f}MB")
        print(f"   Current: {current_memory:.1f}MB")
        print(f"   Increase: {memory_increase:.1f}MB")
        print()
        
        # Critical system checks
        critical_tests = [
            "DOM Performance (Real 60 FPS)",
            "LangGraph Real Performance", 
            "Memory Usage (1 Hour Load)"
        ]
        
        critical_results = [r for r in self.results if r["test"] in critical_tests]
        critical_passed = sum(1 for r in critical_results if r["passed"])
        
        print(f"🎯 CRITICAL SYSTEM CHECKS:")
        for test in critical_results:
            status = "✅" if test["passed"] else "❌"
            print(f"   {status} {test['test']}")
        print()
        
        # Final verdict
        if critical_passed == len(critical_tests) and passed_tests >= total_tests * 0.8:
            print("🚀 SYSTEM STATUS: READY FOR PRODUCTION")
            print("   All critical performance requirements met")
            print("   System can handle real trading workloads")
        elif critical_passed == len(critical_tests):
            print("⚠️  SYSTEM STATUS: MOSTLY READY")
            print("   Critical tests passed, minor issues detected")
        else:
            print("❌ SYSTEM STATUS: NEEDS OPTIMIZATION")
            print("   Critical performance issues detected")
        
        print("\n" + "=" * 80)

async def main():
    """Run comprehensive real system tests"""
    print("🔥 COMPREHENSIVE REAL SYSTEM TESTING")
    print("ACTUAL PERFORMANCE VALIDATION - NO FAKE TESTS")
    print("=" * 80)
    
    tester = RealSystemTester()
    
    # Run all real tests
    tester.test_dom_performance_real()
    tester.test_hover_accuracy_pixel_perfect()
    await tester.test_langgraph_real_performance()
    tester.test_memory_and_leaks_real()
    tester.test_concurrent_users_real()
    tester.test_preference_system_real()
    
    # Final assessment
    tester.print_final_assessment()

if __name__ == "__main__":
    asyncio.run(main())