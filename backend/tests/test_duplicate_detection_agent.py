"""
test_duplicate_detection_agent.py

Comprehensive test suite for DuplicateDetectionAgent in Milestone 3 Phase 2.
Tests all scenarios:
  1. Confirmed Duplicate (High Similarity >= 85%)
  2. Potential Duplicate (Moderate Similarity 70-84%)
  3. Unique Defect (Low Similarity < 70%)
  4. Empty Historical Knowledge Base (RAG returns empty)
  5. Multi-Factor Breakdown (Vector sim, Exception, Component, Failure point, Keyword overlap)
  6. Ranking and Top 3 Candidate Truncation
  7. Storage-Agnostic Similarity Consumption
  8. Context Immutability & Agent Independence
  9. Decision Process and Evidence Logging
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents.duplicate_detection_agent import DuplicateDetectionAgent
from models.agent_outputs import (
    SubmissionData,
    TriageOutput,
    LogAnalysisOutput,
    DuplicateCandidate,
    MatchingFactors,
)
from models.analysis_context import AnalysisContext


def get_base_context():
    return AnalysisContext(
        submission=SubmissionData(
            title="NullPointerException in OrderService.checkout",
            description="Users encounter crash when clicking checkout button with empty cart.",
            stack_trace=(
                'Exception in thread "main" java.lang.NullPointerException: cart cannot be null\n'
                '\tat com.ecommerce.order.OrderService.checkout(OrderService.java:142)\n'
                '\tat com.ecommerce.web.CheckoutController.processOrder(CheckoutController.java:55)'
            ),
        ),
        triage=TriageOutput(
            affected_component="Backend / Order Management",
            severity="Critical",
            priority="P1",
            confidence=0.90,
            reasoning="Rule matched checkout NullPointerException",
            decision_process="1. Rule matched checkout",
            evidence_used=["Keyword: checkout"],
        ),
        log_analysis=LogAnalysisOutput(
            language="Java",
            exception_type="java.lang.NullPointerException",
            error_message="cart cannot be null",
            failure_point="com.ecommerce.order.OrderService.checkout(OrderService.java:142)",
            class_name="com.ecommerce.order.OrderService",
            method_name="checkout",
            line_number=142,
            package="com.ecommerce.order",
            framework="Spring Boot",
            code_path=[
                "com.ecommerce.order.OrderService.checkout(OrderService.java:142)",
                "com.ecommerce.web.CheckoutController.processOrder(CheckoutController.java:55)",
            ],
            decision_process="1. Extracted Java stack trace",
            evidence_used=["Exception: NullPointerException"],
        ),
    )


def test_confirmed_duplicate_high_similarity():
    agent = DuplicateDetectionAgent()
    context = get_base_context()
    
    context.historical_bugs = [
        {
            "bug_id": "ORDER-401",
            "project": "ECommerce",
            "summary": "NullPointerException during OrderService checkout with empty cart",
            "severity": "S1 - Critical",
            "similarity": 0.92,
            "resolution": "Added null check for cart items before checkout processing.",
            "category": "Backend / Order Management",
            "exception_type": "java.lang.NullPointerException",
            "failing_class": "com.ecommerce.order.OrderService",
            "failing_method": "checkout",
        }
    ]
    
    output, duration = agent.run(context)
    
    assert output.status == "Completed"
    assert output.is_duplicate is True
    assert output.classification_verdict == "Confirmed Duplicate"
    assert output.primary_duplicate_id == "ORDER-401"
    assert output.similarity_score >= 80  # Confirmed duplicate threshold is 80 if there are supporting factors
    assert len(output.duplicate_candidates) == 1
    
    candidate = output.duplicate_candidates[0]
    assert candidate.bug_id == "ORDER-401"
    assert candidate.similarity >= 80
    assert candidate.matching_factors.exception_match is True
    assert candidate.matching_factors.component_match is True
    assert candidate.matching_factors.failure_point_match is True
    assert candidate.matching_factors.vector_similarity == 92
    assert any("Method/Class Overlap" in r or "Exception Match" in r for r in candidate.matching_reasons)
    print("  test_confirmed_duplicate_high_similarity: PASSED")


def test_potential_duplicate_moderate_similarity():
    agent = DuplicateDetectionAgent()
    context = get_base_context()
    
    context.historical_bugs = [
        {
            "bug_id": "ORDER-205",
            "project": "ECommerce",
            "summary": "Payment processing failure on empty checkout session",
            "severity": "S2 - Major",
            "similarity": 0.74,
            "resolution": "Checked session state before initiating payment gateway call.",
            "category": "Backend / Order Management",
            "exception_type": "java.lang.IllegalStateException",
            "failing_class": "com.ecommerce.order.PaymentService",
        }
    ]
    
    output, duration = agent.run(context)
    
    assert output.status == "Completed"
    assert output.is_duplicate is False  # Potential duplicates are flagged as Potential, not automatic Confirmed
    assert output.classification_verdict == "Potential Duplicate"
    assert output.primary_duplicate_id == "ORDER-205"
    assert 60 <= output.similarity_score < 80  # Between 60 and 80 is potential duplicate
    assert len(output.duplicate_candidates) == 1
    print("  test_potential_duplicate_moderate_similarity: PASSED")


def test_unique_defect_low_similarity():
    agent = DuplicateDetectionAgent()
    context = get_base_context()
    
    context.historical_bugs = [
        {
            "bug_id": "AUTH-101",
            "project": "ECommerce",
            "summary": "OAuth login timeout on slow network connection",
            "severity": "S3 - Medium",
            "similarity": 0.35,
            "resolution": "Increased HTTP socket timeout to 10 seconds.",
            "category": "Authentication / Security",
        }
    ]
    
    output, duration = agent.run(context)
    
    assert output.status == "Completed"
    assert output.is_duplicate is False
    assert output.classification_verdict == "Unique Defect"
    assert output.primary_duplicate_id is None
    assert output.similarity_score < 60  # Under 60 is unique defect
    assert len(output.duplicate_candidates) == 1
    assert output.duplicate_candidates[0].bug_id == "AUTH-101"
    assert output.duplicate_candidates[0].similarity < 60
    print("  test_unique_defect_low_similarity: PASSED")


def test_empty_historical_bugs():
    agent = DuplicateDetectionAgent()
    context = get_base_context()
    context.historical_bugs = []
    
    output, duration = agent.run(context)
    
    assert output.status == "Completed"
    assert output.is_duplicate is False
    assert output.classification_verdict == "Unique Defect"
    assert output.primary_duplicate_id is None
    assert output.similarity_score == 0.0
    assert len(output.duplicate_candidates) == 0
    assert "0 historical matches" in output.decision_process or "unique" in output.decision_process.lower()
    print("  test_empty_historical_bugs: PASSED")


def test_top_3_candidates_ranking():
    agent = DuplicateDetectionAgent()
    context = get_base_context()
    
    # Provide 6 historical bugs
    context.historical_bugs = [
        {
            "bug_id": f"BUG-{i}",
            "project": "Core",
            "summary": f"Bug {i} checkout cart processing",
            "severity": "S2",
            "similarity": round(0.50 + i * 0.08, 2),
        }
        for i in range(6)
    ]
    
    output, duration = agent.run(context)
    
    assert output.status == "Completed"
    # Should only return top 3 candidates in output
    assert len(output.duplicate_candidates) <= 3
    # First candidate should have the highest similarity
    for i in range(len(output.duplicate_candidates) - 1):
        assert output.duplicate_candidates[i].similarity >= output.duplicate_candidates[i + 1].similarity
    print("  test_top_3_candidates_ranking: PASSED")


def test_agent_independence_does_not_mutate_context():
    agent = DuplicateDetectionAgent()
    context = get_base_context()
    
    orig_triage_severity = context.triage.severity
    orig_log_class = context.log_analysis.class_name
    
    context.historical_bugs = [
        {
            "bug_id": "BUG-999",
            "project": "Core",
            "summary": "Null pointer in checkout",
            "severity": "S3",
            "similarity": 0.88,
        }
    ]
    
    output, duration = agent.run(context)
    
    # Verify previous agents' outputs remain completely unmutated
    assert context.triage.severity == orig_triage_severity
    assert context.log_analysis.class_name == orig_log_class
    assert output.is_duplicate is True
    print("  test_agent_independence_does_not_mutate_context: PASSED")


def test_explainability_and_evidence():
    agent = DuplicateDetectionAgent()
    context = get_base_context()
    
    context.historical_bugs = [
        {
            "bug_id": "CORE-777",
            "project": "Core",
            "summary": "Null pointer in OrderService checkout",
            "severity": "S1",
            "similarity": 0.90,
            "category": "Backend / Order Management",
            "exception_type": "java.lang.NullPointerException",
        }
    ]
    
    output, duration = agent.run(context)
    
    assert len(output.evidence_used) >= 2
    assert any("Vector Similarity" in e or "Similarity" in e for e in output.evidence_used)
    assert "Decision Process:" in output.decision_process or "Evaluated" in output.decision_process
    print("  test_explainability_and_evidence: PASSED")


def test_bug_id_deduplication():
    agent = DuplicateDetectionAgent()
    context = get_base_context()
    
    context.historical_bugs = [
        {
            "bug_id": "ORDER-999",
            "project": "ECommerce",
            "summary": "First chunk",
            "similarity": 0.82,
        },
        {
            "bug_id": "ORDER-999",
            "project": "ECommerce",
            "summary": "Second chunk",
            "similarity": 0.95,
        }
    ]
    
    output, duration = agent.run(context)
    
    assert output.status == "Completed"
    # Should only return 1 candidate because of deduplication
    assert len(output.duplicate_candidates) == 1
    # Should keep the one with 0.95 similarity
    assert output.duplicate_candidates[0].matching_factors.vector_similarity == 95.0
    print("  test_bug_id_deduplication: PASSED")


if __name__ == "__main__":
    print("--- Running DuplicateDetectionAgent Tests ---")
    test_confirmed_duplicate_high_similarity()
    test_potential_duplicate_moderate_similarity()
    test_unique_defect_low_similarity()
    test_empty_historical_bugs()
    test_top_3_candidates_ranking()
    test_agent_independence_does_not_mutate_context()
    test_explainability_and_evidence()
    test_bug_id_deduplication()
    print("=== All DuplicateDetectionAgent tests passed successfully! ===")
