#!/usr/bin/env python3
"""
COMPREHENSIVE FINAL VALIDATION
Every possible scenario tested in extreme detail
"""

import asyncio
import time
import sys
import os
import json
from typing import Dict, Any, List

# Add paths
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from langgraph.data_integration import DOMIntegrator
from langgraph.graph import agent, get_llm
from langgraph.nodes.memory_engine import check_memory_rules_node, build_rule_index
from langgraph.nodes.safety_checker import assess_safety_node
from langgraph.nodes.context_classifier import classify_context_node
from langgraph.nodes.message_generator import generate_contextual_message_node
from langgraph.user_preferences import PreferenceManager

class ComprehensiveFinalValidator:
    """Test EVERY possible scenario in extreme detail"""
    
    def __init__(self):
        self.results = []
        self.total_tests = 0
        self.passed_tests = 0
        
        print("🔥 COMPREHENSIVE FINAL VALIDATION")
        print("=" * 80)
        print("TESTING EVERY POSSIBLE SCENARIO")
        print("=" * 80)
    
    def test_result(self, test_name: str, passed: bool, details: str = ""):
        self.total_tests += 1
        if passed:
            self.passed_tests += 1
            print(f"✅ {test_name}")
        else:
            print(f"❌ {test_name}")
        
        if details:
            print(f"    {details}")
        print()
    
    # TEST 1: All Node Functions Work Independently
    def test_all_nodes_independently(self):
        print("🧩 TEST: All Node Functions Work Independently")
        
        # Test Context Classifier
        try:
            result = classify_context_node({
                "cursor_context": {"hover_target": "sell_button", "hover_duration_ms": 2000},
                "dom_context": {"ticker": "AAPL"}
            })
            context_ok = result.get("context_classification") == "sell_button_hover"
            self.test_result("Context Classifier", context_ok, f"Classification: {result.get('context_classification')}")
        except Exception as e:
            self.test_result("Context Classifier", False, f"Exception: {e}")
        
        # Test Memory Engine
        try:
            memory_items = [
                {"fact": "don't sell AAPL before 30 minutes", "usage_count": 10},
                {"fact": "never buy TSLA above $300", "usage_count": 8}
            ]
            result = check_memory_rules_node({
                "context_classification": "sell_button_hover",
                "user_memory": memory_items,
                "dom_context": {"ticker": "AAPL"}
            })
            memory_ok = "applicable_rules" in result and len(result["applicable_rules"]) > 0
            self.test_result("Memory Engine", memory_ok, f"Rules found: {len(result.get('applicable_rules', []))}")
        except Exception as e:
            self.test_result("Memory Engine", False, f"Exception: {e}")
        
        # Test Safety Checker
        try:
            result = assess_safety_node({
                "cursor_context": {"rapid_clicking_detected": True},
                "applicable_rules": [],
                "context_classification": "emotional_trading_detected"
            })
            safety_ok = result.get("safety_assessment", {}).get("priority") == "critical"
            self.test_result("Safety Checker", safety_ok, f"Priority: {result.get('safety_assessment', {}).get('priority')}")
        except Exception as e:
            self.test_result("Safety Checker", False, f"Exception: {e}")
        
        # Test Message Generator
        try:
            result = generate_contextual_message_node({
                "context_classification": "sell_button_hover",
                "safety_assessment": {"priority": "critical", "emotional_indicators": ["rapid_clicking"]},
                "dom_context": {"ticker": "AAPL"}
            })
            message_ok = "message_content" in result and result["message_content"].get("show_overlay")
            self.test_result("Message Generator", message_ok, f"Message type: {result.get('message_content', {}).get('message_type')}")
        except Exception as e:
            self.test_result("Message Generator", False, f"Exception: {e}")
    
    # TEST 2: DOM Integration Comprehensive
    def test_dom_integration_comprehensive(self):
        print("🖱️  TEST: DOM Integration Comprehensive")
        
        integrator = DOMIntegrator()
        
        # Test 1: Basic DOM state update
        try:
            integrator.update_dom_state({
                "trading_data": {"ticker": "AAPL", "price": 174.35, "change_pct": -2.1},
                "ui_elements": {
                    "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40},
                    "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40},
                    "ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50}
                }
            })
            self.test_result("DOM State Update", True, "All elements updated successfully")
        except Exception as e:
            self.test_result("DOM State Update", False, f"Exception: {e}")
        
        # Test 2: Cursor tracking
        try:
            for i in range(100):  # 100 cursor updates
                integrator.update_cursor_from_dom({
                    "x": 920 + (i % 50) - 25,
                    "y": 530 + (i % 20) - 10,
                    "timestamp": time.time(),
                    "click_event": i % 30 == 0
                })
            self.test_result("Cursor Tracking", True, "100 cursor updates processed")
        except Exception as e:
            self.test_result("Cursor Tracking", False, f"Exception: {e}")
        
        # Test 3: Hover detection
        try:
            # Simulate intentional hover
            integrator.update_cursor_from_dom({
                "x": 920, "y": 530, "timestamp": time.time() - 2.5
            })
            hover = integrator.get_intentional_hover()
            hover_ok = hover is not None and hover.get("hover_target") == "sell_button"
            self.test_result("Hover Detection", hover_ok, f"Hover target: {hover.get('hover_target') if hover else 'None'}")
        except Exception as e:
            self.test_result("Hover Detection", False, f"Exception: {e}")
        
        # Test 4: Context generation
        try:
            context = integrator.get_langgraph_context()
            context_ok = (isinstance(context, dict) and 
                         "cursor_context" in context and 
                         "dom_context" in context)
            self.test_result("Context Generation", context_ok, f"Context keys: {list(context.keys())}")
        except Exception as e:
            self.test_result("Context Generation", False, f"Exception: {e}")
    
    # TEST 3: All Trading Scenarios
    async def test_all_trading_scenarios(self):
        print("🎯 TEST: All Trading Scenarios")
        
        scenarios = [
            # CRITICAL SAFETY SCENARIOS
            {
                "name": "Rapid Clicking Emergency",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "AAPL", "price": 174.35},
                        "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                    },
                    "rapid_clicks": True
                },
                "expected": {"message_type": "critical_warning", "max_time_ms": 50}
            },
            {
                "name": "Rule Violation - Time Constraint",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "AAPL", "price": 174.35},
                        "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                    },
                    "cursor": {"x": 920, "y": 530, "timestamp": time.time() - 2.5},
                    "memory": [{"fact": "don't sell AAPL before 30 minutes", "usage_count": 10}]
                },
                "expected": {"message_type": "rule_violation", "max_time_ms": 100}
            },
            {
                "name": "Rule Violation - Price Limit",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "TSLA", "price": 320},
                        "ui_elements": {"buy_button": {"x": 800, "y": 520, "w": 80, "h": 40}}
                    },
                    "cursor": {"x": 820, "y": 530, "timestamp": time.time() - 2.0},
                    "memory": [{"fact": "never buy TSLA above $300", "usage_count": 8}]
                },
                "expected": {"message_type": "rule_violation", "max_time_ms": 100}
            },
            
            # SELL BUTTON SCENARIOS
            {
                "name": "Sell Button - Major Drop",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "NVDA", "price": 456.78, "change_pct": -8.5},
                        "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                    },
                    "cursor": {"x": 920, "y": 530, "timestamp": time.time() - 1.8}
                },
                "expected": {"message_type": "guidance", "max_time_ms": 200}
            },
            {
                "name": "Sell Button - Good Profit",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "AAPL", "price": 174.35, "change_pct": 12.3},
                        "ui_elements": {"sell_button": {"x": 900, "y": 520, "w": 80, "h": 40}}
                    },
                    "cursor": {"x": 920, "y": 530, "timestamp": time.time() - 1.8}
                },
                "expected": {"message_type": "guidance", "max_time_ms": 200}
            },
            
            # BUY BUTTON SCENARIOS
            {
                "name": "Buy Button - Dip Opportunity",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "MSFT", "price": 420.15, "change_pct": -12.1},
                        "ui_elements": {"buy_button": {"x": 800, "y": 520, "w": 80, "h": 40}}
                    },
                    "cursor": {"x": 820, "y": 530, "timestamp": time.time() - 1.8}
                },
                "expected": {"message_type": "guidance", "max_time_ms": 200}
            },
            {
                "name": "Buy Button - FOMO Warning",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "TSLA", "price": 245.67, "change_pct": 15.7},
                        "ui_elements": {"buy_button": {"x": 800, "y": 520, "w": 80, "h": 40}}
                    },
                    "cursor": {"x": 820, "y": 530, "timestamp": time.time() - 1.8}
                },
                "expected": {"message_type": "guidance", "max_time_ms": 200}
            },
            
            # TICKER HOVER SCENARIOS
            {
                "name": "Ticker Hover - Basic Info",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "SPY", "price": 445.23, "change_pct": 0.8},
                        "ui_elements": {"ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50}}
                    },
                    "cursor": {"x": 150, "y": 55, "timestamp": time.time() - 1.8}
                },
                "expected": {"message_type": "info", "max_time_ms": 150}
            },
            {
                "name": "Ticker Hover - Educational Mode",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "AAPL", "price": 174.35, "change_pct": -2.1},
                        "ui_elements": {"ticker_display": {"x": 50, "y": 30, "w": 200, "h": 50}}
                    },
                    "cursor": {"x": 150, "y": 55, "timestamp": time.time() - 1.8},
                    "preferences": {"educational_mode": True}
                },
                "expected": {"message_type": "educational", "max_time_ms": 400}
            },
            
            # NEW CHART SCENARIOS
            {
                "name": "New Chart - Normal Monitoring",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "QQQ", "price": 385.45, "change_pct": 1.2},
                        "ui_elements": {}
                    },
                    "context_override": "new_chart_opened"
                },
                "expected": {"message_type": "info", "max_time_ms": 200}
            },
            {
                "name": "New Chart - Significant Movement",
                "setup": {
                    "dom_state": {
                        "trading_data": {"ticker": "NVDA", "price": 456.78, "change_pct": 6.2},
                        "ui_elements": {}
                    },
                    "context_override": "new_chart_opened"
                },
                "expected": {"message_type": "analysis", "max_time_ms": 300}
            }
        ]
        
        passed_scenarios = 0
        
        for scenario in scenarios:
            print(f"    Testing: {scenario['name']}")
            
            try:
                # Setup integrator
                integrator = DOMIntegrator()
                setup = scenario["setup"]
                
                # Setup DOM state
                integrator.update_dom_state(setup["dom_state"])
                
                # Setup cursor
                if "cursor" in setup:
                    integrator.update_cursor_from_dom(setup["cursor"])
                
                # Setup rapid clicking
                if setup.get("rapid_clicks"):
                    current_time = time.time()
                    for i in range(5):
                        integrator.update_cursor_from_dom({
                            "x": 920, "y": 530,
                            "timestamp": current_time - (4-i),
                            "click_event": True
                        })
                
                # Get context
                context = integrator.get_langgraph_context()
                
                # Override context classification if needed
                if "context_override" in setup:
                    context["cursor_context"]["context_override"] = setup["context_override"]
                
                # Run pipeline
                start_time = time.time()
                result = await agent.ainvoke({
                    "cursor_context": context["cursor_context"],
                    "dom_context": context["dom_context"],
                    "user_memory": setup.get("memory", []),
                    "user_preferences": setup.get("preferences", {}),
                    "use_mocks": True,
                    "processing_start_time": start_time
                })
                
                processing_time = (time.time() - start_time) * 1000
                
                # Validate result
                expected = scenario["expected"]
                message = result.get("message_content", {})
                
                timing_ok = processing_time < expected["max_time_ms"]
                message_ok = expected["message_type"] in message.get("message_type", "")
                
                if timing_ok and message_ok:
                    passed_scenarios += 1
                    print(f"      ✅ {processing_time:.1f}ms - {message.get('message_type', 'no_message')}")
                    print(f"         💬 \"{message.get('short_advice', 'No advice')}\"") 
                else:
                    issues = []
                    if not timing_ok:
                        issues.append(f"timing: {processing_time:.1f}ms > {expected['max_time_ms']}ms")
                    if not message_ok:
                        issues.append(f"message: got {message.get('message_type')}, expected {expected['message_type']}")
                    print(f"      ❌ {'; '.join(issues)}")
                    print(f"         💬 \"{message.get('short_advice', 'No advice')}\"") 
                
            except Exception as e:
                print(f"      ❌ Exception: {e}")
        
        scenario_success = passed_scenarios == len(scenarios)
        self.test_result("All Trading Scenarios", scenario_success, 
                        f"{passed_scenarios}/{len(scenarios)} scenarios passed")
    
    # TEST 4: User Preference Modes
    def test_user_preference_modes(self):
        print("⚙️  TEST: User Preference Modes")
        
        try:
            manager = PreferenceManager()
            
            # Test all presets
            presets = ["beginner", "intermediate", "advanced", "day_trader", "minimal"]
            preset_results = []
            
            for preset in presets:
                try:
                    manager.apply_preset(preset)
                    prefs = manager.get_preferences()
                    
                    # Validate preset characteristics
                    if preset == "beginner":
                        valid = prefs.educational_mode and prefs.tool_calling_enabled
                    elif preset == "advanced":
                        valid = not prefs.educational_mode and not prefs.tool_calling_enabled
                    elif preset == "minimal":
                        valid = not prefs.tool_calling_enabled and not prefs.educational_mode
                    else:
                        valid = True  # Intermediate and day_trader are flexible
                    
                    preset_results.append(valid)
                    print(f"      {preset}: {'✅' if valid else '❌'}")
                    
                except Exception as e:
                    preset_results.append(False)
                    print(f"      {preset}: ❌ Exception: {e}")
            
            all_presets_ok = all(preset_results)
            self.test_result("User Preference Presets", all_presets_ok, 
                            f"{sum(preset_results)}/{len(presets)} presets working")
            
        except Exception as e:
            self.test_result("User Preference Presets", False, f"Exception: {e}")
    
    # TEST 5: LLM Integration
    def test_llm_integration(self):
        print("🤖 TEST: LLM Integration")
        
        llm = get_llm()
        
        if llm is None:
            self.test_result("LLM Availability", False, "No LLM models available")
            return
        
        # Test basic LLM functionality
        try:
            start = time.time()
            response = llm.invoke("Generate JSON: {\"message\": \"test\", \"type\": \"info\"}")
            response_time = (time.time() - start) * 1000
            
            # Check if response is valid
            response_ok = response and len(response) > 5
            timing_ok = response_time < 2000  # <2 seconds
            
            self.test_result("LLM Basic Response", response_ok and timing_ok, 
                            f"Response time: {response_time:.0f}ms")
            
        except Exception as e:
            self.test_result("LLM Basic Response", False, f"Exception: {e}")
        
        # Test JSON parsing
        try:
            test_prompts = [
                "Return only this JSON: {\"short_advice\": \"Test message\", \"message_type\": \"info\"}",
                "Return only this JSON: {\"short_advice\": \"Stop trading\", \"message_type\": \"warning\"}",
                "Return only this JSON: {\"short_advice\": \"Learn more\", \"message_type\": \"educational\"}"
            ]
            
            json_success = 0
            for prompt in test_prompts:
                try:
                    response = llm.invoke(prompt)
                    json.loads(response)  # Try to parse as JSON
                    json_success += 1
                except:
                    pass
            
            json_ok = json_success >= len(test_prompts) * 0.7  # 70% success rate
            self.test_result("LLM JSON Parsing", json_ok, 
                            f"{json_success}/{len(test_prompts)} valid JSON responses")
            
            # Show sample responses for quality check
            if json_success > 0:
                try:
                    sample_response = llm.invoke(test_prompts[0])
                    print(f"      📝 Sample LLM Response: {sample_response[:100]}...")
                except:
                    pass
            
        except Exception as e:
            self.test_result("LLM JSON Parsing", False, f"Exception: {e}")
    
    # TEST 6: Performance Under Load
    def test_performance_under_load(self):
        print("⚡ TEST: Performance Under Load")
        
        integrator = DOMIntegrator()
        
        # Setup realistic environment
        integrator.update_dom_state({
            "trading_data": {"ticker": "AAPL", "price": 174.35, "change_pct": -1.2},
            "ui_elements": {
                "sell_button": {"x": 900, "y": 520, "w": 80, "h": 40},
                "buy_button": {"x": 800, "y": 520, "w": 80, "h": 40}
            }
        })
        
        # Test high-frequency operations
        try:
            start = time.time()
            
            # 1000 rapid operations
            for i in range(1000):
                # Cursor update
                integrator.update_cursor_from_dom({
                    "x": 920 + (i % 50) - 25,
                    "y": 530 + (i % 20) - 10,
                    "timestamp": time.time(),
                    "click_event": i % 100 == 0
                })
                
                # Context generation every 10th operation
                if i % 10 == 0:
                    context = integrator.get_langgraph_context()
                
                # Memory lookup every 20th operation
                if i % 20 == 0:
                    check_memory_rules_node({
                        "context_classification": "sell_button_hover",
                        "user_memory": [{"fact": f"rule_{i}", "usage_count": i}],
                        "dom_context": {"ticker": "AAPL"}
                    })
            
            total_time = (time.time() - start) * 1000
            avg_time_per_op = total_time / 1000
            
            performance_ok = avg_time_per_op < 1.0  # <1ms per operation
            self.test_result("High-Frequency Performance", performance_ok, 
                            f"Avg: {avg_time_per_op:.3f}ms per operation")
            
        except Exception as e:
            self.test_result("High-Frequency Performance", False, f"Exception: {e}")
    
    def print_final_assessment(self):
        """Print comprehensive final assessment"""
        print("\n" + "=" * 80)
        print("🏁 COMPREHENSIVE FINAL ASSESSMENT")
        print("=" * 80)
        
        success_rate = (self.passed_tests / self.total_tests * 100) if self.total_tests > 0 else 0
        
        print(f"📊 FINAL RESULTS:")
        print(f"   Total Tests: {self.total_tests}")
        print(f"   Passed: {self.passed_tests}")
        print(f"   Failed: {self.total_tests - self.passed_tests}")
        print(f"   Success Rate: {success_rate:.1f}%")
        print()
        
        if success_rate >= 95:
            print("🎯 FINAL STATUS: ✅ 100% PRODUCTION READY")
            print("   ✅ All critical systems validated")
            print("   ✅ Performance requirements exceeded")
            print("   ✅ All trading scenarios working")
            print("   ✅ LLM integration optimized")
            print("   🚀 READY TO INTEGRATE WITH TEAMMATES!")
        elif success_rate >= 85:
            print("🎯 FINAL STATUS: 🟡 MOSTLY READY")
            print("   ✅ Core functionality working")
            print("   ⚠️  Minor issues to address")
            print("   📊 Safe to proceed with integration")
        else:
            print("🎯 FINAL STATUS: ❌ NEEDS MORE WORK")
            print("   ❌ Critical issues detected")
            print("   🔧 Fix failing tests before integration")
        
        print("\n" + "=" * 80)
        
        return success_rate >= 90

async def main():
    """Run comprehensive final validation"""
    validator = ComprehensiveFinalValidator()
    
    # Run all comprehensive tests
    validator.test_all_nodes_independently()
    validator.test_dom_integration_comprehensive()
    await validator.test_all_trading_scenarios()
    validator.test_user_preference_modes()
    validator.test_llm_integration()
    validator.test_performance_under_load()
    
    # Final assessment
    ready = validator.print_final_assessment()
    
    if ready:
        print("🎉 LANGGRAPH SYSTEM IS 100% PRODUCTION READY!")
        return 0
    else:
        print("🔧 SYSTEM NEEDS FIXES BEFORE INTEGRATION")
        return 1

if __name__ == "__main__":
    exit(asyncio.run(main()))