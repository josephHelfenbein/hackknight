#!/usr/bin/env python3
"""
PRODUCTION PIPELINE VALIDATION
Tests the complete trading assistant pipeline for production readiness
"""

import asyncio
import time
import sys
import os
import json
import statistics
from typing import Dict, Any, List
import psutil
import threading
from concurrent.futures import ThreadPoolExecutor

# Add paths
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from langgraph.data_integration import DOMIntegrator
from langgraph.graph import agent
from langgraph.nodes.memory_engine import check_memory_rules_node
from langgraph.nodes.safety_checker import assess_safety_node
from langgraph.nodes.context_classifier import classify_context_node
from langgraph.nodes.message_generator import generate_contextual_message_node
from langgraph.user_preferences import PreferenceManager

class ProductionPipelineValidator:
    """Complete production pipeline validation"""
    
    def __init__(self):
        self.results = []
        self.critical_failures = []
        
        print("🚀 PRODUCTION PIPELINE VALIDATION")
        print("=" * 70)
        print("Testing complete trading assistant pipeline")
        print("=" * 70)
    
    def log_result(self, test_name: str, passed: bool, timing_ms: float = 0, 
                   details: str = "", critical: bool = False):
        status = "✅ PASS" if passed else "❌ FAIL"
        memory_mb = psutil.Process().memory_info().rss / 1024 / 1024
        
        result = {
            "test": test_name,
            "passed": passed,
            "timing_ms": timing_ms,
            "memory_mb": memory_mb,
            "critical": critical
        }
        
        self.results.append(result)
        
        if critical and not passed:
            self.critical_failures.append(test_name)
        
        timing_str = f" - {timing_ms:.1f}ms" if timing_ms > 0 else ""
        print(f"{status} {test_name}{timing_str} - {memory_mb:.1f}MB")
        if details:
            print(f"    {details}")
        if critical:
            print(f"    🚨 CRITICAL TEST")
        print()
    
    async def test_end_to_end_pipeline(self):
        """Test complete end-to-end pipeline with real scenarios"""
        print("🎯 TEST: End-to-End Pipeline")
        
        scenarios = [
            {
                "name": "Rule Violation Warning",
                "dom_state": {
                    "trading_data": {"ticker": "AAPL", "price": 174.35, "change_pct": -3.2},
                    "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                },
                "cursor": {"x": 920, "y": 530, "timestamp": time.time() - 2.5},
                "memory": [{"fact": "don't sell AAPL before 30 minutes", "usage_count": 10}],
                "expected_type": "rule_violation",
                "max_time_ms": 200
            },
            {
                "name": "Emotional Trading Detection",
                "dom_state": {
                    "trading_data": {"ticker": "NVDA", "price": 456.78, "change_pct": -8.5},
                    "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                },
                "rapid_clicks": True,
                "expected_type": "critical_warning",
                "max_time_ms": 100
            },
            {
                "name": "Normal Ticker Hover",
                "dom_state": {
                    "trading_data": {"ticker": "TSLA", "price": 245.67, "change_pct": 2.1},
                    "ui_elements": {"ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50}}
                },
                "cursor": {"x": 150, "y": 55, "timestamp": time.time() - 1.8},
                "expected_type": "info",
                "max_time_ms": 300
            }
        ]
        
        passed_scenarios = 0
        total_time = 0
        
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
            
            try:
                start_time = time.time()
                
                # Get context
                context = integrator.get_langgraph_context()
                
                # Run pipeline
                result = await agent.ainvoke({
                    "cursor_context": context["cursor_context"],
                    "ocr_context": context["dom_context"],
                    "user_memory": scenario.get("memory", []),
                    "user_preferences": {"educational_mode": False},
                    "use_mocks": True,
                    "processing_start_time": start_time
                })
                
                processing_time = (time.time() - start_time) * 1000
                total_time += processing_time
                
                # Validate result
                message = result.get("message_content", {})
                message_type = message.get("message_type", "")
                
                timing_ok = processing_time < scenario["max_time_ms"]
                type_ok = scenario["expected_type"] in message_type or message.get("show_overlay", False)
                
                if timing_ok and type_ok:
                    passed_scenarios += 1
                    print(f"      ✅ {processing_time:.1f}ms - {message_type}")
                else:
                    issues = []
                    if not timing_ok:
                        issues.append(f"timing: {processing_time:.1f}ms > {scenario['max_time_ms']}ms")
                    if not type_ok:
                        issues.append(f"type: got {message_type}, expected {scenario['expected_type']}")
                    print(f"      ❌ {'; '.join(issues)}")
                
            except Exception as e:
                print(f"      ❌ Exception: {e}")
        
        passed = passed_scenarios == len(scenarios)
        avg_time = total_time / len(scenarios) if scenarios else 0
        
        self.log_result("End-to-End Pipeline", passed, avg_time,
                       f"{passed_scenarios}/{len(scenarios)} scenarios passed", critical=True)
    
    def test_performance_under_load(self):
        """Test performance under realistic load"""
        print("⚡ TEST: Performance Under Load")
        
        integrator = DOMIntegrator()
        
        # Setup realistic trading environment
        integrator.update_dom_state({
            "trading_data": {"ticker": "AAPL", "price": 174.35, "change_pct": -1.2},
            "ui_elements": {
                "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40},
                "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40},
                "ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50}
            }
        })
        
        # Test 1: High-frequency cursor updates (simulate 120 FPS)
        cursor_times = []
        for i in range(500):  # 500 updates
            start = time.time()
            integrator.update_cursor_from_dom({
                "x": 920 + (i % 100) - 50,
                "y": 530 + (i % 50) - 25,
                "timestamp": time.time(),
                "click_event": i % 100 == 0
            })
            cursor_times.append((time.time() - start) * 1000)
        
        # Test 2: Memory rule performance with large dataset
        large_memory = []
        for i in range(1000):  # 1000 rules
            large_memory.extend([
                {"fact": f"don't sell STOCK{i} before {10+i%20} minutes", "usage_count": 10-i%10},
                {"fact": f"never buy STOCK{i} above ${100+i}", "usage_count": 8-i%8}
            ])
        
        memory_times = []
        for i in range(100):  # 100 lookups
            start = time.time()
            state = {
                "context_classification": "sell_button_hover",
                "user_memory": large_memory,
                "ocr_context": {"ticker": f"STOCK{i%10}"}
            }
            check_memory_rules_node(state)
            memory_times.append((time.time() - start) * 1000)
        
        # Test 3: Context generation performance
        context_times = []
        for i in range(200):  # 200 context generations
            start = time.time()
            context = integrator.get_langgraph_context()
            context_times.append((time.time() - start) * 1000)
        
        # Analyze performance
        cursor_avg = statistics.mean(cursor_times)
        cursor_max = max(cursor_times)
        cursor_p95 = statistics.quantiles(cursor_times, n=20)[18]
        
        memory_avg = statistics.mean(memory_times)
        memory_max = max(memory_times)
        
        context_avg = statistics.mean(context_times)
        context_max = max(context_times)
        
        # Performance requirements
        cursor_ok = cursor_avg < 2.0 and cursor_p95 < 5.0  # <2ms avg, <5ms p95
        memory_ok = memory_avg < 1.0 and memory_max < 10.0  # <1ms avg, <10ms max
        context_ok = context_avg < 3.0 and context_max < 15.0  # <3ms avg, <15ms max
        
        passed = cursor_ok and memory_ok and context_ok
        
        details = f"Cursor: {cursor_avg:.2f}ms avg, {cursor_p95:.2f}ms p95; Memory: {memory_avg:.2f}ms avg; Context: {context_avg:.2f}ms avg"
        
        self.log_result("Performance Under Load", passed, cursor_avg, details, critical=True)
    
    def test_concurrent_processing(self):
        """Test concurrent processing capabilities"""
        print("🔄 TEST: Concurrent Processing")
        
        def worker_session(worker_id: int):
            """Simulate one concurrent user session"""
            integrator = DOMIntegrator()
            
            # Setup worker environment
            integrator.update_dom_state({
                "trading_data": {"ticker": f"STOCK{worker_id}", "price": 100 + worker_id},
                "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
            })
            
            session_times = []
            
            # 50 operations per worker
            for i in range(50):
                start = time.time()
                
                # Update cursor
                integrator.update_cursor_from_dom({
                    "x": 920 + (i % 20) - 10,
                    "y": 530 + (i % 10) - 5,
                    "timestamp": time.time(),
                    "click_event": i % 25 == 0
                })
                
                # Get context
                context = integrator.get_langgraph_context()
                
                # Process memory rules
                state = {
                    "context_classification": "sell_button_hover",
                    "user_memory": [{"fact": f"rule_{worker_id}_{i}", "usage_count": i}],
                    "ocr_context": context["dom_context"]
                }
                check_memory_rules_node(state)
                
                session_times.append((time.time() - start) * 1000)
                
                time.sleep(0.01)  # Small delay to simulate real usage
            
            return session_times
        
        # Run 6 concurrent workers
        with ThreadPoolExecutor(max_workers=6) as executor:
            start_time = time.time()
            futures = [executor.submit(worker_session, i) for i in range(6)]
            
            all_times = []
            completed_workers = 0
            
            for future in futures:
                try:
                    worker_times = future.result(timeout=60)
                    all_times.extend(worker_times)
                    completed_workers += 1
                except Exception as e:
                    print(f"    Worker failed: {e}")
        
        total_time = (time.time() - start_time) * 1000
        
        if all_times and completed_workers > 0:
            avg_response = statistics.mean(all_times)
            max_response = max(all_times)
            p95_response = statistics.quantiles(all_times, n=20)[18]
            
            # Requirements for concurrent processing
            avg_ok = avg_response < 15.0  # <15ms average
            p95_ok = p95_response < 30.0  # <30ms 95th percentile
            completion_ok = completed_workers >= 5  # At least 5/6 workers complete
            
            passed = avg_ok and p95_ok and completion_ok
            
            details = f"{completed_workers}/6 workers, avg {avg_response:.2f}ms, p95 {p95_response:.2f}ms"
        else:
            passed = False
            details = "No workers completed successfully"
        
        self.log_result("Concurrent Processing", passed, total_time, details, critical=True)
    
    def test_memory_stability(self):
        """Test memory stability over extended operation"""
        print("💾 TEST: Memory Stability")
        
        baseline_memory = psutil.Process().memory_info().rss / 1024 / 1024
        memory_samples = [baseline_memory]
        
        integrator = DOMIntegrator()
        
        # Simulate 1 hour of trading (compressed to ~10 seconds)
        for minute in range(60):
            # 20 cursor updates per minute (compressed)
            for update in range(20):
                integrator.update_cursor_from_dom({
                    "x": 920 + (update % 40) - 20,
                    "y": 530 + (update % 20) - 10,
                    "timestamp": time.time(),
                    "click_event": update % 30 == 0
                })
            
            # 5 DOM updates per minute
            for dom_update in range(5):
                integrator.update_dom_state({
                    "trading_data": {
                        "ticker": ["AAPL", "TSLA", "NVDA", "MSFT"][minute % 4],
                        "price": 100 + minute + dom_update,
                        "change_pct": (minute % 20) - 10
                    },
                    "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                })
            
            # Sample memory every 15 minutes
            if minute % 15 == 0:
                current_memory = psutil.Process().memory_info().rss / 1024 / 1024
                memory_samples.append(current_memory)
        
        # Force garbage collection
        import gc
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
        
        # Requirements
        increase_ok = memory_increase < 50  # <50MB increase over 1 hour
        trend_ok = memory_trend < 1.0  # <1MB/15min trend
        
        passed = increase_ok and trend_ok
        
        details = f"Increase: {memory_increase:.1f}MB, trend: {memory_trend:.2f}MB/15min"
        
        self.log_result("Memory Stability", passed, 0, details, critical=True)
    
    async def test_error_handling(self):
        """Test error handling and recovery"""
        print("🛡️  TEST: Error Handling & Recovery")
        
        error_scenarios = [
            {
                "name": "Invalid DOM state",
                "test": lambda: self._test_invalid_dom_state()
            },
            {
                "name": "Malformed memory rules",
                "test": lambda: self._test_malformed_memory()
            },
            {
                "name": "Extreme cursor values",
                "test": lambda: self._test_extreme_cursor()
            },
            {
                "name": "Pipeline interruption",
                "test": lambda: self._test_pipeline_interruption()
            }
        ]
        
        passed_scenarios = 0
        
        for scenario in error_scenarios:
            try:
                result = scenario["test"]()
                if result:
                    passed_scenarios += 1
                    print(f"    ✅ {scenario['name']}")
                else:
                    print(f"    ❌ {scenario['name']}: Failed gracefully")
            except Exception as e:
                print(f"    ❌ {scenario['name']}: Exception - {e}")
        
        passed = passed_scenarios >= len(error_scenarios) * 0.75  # 75% should pass
        
        details = f"{passed_scenarios}/{len(error_scenarios)} error scenarios handled gracefully"
        
        self.log_result("Error Handling", passed, 0, details, critical=False)
    
    def _test_invalid_dom_state(self):
        """Test handling of invalid DOM state"""
        integrator = DOMIntegrator()
        try:
            integrator.update_dom_state({"invalid": None, "data": "malformed"})
            context = integrator.get_langgraph_context()
            return isinstance(context, dict)
        except:
            return False
    
    def _test_malformed_memory(self):
        """Test handling of malformed memory rules"""
        try:
            malformed_memory = [
                {"fact": None, "usage_count": "invalid"},
                {"invalid_structure": True},
                None
            ]
            
            state = {
                "context_classification": "sell_button_hover",
                "user_memory": malformed_memory,
                "ocr_context": {"ticker": "AAPL"}
            }
            
            result = check_memory_rules_node(state)
            return isinstance(result, dict)
        except:
            return False
    
    def _test_extreme_cursor(self):
        """Test handling of extreme cursor values"""
        integrator = DOMIntegrator()
        try:
            extreme_cursors = [
                {"x": -999999, "y": 999999, "timestamp": -1},
                {"x": float('inf'), "y": float('nan'), "timestamp": time.time()},
                {"x": "invalid", "y": None, "timestamp": "not_a_time"}
            ]
            
            for cursor in extreme_cursors:
                integrator.update_cursor_from_dom(cursor)
            
            context = integrator.get_langgraph_context()
            return isinstance(context, dict)
        except:
            return False
    
    async def _test_pipeline_interruption(self):
        """Test pipeline interruption handling"""
        try:
            integrator = DOMIntegrator()
            integrator.update_dom_state({
                "trading_data": {"ticker": "AAPL", "price": 174.35},
                "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
            })
            
            context = integrator.get_langgraph_context()
            
            # Try to run pipeline with incomplete state
            result = await agent.ainvoke({
                "cursor_context": context["cursor_context"],
                # Missing ocr_context intentionally
                "user_memory": [],
                "use_mocks": True
            })
            
            return isinstance(result, dict)
        except:
            return False
    
    def print_production_assessment(self):
        """Print final production assessment"""
        print("\n" + "=" * 70)
        print("🏁 PRODUCTION PIPELINE ASSESSMENT")
        print("=" * 70)
        
        total_tests = len(self.results)
        passed_tests = sum(1 for r in self.results if r["passed"])
        critical_tests = [r for r in self.results if r["critical"]]
        critical_passed = sum(1 for r in critical_tests if r["passed"])
        
        print(f"📊 RESULTS:")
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
            
            print(f"⚡ PERFORMANCE:")
            print(f"   Average Response: {avg_timing:.1f}ms")
            print(f"   Peak Response: {max_timing:.1f}ms")
            print()
        
        # Memory summary
        memory_results = [r["memory_mb"] for r in self.results]
        if memory_results:
            max_memory = max(memory_results)
            min_memory = min(memory_results)
            
            print(f"💾 MEMORY:")
            print(f"   Peak Usage: {max_memory:.1f}MB")
            print(f"   Memory Range: {min_memory:.1f}MB - {max_memory:.1f}MB")
            print()
        
        # Critical failures
        if self.critical_failures:
            print(f"🚨 CRITICAL FAILURES:")
            for failure in self.critical_failures:
                print(f"   ❌ {failure}")
            print()
        
        # Final production verdict
        if critical_passed == len(critical_tests) and passed_tests >= total_tests * 0.9:
            print("🎯 PRODUCTION STATUS: ✅ READY FOR PRODUCTION")
            print("   ✅ All critical systems operational")
            print("   ✅ Performance requirements met")
            print("   ✅ System stable and reliable")
            print("   🚀 DEPLOY WITH CONFIDENCE")
        elif critical_passed >= len(critical_tests) * 0.8:
            print("🎯 PRODUCTION STATUS: 🟡 READY WITH MONITORING")
            print("   ✅ Core systems operational")
            print("   ⚠️  Minor issues detected")
            print("   📊 Deploy with enhanced monitoring")
        else:
            print("🎯 PRODUCTION STATUS: ❌ NOT READY")
            print("   ❌ Critical system failures")
            print("   🔧 Fix issues before deployment")
        
        print("\n" + "=" * 70)
        
        return critical_passed == len(critical_tests)

async def main():
    """Run production pipeline validation"""
    validator = ProductionPipelineValidator()
    
    # Run all production tests
    await validator.test_end_to_end_pipeline()
    validator.test_performance_under_load()
    validator.test_concurrent_processing()
    validator.test_memory_stability()
    await validator.test_error_handling()
    
    # Final assessment
    ready = validator.print_production_assessment()
    
    if ready:
        print("🚀 PRODUCTION PIPELINE READY!")
        return 0
    else:
        print("🔧 PIPELINE NEEDS WORK")
        return 1

if __name__ == "__main__":
    exit(asyncio.run(main()))