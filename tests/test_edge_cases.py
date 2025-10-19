#!/usr/bin/env python3
"""
EDGE CASE AND FAILURE SCENARIO TESTS
Tests system behavior under stress, failures, and edge conditions
"""

import asyncio
import time
import json
import sys
import os
import threading
from typing import Dict, Any, List
import psutil

# Add paths
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from langgraph.data_integration import DOMIntegrator
from langgraph.graph import agent
from langgraph.nodes.memory_engine import check_memory_rules_node
from langgraph.nodes.safety_checker import assess_safety_node

class EdgeCaseValidator:
    """Test system behavior under edge conditions and failures"""
    
    def __init__(self):
        self.results = []
        print("🔥 EDGE CASE & FAILURE SCENARIO VALIDATION")
        print("=" * 60)
    
    def log_result(self, test_name: str, passed: bool, details: str = ""):
        status = "✅ PASS" if passed else "❌ FAIL"
        self.results.append({"test": test_name, "passed": passed, "details": details})
        print(f"{status} {test_name}")
        if details:
            print(f"    {details}")
        print()
    
    # EDGE CASE 1: Malformed Input Data
    def test_malformed_input_handling(self):
        """Test system resilience to malformed input data"""
        print("🚨 TEST: Malformed Input Handling")
        
        integrator = DOMIntegrator()
        
        malformed_inputs = [
            # Malformed DOM state
            {"trading_data": None, "ui_elements": "invalid"},
            {"trading_data": {"ticker": None}, "ui_elements": {}},
            {"trading_data": {"price": "not_a_number"}, "ui_elements": {}},
            
            # Malformed cursor data
            {"x": "invalid", "y": None, "timestamp": "not_a_time"},
            {"x": -999999, "y": 999999, "timestamp": -1},
            {}  # Empty cursor data
        ]
        
        failures = 0
        for i, bad_input in enumerate(malformed_inputs):
            try:
                if "trading_data" in bad_input:
                    integrator.update_dom_state(bad_input)
                else:
                    integrator.update_cursor_from_dom(bad_input)
                
                # Should not crash - try to get context
                context = integrator.get_langgraph_context()
                
            except Exception as e:
                failures += 1
                print(f"    Input {i+1}: CRASHED - {e}")
        
        passed = failures == 0
        self.log_result("Malformed Input Handling", passed, 
                       f"Handled {len(malformed_inputs) - failures}/{len(malformed_inputs)} malformed inputs")
    
    # EDGE CASE 2: Extreme Memory Loads
    def test_extreme_memory_loads(self):
        """Test memory engine with extreme rule counts"""
        print("🧠 TEST: Extreme Memory Loads")
        
        # Test with 10,000 rules (extreme power user)
        extreme_memory = []
        for i in range(10000):
            extreme_memory.append({
                "fact": f"rule_{i}_" + "x" * 100,  # Long rule text
                "usage_count": i % 100
            })
        
        try:
            start = time.time()
            
            state = {
                "context_classification": "sell_button_hover",
                "user_memory": extreme_memory,
                "ocr_context": {"ticker": "AAPL"}
            }
            
            result = check_memory_rules_node(state)
            processing_time = (time.time() - start) * 1000
            
            # Should complete in reasonable time even with 10k rules
            passed = processing_time < 100 and len(result.get("applicable_rules", [])) > 0
            
            self.log_result("Extreme Memory Load", passed,
                           f"Processed 10,000 rules in {processing_time:.1f}ms")
            
        except Exception as e:
            self.log_result("Extreme Memory Load", False, f"Failed with exception: {e}")
    
    # EDGE CASE 3: Rapid State Changes
    def test_rapid_state_changes(self):
        """Test system with extremely rapid state changes"""
        print("⚡ TEST: Rapid State Changes")
        
        integrator = DOMIntegrator()
        
        # Setup base state
        integrator.update_dom_state({
            "trading_data": {"ticker": "AAPL", "price": 174.35},
            "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
        })
        
        # Rapid cursor updates (simulate 240 FPS for stress test)
        failures = 0
        update_times = []
        
        for i in range(1000):  # 1000 rapid updates
            try:
                start = time.time()
                
                integrator.update_cursor_from_dom({
                    "x": 920 + (i % 100) - 50,
                    "y": 530 + (i % 50) - 25,
                    "timestamp": time.time(),
                    "click_event": i % 10 == 0  # Frequent clicks
                })
                
                # Get context every 10th update
                if i % 10 == 0:
                    context = integrator.get_langgraph_context()
                
                update_time = (time.time() - start) * 1000
                update_times.append(update_time)
                
            except Exception as e:
                failures += 1
        
        if update_times:
            avg_time = sum(update_times) / len(update_times)
            max_time = max(update_times)
            
            # Should handle rapid updates without degradation
            passed = failures == 0 and avg_time < 2.0 and max_time < 10.0
            
            self.log_result("Rapid State Changes", passed,
                           f"1000 updates: {failures} failures, avg {avg_time:.2f}ms, max {max_time:.2f}ms")
        else:
            self.log_result("Rapid State Changes", False, "No successful updates")
    
    # EDGE CASE 4: Memory Pressure
    def test_memory_pressure(self):
        """Test system behavior under memory pressure"""
        print("💾 TEST: Memory Pressure Handling")
        
        baseline_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        # Create memory pressure by allocating large objects
        memory_hogs = []
        try:
            # Allocate 500MB of memory
            for i in range(50):
                memory_hogs.append([0] * (1024 * 1024 * 2))  # 10MB each
            
            current_memory = psutil.Process().memory_info().rss / 1024 / 1024
            memory_increase = current_memory - baseline_memory
            
            # Test system functionality under memory pressure
            integrator = DOMIntegrator()
            integrator.update_dom_state({
                "trading_data": {"ticker": "AAPL", "price": 174.35},
                "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
            })
            
            # Test multiple operations
            success_count = 0
            for i in range(100):
                try:
                    integrator.update_cursor_from_dom({
                        "x": 920, "y": 530, "timestamp": time.time()
                    })
                    context = integrator.get_langgraph_context()
                    success_count += 1
                except:
                    pass
            
            # Clean up memory
            del memory_hogs
            
            # Should maintain functionality under memory pressure
            passed = success_count >= 90 and memory_increase > 400  # Confirmed memory pressure
            
            self.log_result("Memory Pressure", passed,
                           f"Memory increased by {memory_increase:.0f}MB, {success_count}/100 operations succeeded")
            
        except Exception as e:
            self.log_result("Memory Pressure", False, f"Failed to create memory pressure: {e}")
    
    # EDGE CASE 5: Concurrent Access Race Conditions
    def test_concurrent_race_conditions(self):
        """Test for race conditions in concurrent access"""
        print("🏃 TEST: Concurrent Race Conditions")
        
        integrator = DOMIntegrator()
        
        # Setup base state
        integrator.update_dom_state({
            "trading_data": {"ticker": "AAPL", "price": 174.35},
            "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
        })
        
        errors = []
        results = []
        
        def concurrent_worker(worker_id: int):
            """Worker that performs concurrent operations"""
            try:
                for i in range(100):
                    # Concurrent cursor updates
                    integrator.update_cursor_from_dom({
                        "x": 920 + worker_id * 10,
                        "y": 530 + worker_id * 5,
                        "timestamp": time.time(),
                        "click_event": i % 20 == 0
                    })
                    
                    # Concurrent context retrieval
                    context = integrator.get_langgraph_context()
                    
                    # Concurrent DOM updates
                    if i % 10 == 0:
                        integrator.update_dom_state({
                            "trading_data": {
                                "ticker": f"STOCK{worker_id}",
                                "price": 100 + worker_id + i
                            },
                            "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                        })
                
                results.append(f"Worker {worker_id}: SUCCESS")
                
            except Exception as e:
                errors.append(f"Worker {worker_id}: {e}")
        
        # Run 5 concurrent workers
        threads = []
        for i in range(5):
            thread = threading.Thread(target=concurrent_worker, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join(timeout=30)
        
        # Check results
        passed = len(errors) == 0 and len(results) == 5
        
        self.log_result("Concurrent Race Conditions", passed,
                       f"{len(results)} workers succeeded, {len(errors)} errors: {errors[:3]}")
    
    # EDGE CASE 6: Invalid LangGraph States
    async def test_invalid_langgraph_states(self):
        """Test LangGraph with invalid state combinations"""
        print("🔄 TEST: Invalid LangGraph States")
        
        invalid_states = [
            # Missing required fields
            {},
            {"cursor_context": None},
            {"ocr_context": {"ticker": None}},
            
            # Contradictory states
            {
                "cursor_context": {"hover_target": "sell_button", "hover_duration_ms": 5000},
                "ocr_context": {"ticker": "AAPL"},
                "user_memory": [{"fact": "never sell AAPL", "usage_count": 10}],
                "safety_assessment": {"priority": "critical", "violations": []}
            },
            
            # Extreme values
            {
                "cursor_context": {"hover_duration_ms": 999999999},
                "ocr_context": {"ticker": "X" * 1000, "price": float('inf')},
                "user_memory": [{"fact": "x" * 10000, "usage_count": -1}]
            }
        ]
        
        successful_handles = 0
        
        for i, invalid_state in enumerate(invalid_states):
            try:
                # Add required defaults
                state = {
                    "use_mocks": True,
                    "processing_start_time": time.time(),
                    **invalid_state
                }
                
                result = await agent.ainvoke(state)
                
                # Should handle gracefully without crashing
                if result and isinstance(result, dict):
                    successful_handles += 1
                
            except Exception as e:
                print(f"    State {i+1}: Exception - {e}")
        
        passed = successful_handles >= len(invalid_states) * 0.8  # 80% should be handled
        
        self.log_result("Invalid LangGraph States", passed,
                       f"Handled {successful_handles}/{len(invalid_states)} invalid states gracefully")
    
    # EDGE CASE 7: Extreme Hover Durations
    def test_extreme_hover_durations(self):
        """Test system with extreme hover durations"""
        print("⏱️  TEST: Extreme Hover Durations")
        
        integrator = DOMIntegrator()
        
        # Setup DOM
        integrator.update_dom_state({
            "trading_data": {"ticker": "AAPL", "price": 174.35},
            "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
        })
        
        extreme_cases = [
            {"duration": 0, "name": "Zero duration"},
            {"duration": 0.001, "name": "1ms hover"},
            {"duration": 300, "name": "5 minute hover"},
            {"duration": 3600, "name": "1 hour hover"},
            {"duration": -10, "name": "Negative duration"},
        ]
        
        successful_cases = 0
        
        for case in extreme_cases:
            try:
                # Simulate extreme hover
                hover_start = time.time() - case["duration"]
                integrator.update_cursor_from_dom({
                    "x": 920, "y": 530, "timestamp": hover_start
                })
                
                context = integrator.get_langgraph_context()
                hover_duration = context["cursor_context"]["hover_duration_ms"]
                
                # Should handle extreme values gracefully
                if hover_duration >= 0:  # Should never be negative
                    successful_cases += 1
                
                print(f"    {case['name']}: {hover_duration}ms")
                
            except Exception as e:
                print(f"    {case['name']}: FAILED - {e}")
        
        passed = successful_cases == len(extreme_cases)
        
        self.log_result("Extreme Hover Durations", passed,
                       f"Handled {successful_cases}/{len(extreme_cases)} extreme hover cases")
    
    def print_edge_case_summary(self):
        """Print summary of edge case testing"""
        print("\n" + "=" * 60)
        print("🏁 EDGE CASE TESTING SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.results)
        passed_tests = sum(1 for r in self.results if r["passed"])
        
        print(f"📊 EDGE CASE RESULTS:")
        print(f"   Total Edge Cases: {total_tests}")
        print(f"   Passed: {passed_tests}")
        print(f"   Failed: {total_tests - passed_tests}")
        print(f"   Robustness Score: {passed_tests/total_tests*100:.1f}%")
        print()
        
        # List failed tests
        failed_tests = [r for r in self.results if not r["passed"]]
        if failed_tests:
            print("❌ FAILED EDGE CASES:")
            for test in failed_tests:
                print(f"   • {test['test']}: {test['details']}")
            print()
        
        # Robustness assessment
        if passed_tests == total_tests:
            print("🎯 ROBUSTNESS: ✅ EXCELLENT")
            print("   System handles all edge cases gracefully")
            print("   Ready for unpredictable real-world conditions")
        elif passed_tests >= total_tests * 0.9:
            print("🎯 ROBUSTNESS: 🟡 GOOD")
            print("   System handles most edge cases well")
            print("   Minor improvements needed for full robustness")
        else:
            print("🎯 ROBUSTNESS: ❌ NEEDS IMPROVEMENT")
            print("   System vulnerable to edge cases")
            print("   Significant robustness improvements needed")
        
        print("\n" + "=" * 60)

async def main():
    """Run edge case validation"""
    validator = EdgeCaseValidator()
    
    # Run all edge case tests
    validator.test_malformed_input_handling()
    validator.test_extreme_memory_loads()
    validator.test_rapid_state_changes()
    validator.test_memory_pressure()
    validator.test_concurrent_race_conditions()
    await validator.test_invalid_langgraph_states()
    validator.test_extreme_hover_durations()
    
    # Print summary
    validator.print_edge_case_summary()

if __name__ == "__main__":
    asyncio.run(main())