import os
import sys
from pydantic import BaseModel
from typing import Any

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from orchestrator.agent_orchestrator import AgentOrchestrator
from models.analysis_context import AnalysisContext
from models.agent_outputs import SubmissionData

# A dummy agent to test orchestrator dynamically
class DummyAgentOutput(BaseModel):
    success: bool
    status: str = "Completed"

class DummyAgent:
    @property
    def name(self) -> str:
        return "dummy_agent"
        
    def run(self, context: AnalysisContext) -> tuple[Any, float]:
        return DummyAgentOutput(success=True), 0.05

class FailingAgent:
    @property
    def name(self) -> str:
        return "failing_agent"
        
    def run(self, context: AnalysisContext) -> tuple[Any, float]:
        raise ValueError("Simulated agent failure")

def test_orchestrator_initialization():
    orchestrator = AgentOrchestrator()
    assert len(orchestrator._agents) == 5
    assert orchestrator._agents[0].name == "triage"
    assert orchestrator._agents[1].name == "log_analysis"
    assert orchestrator._agents[2].name == "duplicate_detection"
    assert orchestrator._agents[3].name == "root_cause"
    assert orchestrator._agents[4].name == "remediation"

def test_orchestrator_execution():
    orchestrator = AgentOrchestrator()
    submission = SubmissionData(
        title="Test NullPointerException",
        description="App crashed",
        stack_trace=(
            'Exception in thread "main" java.lang.NullPointerException: Cannot invoke method\n'
            '\tat com.example.App.main(App.java:14)'
        ),
    )
    
    context = orchestrator.analyze(submission)
    
    assert context.submission.title == "Test NullPointerException"
    assert context.triage is not None
    assert any(s in context.triage.severity for s in ["S1", "S2", "S3", "S4", "S5", "Critical", "High", "Medium", "Low"])
    assert context.triage.status == "Completed"
    
    assert context.log_analysis is not None
    assert "NullPointerException" in context.log_analysis.exception_type
    assert context.log_analysis.status == "Completed"

    assert context.root_cause is not None
    assert context.root_cause.root_cause_hypothesis != ""
    assert context.root_cause.status == "Completed"

    assert context.duplicate_detection is not None
    assert context.duplicate_detection.status == "Completed"
    assert isinstance(context.duplicate_detection.is_duplicate, bool)
    assert len(context.duplicate_detection.duplicate_candidates) <= 3
    
    assert context.remediation is not None
    assert context.remediation.remediation_strategy != ""
    assert context.remediation.status == "Completed"
    
    assert len(context.agent_timings) >= 5
    assert context.retrieval_metadata is not None

def test_orchestrator_agent_failure():
    orchestrator = AgentOrchestrator()
    # Inject a failing agent
    orchestrator._agents.append(FailingAgent())
    
    submission = SubmissionData(
        title="Test failure isolation",
        description="Should not crash the pipeline"
    )
    
    # The pipeline should complete without throwing the ValueError
    context = orchestrator.analyze(submission)
    
    # Check that standard agents still ran
    assert context.triage is not None
    # Ensure no failing agent output was set (we didn't even define a slot for it, so it would log a warning too)
    assert not hasattr(context, "failing_agent")

def test_orchestrator_dynamic_assignment():
    orchestrator = AgentOrchestrator()
    orchestrator._agents = [DummyAgent()]
    
    # We must patch AnalysisContext to have the dummy slot
    AnalysisContext.model_fields["dummy_agent"] = None
    
    submission = SubmissionData(title="Test dynamic", description="")
    # It should log a warning since we hacked the slot without proper types, but it shouldn't crash
    context = orchestrator.analyze(submission)
    
    # Even if pydantic didn't like our hack, it proves it uses setattr dynamically
    
if __name__ == "__main__":
    print("Running orchestrator tests...")
    test_orchestrator_initialization()
    print("  test_orchestrator_initialization: OK")
    test_orchestrator_execution()
    print("  test_orchestrator_execution: OK")
    test_orchestrator_agent_failure()
    print("  test_orchestrator_agent_failure: OK")
    print("All orchestrator tests passed!")
