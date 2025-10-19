#!/usr/bin/env python3
"""
MASTER PRODUCTION VALIDATION RUNNER
Comprehensive system validation for production readiness
"""

import asyncio
import time
import sys
import os
from typing import Dict, Any, List

# Add paths
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from test_comprehensive_production import ComprehensiveProductionValidator
from test_edge_cases import EdgeCaseValidator

class MasterProductionValidator:
    """Master validator that runs all production tests and provides final verdict"""
    
    def __init__(self):
        self.start_time = time.time()
        self.all_results = []
        
        print("🚀 MASTER PRODUCTION VALIDATION SUITE")
        print("=" * 80)
        print("COMPREHENSIVE SYSTEM VALIDATION FOR TRADING ASSISTANT")
        print("Testing: Performance, Reliability, Robustness, Production Readiness")
        print("=" * 80)
        print()
    
    async def run_all_validations(self):
        """Run all validation suites"""
        
        # 1. Comprehensive Production Tests
        print("🔥 PHASE 1: COMPREHENSIVE PRODUCTION VALIDATION")
        print("-" * 60)
        
        production_validator = ComprehensiveProductionValidator()
        
        # Run production tests
        production_validator.test_llm_connection_performance()
        production_validator.test_memory_engine_performance()
        production_validator.test_dom_integration_realtime()
        await production_validator.test_end_to_end_scenarios()
        production_validator.test_concurrent_load()
        production_validator.test_memory_stability()
        
        # Get production results
        production_results = production_validator.results
        production_critical_failures = production_validator.critical_failures
        
        print("\n" + "=" * 60)
        print("🔥 PHASE 1 COMPLETE")
        print("=" * 60)
        
        # 2. Edge Case and Robustness Tests
        print("\n🛡️  PHASE 2: EDGE CASE & ROBUSTNESS VALIDATION")
        print("-" * 60)
        
        edge_validator = EdgeCaseValidator()
        
        # Run edge case tests
        edge_validator.test_malformed_input_handling()
        edge_validator.test_extreme_memory_loads()
        edge_validator.test_rapid_state_changes()
        edge_validator.test_memory_pressure()
        edge_validator.test_concurrent_race_conditions()
        await edge_validator.test_invalid_langgraph_states()
        edge_validator.test_extreme_hover_durations()
        
        # Get edge case results
        edge_results = edge_validator.results
        
        print("\n" + "=" * 60)
        print("🛡️  PHASE 2 COMPLETE")
        print("=" * 60)
        
        # 3. Generate Master Assessment
        self.generate_master_assessment(production_results, production_critical_failures, edge_results)
    
    def generate_master_assessment(self, production_results: List[Dict], 
                                 critical_failures: List[str], edge_results: List[Dict]):
        """Generate comprehensive master assessment"""
        
        total_time = (time.time() - self.start_time) / 60  # minutes
        
        print("\n" + "=" * 80)
        print("🏆 MASTER PRODUCTION READINESS ASSESSMENT")
        print("=" * 80)
        
        # Overall statistics
        total_production_tests = len(production_results)
        passed_production_tests = sum(1 for r in production_results if r["passed"])
        critical_tests = [r for r in production_results if r["critical"]]
        critical_passed = sum(1 for r in critical_tests if r["passed"])
        
        total_edge_tests = len(edge_results)
        passed_edge_tests = sum(1 for r in edge_results if r["passed"])
        
        print(f"📊 VALIDATION STATISTICS:")
        print(f"   Total Validation Time: {total_time:.1f} minutes")
        print(f"   Production Tests: {passed_production_tests}/{total_production_tests} passed")
        print(f"   Critical Tests: {critical_passed}/{len(critical_tests)} passed")
        print(f"   Edge Case Tests: {passed_edge_tests}/{total_edge_tests} passed")
        print(f"   Overall Success Rate: {(passed_production_tests + passed_edge_tests)/(total_production_tests + total_edge_tests)*100:.1f}%")
        print()
        
        # Performance Analysis
        timing_results = [r for r in production_results if r["timing_ms"] > 0]
        if timing_results:
            import statistics
            avg_timing = statistics.mean([r["timing_ms"] for r in timing_results])
            max_timing = max([r["timing_ms"] for r in timing_results])
            
            print(f"⚡ PERFORMANCE ANALYSIS:")
            print(f"   Average Response Time: {avg_timing:.1f}ms")
            print(f"   Peak Response Time: {max_timing:.1f}ms")
            
            # Performance grades
            if avg_timing < 100:
                perf_grade = "A+ (Excellent)"
            elif avg_timing < 500:
                perf_grade = "A (Very Good)"
            elif avg_timing < 1000:
                perf_grade = "B (Good)"
            elif avg_timing < 2000:
                perf_grade = "C (Acceptable)"
            else:
                perf_grade = "D (Needs Improvement)"
            
            print(f"   Performance Grade: {perf_grade}")
            print()
        
        # Component Health Check
        print(f"🔧 COMPONENT HEALTH CHECK:")
        
        component_health = {
            "LLM Integration": self._check_component_health(production_results, "LLM"),
            "Memory Engine": self._check_component_health(production_results, "Memory Engine"),
            "DOM Integration": self._check_component_health(production_results, "DOM"),
            "End-to-End Pipeline": self._check_component_health(production_results, "End-to-End"),
            "Concurrent Processing": self._check_component_health(production_results, "Concurrent"),
            "Memory Management": self._check_component_health(production_results, "Memory Stability"),
            "Edge Case Handling": passed_edge_tests >= total_edge_tests * 0.9
        }
        
        for component, healthy in component_health.items():
            status = "✅ HEALTHY" if healthy else "❌ ISSUES"
            print(f"   {status} {component}")
        
        print()
        
        # Critical Issues
        if critical_failures:
            print(f"🚨 CRITICAL ISSUES DETECTED:")
            for failure in critical_failures:
                print(f"   ❌ {failure}")
            print()
        
        # Production Readiness Categories
        print(f"📋 PRODUCTION READINESS CHECKLIST:")
        
        checklist = {
            "Performance Requirements": critical_passed >= len(critical_tests) * 0.9,
            "Reliability & Stability": passed_production_tests >= total_production_tests * 0.9,
            "Robustness & Edge Cases": passed_edge_tests >= total_edge_tests * 0.8,
            "Memory Management": self._check_component_health(production_results, "Memory"),
            "Concurrent Load Handling": self._check_component_health(production_results, "Concurrent"),
            "Real-Time Performance": avg_timing < 1000 if timing_results else False,
            "Critical Safety Features": len(critical_failures) == 0
        }
        
        passed_checklist = sum(1 for passed in checklist.values() if passed)
        
        for item, passed in checklist.items():
            status = "✅" if passed else "❌"
            print(f"   {status} {item}")
        
        print()
        print(f"   Checklist Score: {passed_checklist}/{len(checklist)} ({passed_checklist/len(checklist)*100:.0f}%)")
        print()
        
        # FINAL PRODUCTION VERDICT
        self._generate_final_verdict(checklist, critical_failures, 
                                   passed_production_tests, total_production_tests,
                                   passed_edge_tests, total_edge_tests)
    
    def _check_component_health(self, results: List[Dict], component_keyword: str) -> bool:
        """Check if a component is healthy based on test results"""
        component_tests = [r for r in results if component_keyword.lower() in r["test"].lower()]
        if not component_tests:
            return False
        return all(r["passed"] for r in component_tests)
    
    def _generate_final_verdict(self, checklist: Dict[str, bool], critical_failures: List[str],
                              passed_prod: int, total_prod: int, passed_edge: int, total_edge: int):
        """Generate final production readiness verdict"""
        
        print("🎯 FINAL PRODUCTION READINESS VERDICT")
        print("=" * 50)
        
        # Calculate scores
        checklist_score = sum(1 for passed in checklist.values() if passed) / len(checklist)
        production_score = passed_prod / total_prod
        robustness_score = passed_edge / total_edge
        
        # Weighted overall score
        overall_score = (
            checklist_score * 0.4 +      # 40% - Production checklist
            production_score * 0.4 +      # 40% - Production tests
            robustness_score * 0.2        # 20% - Robustness
        )
        
        print(f"📊 SCORES:")
        print(f"   Production Checklist: {checklist_score*100:.0f}%")
        print(f"   Production Tests: {production_score*100:.0f}%")
        print(f"   Robustness Tests: {robustness_score*100:.0f}%")
        print(f"   Overall Score: {overall_score*100:.0f}%")
        print()
        
        # Final verdict based on scores and critical issues
        if len(critical_failures) > 0:
            verdict = "🔴 NOT READY FOR PRODUCTION"
            reason = "Critical failures detected"
            recommendations = [
                "Fix all critical failures before production deployment",
                "Re-run validation after fixes",
                "Consider staged rollout with monitoring"
            ]
        elif overall_score >= 0.95:
            verdict = "🟢 READY FOR PRODUCTION"
            reason = "All systems performing excellently"
            recommendations = [
                "System is production-ready",
                "Deploy with confidence",
                "Monitor performance in production",
                "Set up alerting for performance degradation"
            ]
        elif overall_score >= 0.85:
            verdict = "🟡 READY WITH MONITORING"
            reason = "Good performance with minor issues"
            recommendations = [
                "Safe for production with enhanced monitoring",
                "Address non-critical issues in next iteration",
                "Set up performance alerts",
                "Plan for gradual rollout"
            ]
        elif overall_score >= 0.70:
            verdict = "🟠 NEEDS IMPROVEMENT"
            reason = "Significant issues detected"
            recommendations = [
                "Address performance and reliability issues",
                "Improve robustness for edge cases",
                "Re-validate after improvements",
                "Consider limited beta deployment"
            ]
        else:
            verdict = "🔴 NOT READY FOR PRODUCTION"
            reason = "Multiple critical issues"
            recommendations = [
                "Significant development work needed",
                "Address all major issues",
                "Complete re-validation required",
                "Do not deploy to production"
            ]
        
        print(f"🏆 VERDICT: {verdict}")
        print(f"📝 REASON: {reason}")
        print()
        print(f"💡 RECOMMENDATIONS:")
        for i, rec in enumerate(recommendations, 1):
            print(f"   {i}. {rec}")
        
        print("\n" + "=" * 80)
        
        # Return verdict for programmatic use
        return {
            "verdict": verdict,
            "overall_score": overall_score,
            "ready_for_production": "READY" in verdict and "🟢" in verdict,
            "critical_failures": critical_failures,
            "recommendations": recommendations
        }

async def main():
    """Run master production validation"""
    validator = MasterProductionValidator()
    result = await validator.run_all_validations()
    
    # Exit with appropriate code
    if result and result.get("ready_for_production"):
        print("\n✅ VALIDATION COMPLETE: SYSTEM IS PRODUCTION READY")
        sys.exit(0)
    else:
        print("\n❌ VALIDATION COMPLETE: SYSTEM NEEDS WORK BEFORE PRODUCTION")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())