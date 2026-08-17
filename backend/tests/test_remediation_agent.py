"""
test_remediation_agent.py

Comprehensive test suite for RemediationAgent in Milestone 4 Phase 1.
Validates LLM primary usage, deterministic fallback, explainability, context immutability,
and confidence calculation bounds.
"""

import os
import sys
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents.remediation_agent import RemediationAgent
from models.agent_outputs import (
    SubmissionData,
    TriageOutput,
    LogAnalysisOutput,
    DuplicateDetectionOutput,
    RootCauseOutput,
    RemediationOutput,
)
from models.analysis_context import AnalysisContext

def get_base_context():
    return AnalysisContext(
        submission=SubmissionData(
            title="NullPointerException in OrderService.checkout",
            description="Crash during checkout.",
            stack_trace="java.lang.NullPointerException\n  at OrderService.checkout(OrderService.java:142)"
        ),
        triage=TriageOutput(
            affected_component="Backend / Order Management",
            severity="Critical",
            priority="P1",
            confidence=0.90,
            reasoning="Matched",
            decision_process="1",
            evidence_used=[]
        ),
        log_analysis=LogAnalysisOutput(
            language="Java",
            exception_type="java.lang.NullPointerException",
            error_message="cart cannot be null",
            failure_point="OrderService.checkout(OrderService.java:142)",
            class_name="OrderService",
            method_name="checkout",
            line_number=142,
            stack_frames=[],
            confidence=0.95,
            reasoning="Matched stack",
            decision_process="1",
            evidence_used=[]
        ),
        duplicate_detection=DuplicateDetectionOutput(
            is_duplicate=True,
            duplicate_confidence=0.925,
            primary_duplicate_id="BUG-100",
            similarity_score=92.5,
            classification_verdict="Confirmed Duplicate",
            verdict="Duplicate of BUG-100",
            duplicate_candidates=[],
            reasoning="Matched vector",
            decision_process="1",
            evidence_used=[]
        ),
        root_cause=RootCauseOutput(
            root_cause_hypothesis="Null cart object during checkout.",
            category="Null Pointer Dereference",
            primary_indicator="NullPointerException",
            contributing_factors=["Missing null validation"],
            confidence=0.85,
            supporting_historical_evidence=[],
            reasoning="Reasoning",
            decision_process="1",
            evidence_used=[],
            warnings=[]
        ),
        historical_bugs=[
            {
                "bug_id": "BUG-100",
                "summary": "NPE in checkout with empty cart",
                "resolution": "Add null check for cart.",
                "similarity": 92.5
            }
        ],
        retrieval_metadata={"query_time_ms": 10.0}
    )


@patch("agents.remediation_agent.is_llm_configured", return_value=True)
@patch("agents.remediation_agent.generate_completion")
def test_llm_success_path(mock_generate, mock_is_llm):
    agent = RemediationAgent()
    context = get_base_context()
    
    mock_generate.return_value = '''
    {
      "remediation_strategy": "Code Fix (Null Safety)",
      "proposed_fix": "Add `if (cart == null) return;`.",
      "verification_plan": "Run OrderServiceTest.",
      "prerequisites": "None",
      "potential_risks": "Could skip valid checkouts.",
      "supporting_historical_evidence": ["BUG-100 fix"],
      "warnings": []
    }
    '''
    
    output = agent.analyze(context)
    
    assert isinstance(output, RemediationOutput)
    assert output.remediation_strategy == "Code Fix (Null Safety)"
    assert output.proposed_fix == "Add `if (cart == null) return;`."
    assert output.confidence_score > 40.0
    assert "LLM Context Synthesis" in output.evidence_used
    assert output.affected_component == "Backend / Order Management"
    assert output.target_location == "OrderService.checkout(OrderService.java:142)"
    
    # Ensure context wasn't mutated
    assert context.root_cause.category == "Null Pointer Dereference"


@patch("agents.remediation_agent.is_llm_configured", return_value=False)
def test_deterministic_fallback_llm_unavailable(mock_is_llm):
    agent = RemediationAgent()
    context = get_base_context()
    
    output = agent.analyze(context)
    
    assert isinstance(output, RemediationOutput)
    assert output.remediation_strategy == "Code Fix (Null Safety)"
    assert "Add explicit null checks" in output.proposed_fix
    assert "OrderService.checkout(OrderService.java:142)" in output.proposed_fix
    assert output.confidence_score > 40.0
    assert "Deterministic Category Mapping" in output.evidence_used
    assert "Deterministic fallback may lack project-specific context" in output.potential_risks


@patch("agents.remediation_agent.is_llm_configured", return_value=True)
@patch("agents.remediation_agent.generate_completion", side_effect=Exception("API Error"))
def test_deterministic_fallback_llm_api_failure(mock_generate, mock_is_llm):
    agent = RemediationAgent()
    context = get_base_context()
    
    output = agent.analyze(context)
    
    assert isinstance(output, RemediationOutput)
    assert "Code Fix" in output.remediation_strategy
    assert "Deterministic fallback may lack project-specific context" in output.potential_risks


@patch("agents.remediation_agent.is_llm_configured", return_value=False)
def test_missing_root_cause_and_logs(mock_is_llm):
    agent = RemediationAgent()
    context = get_base_context()
    context.root_cause = None
    context.log_analysis = None
    
    output = agent.analyze(context)
    
    assert isinstance(output, RemediationOutput)
    assert output.remediation_strategy == "Code Fix"
    assert "Investigate the failure point at `Unknown`" in output.proposed_fix
    assert output.confidence_score == 68.5  # 40 (base) + 18.5 (history maxed at 20) + 10 (duplicate)


@patch("agents.remediation_agent.is_llm_configured", return_value=False)
def test_no_historical_evidence_or_duplicate(mock_is_llm):
    agent = RemediationAgent()
    context = get_base_context()
    context.historical_bugs = []
    context.duplicate_detection = None
    
    output = agent.analyze(context)
    
    assert isinstance(output, RemediationOutput)
    assert output.confidence_score == 72.0 # 40 (base) + 17 (RC 85*0.2) + 15 (log)


def test_confidence_bounds():
    agent = RemediationAgent()
    context = get_base_context()
    
    # Max out everything
    context.root_cause.confidence = 1.0 # +20
    context.historical_bugs[0]["similarity"] = 100.0 # +20
    # base(40) + rc(20) + log(15) + hist(20) + dup(10) = 105 -> bounded to 98
    
    from agents.remediation_agent import _calculate_confidence
    score, steps = _calculate_confidence(context)
    assert score == 98.0
