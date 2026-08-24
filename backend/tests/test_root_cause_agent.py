"""
test_root_cause_agent.py

Comprehensive test suite for RootCauseAgent in Milestone 3 Phase 1.
Tests all scenarios:
  1. Full Context Synthesis (Triage + Log Analysis + Historical Bugs)
  2. NullPointer / Dereference scenario
  3. Database Connection / Timeout scenario
  4. Authentication / Authorization failure
  5. OutOfMemory / Heap exhaustion scenario
  6. Network / Connection Refused scenario
  7. Missing Stack Trace (Description & Triage only)
  8. Missing Historical Bugs (RAG returns empty)
  9. Minimal / Ambiguous Bug Input
 10. LLM Powered Synthesis (Mocked LLM)
 11. LLM Failure / Graceful Deterministic Fallback
 12. Explainability and Output Schema Integrity
"""

import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents.root_cause_agent import RootCauseAgent
from models.agent_outputs import (
    LogAnalysisOutput,
    RootCauseOutput,
    SubmissionData,
    TriageOutput,
)
from models.analysis_context import AnalysisContext


def test_full_context_synthesis():
    agent = RootCauseAgent()
    context = AnalysisContext(
        submission=SubmissionData(
            title="NullPointerException in OrderService.processOrder",
            description="Null pointer dereference when accessing customer address.",
            stack_trace="java.lang.NullPointerException: Cannot invoke String.trim() on null\n\tat com.shop.OrderService.processOrder(OrderService.java:88)",
        ),
        triage=TriageOutput(
            severity="S2 – Critical",
            priority="P1 – Highest",
            affected_component="Order Processing",
            confidence=0.88,
            reasoning="Critical flow broken by unhandled null dereference.",
        ),
        log_analysis=LogAnalysisOutput(
            language="Java",
            exception_type="NullPointerException",
            error_message="Cannot invoke String.trim() on null",
            failure_point="com.shop.OrderService.processOrder(OrderService.java:88)",
            class_name="com.shop.OrderService",
            method_name="processOrder",
            line_number=88,
            code_path=["com.shop.OrderService.processOrder(OrderService.java:88)"],
            confidence=0.92,
        ),
        historical_bugs=[
            {
                "project": "SHOP",
                "bug_id": "SHOP-102",
                "summary": "NPE when customer shipping address is missing",
                "resolution": "Added null check before calling trim()",
                "severity": "Critical",
                "similarity": 89.5,
            }
        ],
    )

    output, elapsed = agent.run(context)

    assert isinstance(output, RootCauseOutput)
    assert output.status == "Completed"
    assert "NullPointerException" in output.root_cause_hypothesis or "null" in output.root_cause_hypothesis.lower()
    assert "NullPointerException" in output.primary_indicator or "null" in output.primary_indicator.lower()
    assert output.category == "Null Pointer Dereference"
    assert output.confidence >= 0.8
    assert len(output.decision_process) > 0
    assert len(output.evidence_used) > 0
    assert len(output.supporting_historical_evidence) > 0
    assert "SHOP-102" in output.supporting_historical_evidence[0]


def test_database_timeout_scenario():
    agent = RootCauseAgent()
    context = AnalysisContext(
        submission=SubmissionData(
            title="Database query timeout on report generation",
            description="Reports fail after 30s timeout on heavy SQL queries.",
            stack_trace="java.sql.SQLTimeoutException: Query execution exceeded 30000ms\n\tat com.db.QueryRunner.execute(QueryRunner.java:120)",
        ),
        triage=TriageOutput(
            severity="S3 – Major",
            priority="P2 – High",
            affected_component="Database / Reporting",
            confidence=0.85,
            reasoning="Database operations timed out during execution.",
        ),
        log_analysis=LogAnalysisOutput(
            language="Java",
            exception_type="SQLTimeoutException",
            error_message="Query execution exceeded 30000ms",
            failure_point="com.db.QueryRunner.execute(QueryRunner.java:120)",
            confidence=0.90,
        ),
    )

    output, elapsed = agent.run(context)

    assert output.status == "Completed"
    assert output.category == "Database / SQL Execution Failure"
    assert "SQLTimeoutException" in output.root_cause_hypothesis or "database" in output.root_cause_hypothesis.lower()
    assert any("SQLTimeoutException" in ev for ev in output.evidence_used)


def test_auth_scenario():
    agent = RootCauseAgent()
    context = AnalysisContext(
        submission=SubmissionData(
            title="401 Unauthorized token expired",
            description="User session expired and JWT validation failed.",
            stack_trace="io.jsonwebtoken.ExpiredJwtException: JWT expired at 2026-08-01\n\tat com.auth.JwtFilter.doFilter(JwtFilter.java:50)",
        ),
        triage=TriageOutput(
            severity="S4 – Minor",
            priority="P3 – Medium",
            affected_component="Authentication / Security",
            confidence=0.82,
            reasoning="Authentication token rejected due to expiration.",
        ),
        log_analysis=LogAnalysisOutput(
            language="Java",
            exception_type="ExpiredJwtException",
            error_message="JWT expired",
            failure_point="com.auth.JwtFilter.doFilter(JwtFilter.java:50)",
            confidence=0.90,
        ),
    )

    output, elapsed = agent.run(context)

    assert output.status == "Completed"
    assert output.category == "Authentication & Access Control"
    assert "Jwt" in output.root_cause_hypothesis or "token" in output.root_cause_hypothesis.lower() or "auth" in output.root_cause_hypothesis.lower()


def test_oom_scenario():
    agent = RootCauseAgent()
    context = AnalysisContext(
        submission=SubmissionData(
            title="Out of memory on bulk upload",
            description="JVM crashed with java.lang.OutOfMemoryError: Java heap space",
            stack_trace="java.lang.OutOfMemoryError: Java heap space\n\tat java.util.Arrays.copyOf(Arrays.java:3210)",
        ),
        triage=TriageOutput(
            severity="S1 – Blocker",
            priority="P1 – Highest",
            affected_component="Memory Management",
            confidence=0.95,
            reasoning="Application halted due to unrecoverable memory exhaustion.",
        ),
        log_analysis=LogAnalysisOutput(
            language="Java",
            exception_type="OutOfMemoryError",
            error_message="Java heap space",
            failure_point="java.util.Arrays.copyOf(Arrays.java:3210)",
            confidence=0.95,
        ),
    )

    output, elapsed = agent.run(context)

    assert output.status == "Completed"
    assert output.category == "Memory Management & Resource Exhaustion"
    assert "OutOfMemoryError" in output.root_cause_hypothesis or "heap" in output.root_cause_hypothesis.lower()


def test_network_connection_refused_scenario():
    agent = RootCauseAgent()
    context = AnalysisContext(
        submission=SubmissionData(
            title="Connection refused to payment gateway",
            description="HttpClient fails to connect to upstream server.",
            stack_trace="java.net.ConnectException: Connection refused\n\tat java.net.PlainSocketImpl.socketConnect(Native Method)",
        ),
        triage=TriageOutput(
            severity="S2 – Critical",
            priority="P1 – Highest",
            affected_component="Payment Gateway",
            confidence=0.85,
            reasoning="Critical integration broken by connection failure.",
        ),
        log_analysis=LogAnalysisOutput(
            language="Java",
            exception_type="ConnectException",
            error_message="Connection refused",
            failure_point="java.net.PlainSocketImpl.socketConnect(Native Method)",
            confidence=0.90,
        ),
    )

    output, elapsed = agent.run(context)

    assert output.status == "Completed"
    assert output.category == "Network & I/O Communication Failure"


def test_missing_stack_trace():
    agent = RootCauseAgent()
    context = AnalysisContext(
        submission=SubmissionData(
            title="UI button does not respond on click",
            description="When users click the submit order button on checkout, nothing happens.",
            stack_trace="",
        ),
        triage=TriageOutput(
            severity="S3 – Major",
            priority="P2 – High",
            affected_component="Frontend / Checkout",
            confidence=0.75,
            reasoning="Checkout functionality is degraded.",
        ),
        log_analysis=LogAnalysisOutput(
            language="Unknown",
            exception_type="Not Available",
            error_message="Not Available",
            failure_point="Not Available",
            confidence=0.0,
        ),
    )

    output, elapsed = agent.run(context)

    assert output.status == "Completed"
    assert output.primary_indicator != ""
    assert "UI button" in output.root_cause_hypothesis or "Frontend" in output.root_cause_hypothesis or "Checkout" in output.root_cause_hypothesis
    assert any("No stack trace" in w for w in output.warnings) or any("No stack trace" in proc for proc in output.decision_process)


def test_missing_historical_bugs():
    agent = RootCauseAgent()
    context = AnalysisContext(
        submission=SubmissionData(
            title="Custom plugin error",
            description="Custom plugin threw RuntimeError",
            stack_trace="RuntimeError: Invalid state\n\tat plugin.run(plugin.py:10)",
        ),
        triage=TriageOutput(
            severity="S4 – Minor",
            priority="P4 – Low",
            affected_component="Plugin",
            confidence=0.70,
            reasoning="Plugin logic threw an exception.",
        ),
        log_analysis=LogAnalysisOutput(
            language="Python",
            exception_type="RuntimeError",
            error_message="Invalid state",
            failure_point="plugin.run(plugin.py:10)",
            confidence=0.85,
        ),
        historical_bugs=[],
    )

    output, elapsed = agent.run(context)

    assert output.status == "Completed"
    assert len(output.supporting_historical_evidence) == 0
    assert any("No similar historical bugs" in w for w in output.warnings) or any("No similar historical bugs" in dp for dp in output.decision_process)


def test_minimal_ambiguous_input():
    agent = RootCauseAgent()
    context = AnalysisContext(
        submission=SubmissionData(
            title="Broken",
            description="It is broken",
            stack_trace="",
        ),
    )

    output, elapsed = agent.run(context)

    assert output.status == "Completed"
    assert output.confidence < 0.6
    assert len(output.warnings) > 0


def test_mocked_llm_synthesis():
    agent = RootCauseAgent()
    context = AnalysisContext(
        submission=SubmissionData(
            title="NPE in UserService",
            description="Null pointer dereference",
            stack_trace="java.lang.NullPointerException\n\tat com.User.get(User.java:10)",
        ),
        triage=TriageOutput(
            severity="S2 – Critical",
            priority="P1 – Highest",
            reasoning="User service critical crash.",
            confidence=0.85,
        ),
        log_analysis=LogAnalysisOutput(
            language="Java",
            exception_type="NullPointerException",
            failure_point="com.User.get(User.java:10)",
        ),
    )

    mock_llm_response = """
    {
        "root_cause_hypothesis": "LLM diagnosed: User object is null due to uninitialized session cache.",
        "contributing_factors": ["Uninitialized cache", "Missing null validation check"],
        "supporting_historical_evidence": ["SHOP-102: Similar cache miss NPE"],
        "reasoning": "The stack trace directly correlates with missing cache initialization.",
        "decision_process": "1. Parsed LLM context\\n2. Grounded in RAG\\n3. Formulated hypothesis",
        "evidence_used": ["LLM Reasoned", "NullPointerException"]
    }
    """

    with patch("agents.root_cause_agent.is_llm_configured", return_value=True), \
         patch("agents.root_cause_agent.generate_completion", return_value=mock_llm_response):
        output, elapsed = agent.run(context)

        assert output.status == "Completed"
        assert "LLM diagnosed" in output.root_cause_hypothesis
        assert output.category == "Null Pointer Dereference"  # Authoritative
        assert output.primary_indicator == "NullPointerException"  # Authoritative
        assert len(output.contributing_factors) == 2
        assert len(output.evidence_used) >= 2


def test_llm_deterministic_authority_consistency():
    """Verify that enabling LLM only enhances the explanation and never changes category, primary_indicator, or confidence."""
    agent = RootCauseAgent()
    context = AnalysisContext(
        submission=SubmissionData(
            title="NullPointerException in OrderService.processOrder",
            description="Null pointer dereference when accessing customer address.",
            stack_trace="java.lang.NullPointerException: Cannot invoke String.trim() on null\n\tat com.shop.OrderService.processOrder(OrderService.java:88)",
        ),
        triage=TriageOutput(
            severity="S2 – Critical",
            priority="P1 – Highest",
            affected_component="Order Processing",
            confidence=0.88,
            reasoning="Critical flow broken by unhandled null dereference.",
        ),
        log_analysis=LogAnalysisOutput(
            language="Java",
            exception_type="NullPointerException",
            error_message="Cannot invoke String.trim() on null",
            failure_point="com.shop.OrderService.processOrder(OrderService.java:88)",
            class_name="com.shop.OrderService",
            method_name="processOrder",
            line_number=88,
            code_path=["com.shop.OrderService.processOrder(OrderService.java:88)"],
            confidence=0.92,
        ),
        historical_bugs=[
            {
                "project": "SHOP",
                "bug_id": "SHOP-102",
                "summary": "NPE when customer shipping address is missing",
                "resolution": "Added null check before calling trim()",
                "severity": "Critical",
                "similarity": 89.5,
            }
        ],
    )

    # 1. Deterministic Run (LLM disabled)
    with patch("agents.root_cause_agent.is_llm_configured", return_value=False):
        det_output, _ = agent.run(context)

    # 2. LLM Run (LLM enabled with mock response)
    mock_llm_response = """
    {
        "root_cause_hypothesis": "com.shop.OrderService.processOrder invoked String.trim() on a null shipping address instance.",
        "contributing_factors": ["Unvalidated optional shipping address DTO", "Missing null-safety guard in OrderService"],
        "supporting_historical_evidence": ["SHOP-102: Added null check before calling trim()"],
        "reasoning": "Detailed LLM reasoning grounded in RAG SHOP-102 and stack frame line 88.",
        "decision_process": "1. Parsed stack trace\\n2. Grounded in SHOP-102\\n3. Synthesized actionable root cause",
        "evidence_used": ["NullPointerException", "com.shop.OrderService.processOrder(OrderService.java:88)"]
    }
    """
    with patch("agents.root_cause_agent.is_llm_configured", return_value=True), \
         patch("agents.root_cause_agent.generate_completion", return_value=mock_llm_response):
        llm_output, _ = agent.run(context)

    # Core authoritative invariants MUST be identical
    assert det_output.category == llm_output.category
    assert det_output.primary_indicator == llm_output.primary_indicator
    assert det_output.confidence == llm_output.confidence
    assert det_output.status == llm_output.status


def test_llm_fallback_on_failure():
    agent = RootCauseAgent()
    context = AnalysisContext(
        submission=SubmissionData(
            title="Timeout in Gateway",
            description="Connection timed out",
            stack_trace="java.net.SocketTimeoutException: Read timed out\n\tat com.net.Client.read(Client.java:55)",
        ),
        triage=TriageOutput(
            severity="S3 – Major",
            priority="P2 – High",
            reasoning="Gateway timeout detected.",
            confidence=0.80,
        ),
        log_analysis=LogAnalysisOutput(
            language="Java",
            exception_type="SocketTimeoutException",
            failure_point="com.net.Client.read(Client.java:55)",
        ),
    )

    # When LLM returns None, agent gracefully falls back to deterministic synthesis
    with patch("agents.root_cause_agent.is_llm_configured", return_value=True), \
         patch("agents.root_cause_agent.generate_completion", return_value=None):
        output, elapsed = agent.run(context)

        assert output.status == "Completed"
        assert "SocketTimeoutException" in output.root_cause_hypothesis
        assert output.category == "Network & I/O Communication Failure"


def test_output_schema_and_explainability():
    agent = RootCauseAgent()
    context = AnalysisContext(
        submission=SubmissionData(
            title="ArrayIndexOutOfBoundsException in ArrayHelper",
            description="Index 5 out of bounds for length 5",
            stack_trace="java.lang.ArrayIndexOutOfBoundsException: Index 5 out of bounds for length 5\n\tat com.util.ArrayHelper.get(ArrayHelper.java:22)",
        ),
        triage=TriageOutput(
            severity="S4 – Minor",
            priority="P3 – Medium",
            affected_component="Utilities",
            confidence=0.80,
            reasoning="Array indexing boundary error.",
        ),
        log_analysis=LogAnalysisOutput(
            language="Java",
            exception_type="ArrayIndexOutOfBoundsException",
            failure_point="com.util.ArrayHelper.get(ArrayHelper.java:22)",
            confidence=0.90,
        ),
        historical_bugs=[
            {
                "project": "CORE",
                "bug_id": "CORE-45",
                "summary": "Off-by-one error in ArrayHelper",
                "similarity": 91.0,
            }
        ],
    )

    output, elapsed = agent.run(context)

    # Test all fields required by RootCauseOutput
    data_dict = output.model_dump()
    expected_fields = [
        "root_cause_hypothesis",
        "category",
        "primary_indicator",
        "confidence",
        "contributing_factors",
        "supporting_historical_evidence",
        "decision_process",
        "evidence_used",
        "warnings",
        "status",
    ]
    for field in expected_fields:
        assert field in data_dict, f"Field '{field}' missing from RootCauseOutput"

    assert isinstance(output.contributing_factors, list)
    assert isinstance(output.supporting_historical_evidence, list)
    assert isinstance(output.evidence_used, list)
    assert isinstance(output.warnings, list)
    assert isinstance(output.decision_process, str)


if __name__ == "__main__":
    print("Running RootCauseAgent test suite...")
    test_full_context_synthesis()
    print("  1. test_full_context_synthesis: PASSED")
    test_database_timeout_scenario()
    print("  2. test_database_timeout_scenario: PASSED")
    test_auth_scenario()
    print("  3. test_auth_scenario: PASSED")
    test_oom_scenario()
    print("  4. test_oom_scenario: PASSED")
    test_network_connection_refused_scenario()
    print("  5. test_network_connection_refused_scenario: PASSED")
    test_missing_stack_trace()
    print("  6. test_missing_stack_trace: PASSED")
    test_missing_historical_bugs()
    print("  7. test_missing_historical_bugs: PASSED")
    test_minimal_ambiguous_input()
    print("  8. test_minimal_ambiguous_input: PASSED")
    test_mocked_llm_synthesis()
    print("  9. test_mocked_llm_synthesis: PASSED")
    test_llm_deterministic_authority_consistency()
    print(" 10. test_llm_deterministic_authority_consistency: PASSED")
    test_llm_fallback_on_failure()
    print(" 11. test_llm_fallback_on_failure: PASSED")
    test_output_schema_and_explainability()
    print(" 12. test_output_schema_and_explainability: PASSED")
    print("\nAll 12 RootCauseAgent unit tests passed successfully!")
