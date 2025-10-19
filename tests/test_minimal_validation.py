#!/usr/bin/env python3
"""
MINIMAL PRODUCTION VALIDATION
Tests core functionality without external dependencies
"""

import asyncio
import time
import sys
import os
import json
from typing import Dict, Any, List

# Add paths
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

class MinimalProductionValidator:
    """Minimal validator that tests core components without external dependencies"""
    
    def __init__(self):
        self.results = []
        self.critical_failures = []
        
        print("🔥 MINIMAL PRODUCTION VALIDATION")
        print("=" * 60)
        print("Testing core components for production readiness")
        print("=" * 60)
    
    def log_result(self, test_name: str, passed: bool, details: str = "", critical: bool = False):
        status = "✅ PASS" if passed else "❌ FAIL"
        self.results.append({"test": test_name, "passed": passed, "critical": critical})
        
        if critical and not passed:
            self.critical_failures.append(test_name)
        
        print(f"{status} {test_name}")
        if details:
            print(f"    {details}")
        if critical:
            print(f"    🚨 CRITICAL TEST")
        print()
    
    def test_imports(self):
        """Test that all core modules can be imported"""
        print("📦 TEST: Core Module Imports")
        
        import_tests = [
            ("langgraph.data_integration", "DOMIntegrator"),
            ("langgraph.nodes.memory_engine", "check_memory_rules_node"),
            ("langgraph.nodes.safety_checker", "assess_safety_node"),
            ("langgraph.nodes.context_classifier", "classify_context_node"),
            ("langgraph.nodes.message_generator", "generate_contextual_message_node"),
            ("langgraph.user_preferences", "PreferenceManager"),
        ]
        
        successful_imports = 0
        
        for module_name, class_name in import_tests:
            try:
                module = __import__(module_name, fromlist=[class_name])
                getattr(module, class_name)
                successful_imports += 1
                print(f"    ✅ {module_name}.{class_name}")
            except Exception as e:
                print(f"    ❌ {module_name}.{class_name}: {e}")
        
        passed = successful_imports == len(import_tests)
        self.log_result("Core Module Imports", passed, 
                       f"{successful_imports}/{len(import_tests)} modules imported successfully", 
                       critical=True)
    
    def test_dom_integrator_basic(self):
        """Test basic DOM integrator functionality"""
        print("🖱️  TEST: DOM Integrator Basic Functionality")
        
        try:
            from langgraph.data_integration import DOMIntegrator
            
            integrator = DOMIntegrator()
            
            # Test basic operations
            test_results = []
            
            # Test 1: DOM state update
            try:
                integrator.update_dom_state({
                    "trading_data": {"ticker": "AAPL", "price": 174.35},
                    "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                })
                test_results.append("DOM state update: OK")
            except Exception as e:
                test_results.append(f"DOM state update: FAILED - {e}")
            
            # Test 2: Cursor update
            try:
                integrator.update_cursor_from_dom({
                    "x": 920, "y": 530, "timestamp": time.time()
                })
                test_results.append("Cursor update: OK")
            except Exception as e:
                test_results.append(f"Cursor update: FAILED - {e}")
            
            # Test 3: Context generation
            try:
                context = integrator.get_langgraph_context()
                if isinstance(context, dict) and "cursor_context" in context:
                    test_results.append("Context generation: OK")
                else:
                    test_results.append("Context generation: FAILED - Invalid context structure")
            except Exception as e:
                test_results.append(f"Context generation: FAILED - {e}")
            
            passed = all("OK" in result for result in test_results)
            details = "; ".join(test_results)
            
        except ImportError as e:
            passed = False
            details = f"Import failed: {e}"
        
        self.log_result("DOM Integrator Basic", passed, details, critical=True)
    
    def test_memory_engine_basic(self):
        """Test basic memory engine functionality"""
        print("🧠 TEST: Memory Engine Basic Functionality")
        
        try:
            from langgraph.nodes.memory_engine import check_memory_rules_node, build_rule_index
            
            # Test rule indexing
            test_memory = [
                {"fact": "don't sell AAPL before 30 minutes", "usage_count": 10},
                {"fact": "never buy TSLA above $300", "usage_count": 8},
                {"fact": "stop loss at 5%", "usage_count": 6}
            ]
            
            test_results = []
            
            # Test 1: Rule indexing
            try:
                rule_index = build_rule_index(test_memory)
                if isinstance(rule_index, dict) and len(rule_index) > 0:
                    test_results.append("Rule indexing: OK")
                else:
                    test_results.append("Rule indexing: FAILED - Invalid index")
            except Exception as e:
                test_results.append(f"Rule indexing: FAILED - {e}")
            
            # Test 2: Memory rule checking
            try:
                state = {
                    "context_classification": "sell_button_hover",
                    "user_memory": test_memory,
                    "ocr_context": {"ticker": "AAPL"}
                }
                
                result = check_memory_rules_node(state)
                if isinstance(result, dict) and "applicable_rules" in result:
                    test_results.append("Rule checking: OK")
                else:
                    test_results.append("Rule checking: FAILED - Invalid result")
            except Exception as e:
                test_results.append(f"Rule checking: FAILED - {e}")
            
            passed = all("OK" in result for result in test_results)
            details = "; ".join(test_results)
            
        except ImportError as e:
            passed = False
            details = f"Import failed: {e}"
        
        self.log_result("Memory Engine Basic", passed, details, critical=True)
    
    def test_safety_checker_basic(self):
        """Test basic safety checker functionality"""
        print("🛡️  TEST: Safety Checker Basic Functionality")
        
        try:
            from langgraph.nodes.safety_checker import assess_safety_node
            
            test_results = []
            
            # Test 1: Normal safety assessment
            try:
                state = {
                    "cursor_context": {"hover_duration_ms": 1000},
                    "applicable_rules": [],
                    "context_classification": "sell_button_hover"
                }
                
                result = assess_safety_node(state)
                if isinstance(result, dict) and "safety_assessment" in result:
                    test_results.append("Normal assessment: OK")
                else:
                    test_results.append("Normal assessment: FAILED - Invalid result")
            except Exception as e:
                test_results.append(f"Normal assessment: FAILED - {e}")
            
            # Test 2: Rapid clicking detection
            try:
                state = {
                    "cursor_context": {"rapid_clicking_detected": True},
                    "applicable_rules": [],
                    "context_classification": "emotional_trading_detected"
                }
                
                result = assess_safety_node(state)
                safety = result.get("safety_assessment", {})
                if safety.get("priority") == "critical":
                    test_results.append("Rapid clicking detection: OK")
                else:
                    test_results.append("Rapid clicking detection: FAILED - Not detected as critical")
            except Exception as e:
                test_results.append(f"Rapid clicking detection: FAILED - {e}")
            
            passed = all("OK" in result for result in test_results)
            details = "; ".join(test_results)
            
        except ImportError as e:
            passed = False
            details = f"Import failed: {e}"
        
        self.log_result("Safety Checker Basic", passed, details, critical=True)
    
    def test_context_classifier_basic(self):
        """Test basic context classifier functionality"""
        print("🎯 TEST: Context Classifier Basic Functionality")
        
        try:
            from langgraph.nodes.context_classifier import classify_context_node
            
            test_scenarios = [
                {
                    "name": "Sell button hover",
                    "state": {
                        "cursor_context": {"hover_target": "sell_button", "hover_duration_ms": 2000},
                        "ocr_context": {"ticker": "AAPL"}
                    },
                    "expected": "sell_button_hover"
                },
                {
                    "name": "Rapid clicking",
                    "state": {
                        "cursor_context": {"rapid_clicking_detected": True},
                        "ocr_context": {"ticker": "AAPL"}
                    },
                    "expected": "emotional_trading_detected"
                },
                {
                    "name": "Ticker hover",
                    "state": {
                        "cursor_context": {"hover_target": "ticker_display", "hover_duration_ms": 1800},
                        "ocr_context": {"ticker": "TSLA"}
                    },
                    "expected": "ticker_hover"
                }
            ]
            
            passed_scenarios = 0
            
            for scenario in test_scenarios:
                try:
                    result = classify_context_node(scenario["state"])
                    actual = result.get("context_classification", "")
                    
                    if actual == scenario["expected"]:
                        passed_scenarios += 1
                        print(f"    ✅ {scenario['name']}: {actual}")
                    else:
                        print(f"    ❌ {scenario['name']}: got {actual}, expected {scenario['expected']}")
                        
                except Exception as e:
                    print(f"    ❌ {scenario['name']}: Exception - {e}")
            
            passed = passed_scenarios == len(test_scenarios)
            details = f"{passed_scenarios}/{len(test_scenarios)} scenarios passed"
            
        except ImportError as e:
            passed = False
            details = f"Import failed: {e}"
        
        self.log_result("Context Classifier Basic", passed, details, critical=True)
    
    def test_user_preferences_basic(self):
        """Test basic user preferences functionality"""
        print("⚙️  TEST: User Preferences Basic Functionality")
        
        try:
            from langgraph.user_preferences import PreferenceManager, UserPreferences
            
            test_results = []
            
            # Test 1: Preference manager creation
            try:
                manager = PreferenceManager()
                prefs = manager.get_preferences()
                if isinstance(prefs, UserPreferences):
                    test_results.append("Preference manager: OK")
                else:
                    test_results.append("Preference manager: FAILED - Invalid preferences type")
            except Exception as e:
                test_results.append(f"Preference manager: FAILED - {e}")
            
            # Test 2: Preset application
            try:
                manager = PreferenceManager()
                manager.apply_preset("beginner")
                prefs = manager.get_preferences()
                if prefs.educational_mode:  # Beginner should have educational mode
                    test_results.append("Preset application: OK")
                else:
                    test_results.append("Preset application: FAILED - Preset not applied correctly")
            except Exception as e:
                test_results.append(f"Preset application: FAILED - {e}")
            
            passed = all("OK" in result for result in test_results)
            details = "; ".join(test_results)
            
        except ImportError as e:
            passed = False
            details = f"Import failed: {e}"
        
        self.log_result("User Preferences Basic", passed, details, critical=False)
    
    def test_performance_basic(self):
        """Test basic performance requirements"""
        print("⚡ TEST: Basic Performance Requirements")
        
        try:
            from langgraph.data_integration import DOMIntegrator
            from langgraph.nodes.memory_engine import check_memory_rules_node
            
            integrator = DOMIntegrator()
            
            # Setup
            integrator.update_dom_state({
                "trading_data": {"ticker": "AAPL", "price": 174.35},
                "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
            })
            
            # Test cursor update performance (100 updates)
            cursor_times = []
            for i in range(100):
                start = time.time()
                integrator.update_cursor_from_dom({
                    "x": 920 + i, "y": 530, "timestamp": time.time()
                })
                cursor_times.append((time.time() - start) * 1000)
            
            avg_cursor_time = sum(cursor_times) / len(cursor_times)
            max_cursor_time = max(cursor_times)
            
            # Test memory rule performance (100 lookups)
            memory_times = []
            test_memory = [{"fact": f"rule_{i}", "usage_count": i} for i in range(100)]
            
            for i in range(100):
                start = time.time()
                state = {
                    "context_classification": "sell_button_hover",
                    "user_memory": test_memory,
                    "ocr_context": {"ticker": "AAPL"}
                }
                check_memory_rules_node(state)
                memory_times.append((time.time() - start) * 1000)
            
            avg_memory_time = sum(memory_times) / len(memory_times)
            max_memory_time = max(memory_times)
            
            # Performance requirements
            cursor_ok = avg_cursor_time < 5.0 and max_cursor_time < 20.0  # Relaxed for basic test
            memory_ok = avg_memory_time < 10.0 and max_memory_time < 50.0  # Relaxed for basic test
            
            passed = cursor_ok and memory_ok
            details = f"Cursor: avg {avg_cursor_time:.2f}ms, max {max_cursor_time:.2f}ms; Memory: avg {avg_memory_time:.2f}ms, max {max_memory_time:.2f}ms"
            
        except Exception as e:
            passed = False
            details = f"Performance test failed: {e}"
        
        self.log_result("Basic Performance", passed, details, critical=True)
    
    def print_minimal_assessment(self):
        """Print minimal production assessment"""
        print("\n" + "=" * 60)
        print("🏁 MINIMAL PRODUCTION ASSESSMENT")
        print("=" * 60)
        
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
        
        if self.critical_failures:
            print(f"❌ CRITICAL FAILURES:")
            for failure in self.critical_failures:
                print(f"   • {failure}")
            print()
        
        # Assessment
        if critical_passed == len(critical_tests) and passed_tests >= total_tests * 0.9:
            print("🎯 STATUS: ✅ CORE SYSTEM READY")
            print("   All critical components working")
            print("   Ready for advanced testing")
        elif critical_passed >= len(critical_tests) * 0.8:
            print("🎯 STATUS: 🟡 NEEDS MINOR FIXES")
            print("   Most critical components working")
            print("   Fix remaining issues before production")
        else:
            print("🎯 STATUS: ❌ MAJOR ISSUES")
            print("   Critical components failing")
            print("   Significant work needed")
        
        print("\n" + "=" * 60)
        
        return critical_passed == len(critical_tests)

def main():
    """Run minimal production validation"""
    validator = MinimalProductionValidator()
    
    # Run all basic tests
    validator.test_imports()
    validator.test_dom_integrator_basic()
    validator.test_memory_engine_basic()
    validator.test_safety_checker_basic()
    validator.test_context_classifier_basic()
    validator.test_user_preferences_basic()
    validator.test_performance_basic()
    
    # Print assessment
    ready = validator.print_minimal_assessment()
    
    if ready:
        print("✅ MINIMAL VALIDATION PASSED - Ready for full testing")
        return 0
    else:
        print("❌ MINIMAL VALIDATION FAILED - Fix core issues first")
        return 1

if __name__ == "__main__":
    exit(main())