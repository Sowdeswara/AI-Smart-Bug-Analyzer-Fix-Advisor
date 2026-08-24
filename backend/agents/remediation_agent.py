"""
remediation_agent.py

Milestone 4 - Phase 1: Remediation Agent

Provides actionable fix recommendations based on the root cause and historical evidence.
LLM-first reasoning engine (Gemini) with a deterministic fallback.
"""

from __future__ import annotations

import logging
import json
from typing import Any, Dict, List, Optional, Tuple

from agents.base_agent import BaseAgent
from models.agent_outputs import RemediationOutput
from models.analysis_context import AnalysisContext
from services.llm_service import (
    generate_completion,
    is_llm_configured,
    parse_json_response,
)

logger = logging.getLogger("ai_bug_analyzer.remediation_agent")


def _calculate_confidence(context: AnalysisContext) -> Tuple[float, List[str]]:
    """
    Deterministically calculate confidence for the remediation plan based on available evidence.
    """
    score = 40.0
    steps = ["Base remediation confidence initialized at 40%."]

    if context.root_cause and context.root_cause.confidence > 0:
        rc_contrib = context.root_cause.confidence * 20.0
        score += rc_contrib
        steps.append(f"Added {rc_contrib:.1f}% from Root Cause confidence ({context.root_cause.confidence * 100:.1f}%).")
    
    if context.log_analysis and not context.log_analysis.failure_point.startswith("Not Available"):
        score += 15.0
        steps.append("Added 15% due to reliable identification of the failure point.")
    
    if context.historical_bugs:
        top_sim = context.historical_bugs[0].get("similarity", 0.0)
        hist_contrib = min(20.0, top_sim * 0.2)
        score += hist_contrib
        steps.append(f"Added {hist_contrib:.1f}% based on historical matching similarity.")
    
    if context.duplicate_detection and context.duplicate_detection.is_duplicate:
        score += 10.0
        steps.append("Added 10% because this issue is a confirmed or potential duplicate.")

    final_score = min(98.0, max(0.0, score))
    return final_score, steps


def _determine_fallback_strategy(context: AnalysisContext) -> Tuple[str, str, str, List[str]]:
    """
    Provide deterministic fallback remediation recommendations based on defect category.
    Returns: strategy, proposed_fix, verification_plan, supporting_evidence
    """
    category = context.root_cause.category if context.root_cause else "Unknown"
    failure_point = context.log_analysis.failure_point if context.log_analysis else "Unknown"
    
    strategy = "Code Fix"
    fix = f"Investigate the failure point at `{failure_point}` and apply appropriate defensive coding practices."
    verify = "1. Recompile the application.\n2. Run existing unit tests.\n3. Validate the fix against the submitted stack trace."
    evidence = []

    if "Null Pointer" in category:
        strategy = "Code Fix (Null Safety)"
        fix = f"Add explicit null checks before accessing object properties or invoking methods at `{failure_point}`. Consider using Optional wrappers or default fallback values if the variable is expected to be null under certain conditions."
    elif "Database" in category or "SQL" in category:
        strategy = "Database / SQL Update"
        fix = f"Review the SQL query or ORM transaction failing at `{failure_point}`. Ensure the database connection pool is correctly configured, queries are optimized, and proper exception handling is wrapped around the transaction."
    elif "Memory" in category:
        strategy = "Resource Optimization"
        fix = "Analyze the heap allocation patterns. Increase JVM heap size (e.g., -Xmx) if this is expected load, or implement pagination/batching to reduce memory footprint during processing."
        verify = "1. Run application under load.\n2. Monitor memory usage with a profiler.\n3. Verify memory usage remains stable."
    elif "Concurrency" in category:
        strategy = "Concurrency Fix"
        fix = f"Apply appropriate thread synchronization mechanisms (e.g., locks, synchronized blocks, or concurrent collections) around the shared mutable state accessed near `{failure_point}`."
    elif "Network" in category:
        strategy = "Network Resiliency"
        fix = "Implement retry mechanisms with exponential backoff for the failing network call. Ensure timeouts are appropriately configured to fail fast rather than hanging."
    elif "Auth" in category:
        strategy = "Security Configuration"
        fix = "Verify the authentication token validity and ensure the user role has the required permissions for this operation. Check identity provider configuration."
    elif "Config" in category:
        strategy = "Configuration Update"
        fix = "Update the environment variables or configuration files to include the missing required properties. Ensure dependencies are correctly packaged in the build environment."
    elif "File" in category:
        strategy = "File System Update"
        fix = "Ensure the target directory exists and the application has read/write permissions. Implement fallback logic if the file is absent."
    
    if context.historical_bugs:
        evidence.append(f"Consulted historical resolution: '{context.historical_bugs[0].get('summary', 'Unknown')}'")

    return strategy, fix, verify, evidence


class RemediationAgent(BaseAgent):
    @property
    def name(self) -> str:
        return "remediation"

    def validate_output(self, output: Any) -> bool:
        return isinstance(output, RemediationOutput)

    def analyze(self, context: AnalysisContext) -> Any:
        logger.info(f"Agent '{self.name}' starting analysis...")

        # 1. Calculate deterministic confidence
        confidence, confidence_steps = _calculate_confidence(context)

        # 2. Extract base evidence
        evidence_used = []
        if context.root_cause:
            evidence_used.append(f"Root Cause: {context.root_cause.category}")
        if context.log_analysis and not context.log_analysis.failure_point.startswith("Not Available"):
            evidence_used.append(f"Failure Point: {context.log_analysis.failure_point}")
        
        target_location = None
        if context.log_analysis and not context.log_analysis.failure_point.startswith("Not Available"):
            target_location = context.log_analysis.failure_point
            
        affected_component = context.triage.affected_component if context.triage else None

        # 3. Attempt LLM Reasoning
        if is_llm_configured():
            try:
                output = self._generate_llm_output(context, confidence, confidence_steps, target_location, affected_component, evidence_used)
                logger.info("Remediation Agent successfully generated plan via LLM reasoning.")
                return output
            except Exception as e:
                logger.error(f"LLM remediation generation failed: {str(e)}", exc_info=True)
                logger.info("Falling back to deterministic remediation engine.")
        else:
            logger.info("LLM not configured. Using deterministic remediation engine.")

        # 4. Deterministic Fallback
        return self._generate_deterministic_output(context, confidence, confidence_steps, target_location, affected_component, evidence_used)


    def _generate_llm_output(
        self, 
        context: AnalysisContext, 
        confidence: float, 
        confidence_steps: List[str],
        target_location: Optional[str],
        affected_component: Optional[str],
        base_evidence: List[str]
    ) -> RemediationOutput:
        
        prompt = self._build_llm_prompt(context)
        
        schema_format = '''
{
  "remediation_strategy": "High-level strategy category (e.g., Code Fix, Configuration Update)",
  "proposed_fix": "Recommended fix instructions. Use markdown. Do not provide a concrete patch/diff unless evidence is sufficient.",
  "verification_plan": "Steps to verify the fix.",
  "prerequisites": "Required configuration/migration, or null if none.",
  "potential_risks": "Possible regressions or side effects, or null.",
  "supporting_historical_evidence": ["Historical fix 1", "Historical fix 2"],
  "warnings": ["Warning 1"]
}'''

        system_prompt = (
            "You are an expert Principal Software Engineer analyzing a bug.\\n"
            "Your task is to provide an actionable, evidence-based remediation plan to fix the bug.\\n"
            "You MUST ground your response strictly in the provided context (Submission, Triage, Log Analysis, Root Cause, Historical Bugs).\\n"
            "Do NOT invent file paths, classes, methods, or configurations that are not present in the context.\\n"
            "Do NOT provide an arbitrary code patch unless you have enough evidence to do so safely. Provide specific files/classes/methods when reliable evidence exists.\\n"
            "Provide the response ONLY as a valid JSON object matching this schema:\\n"
            f"{schema_format}"
        )

        response_text = generate_completion(prompt=prompt, system_prompt=system_prompt, temperature=0.1)
        parsed = parse_json_response(response_text)
        
        if not parsed or "remediation_strategy" not in parsed:
            raise ValueError(f"Invalid JSON schema from LLM. Raw response: {response_text}")

        decision_steps = [
            "1. Synthesized bug context (Submission, Triage, Logs, Root Cause, Duplicate Detection).",
            f"2. LLM reasoning engine generated remediation strategy '{parsed.get('remediation_strategy')}'.",
            f"3. Derived transparent confidence score of {confidence:.1f}% based on: {' '.join(confidence_steps)}"
        ]
        
        warnings = parsed.get("warnings", [])
        if not context.log_analysis or context.log_analysis.failure_point.startswith("Not Available"):
            warnings.append("No explicit failure point available; remediation is generalized.")

        return RemediationOutput(
            remediation_strategy=parsed.get("remediation_strategy", "Code Fix"),
            proposed_fix=parsed.get("proposed_fix", "Investigate codebase based on root cause."),
            verification_plan=parsed.get("verification_plan", "Run unit tests."),
            confidence_score=confidence,
            affected_component=affected_component,
            target_location=target_location,
            prerequisites=parsed.get("prerequisites"),
            potential_risks=parsed.get("potential_risks"),
            supporting_historical_evidence=parsed.get("supporting_historical_evidence", []),
            decision_process="\\n".join(decision_steps),
            evidence_used=base_evidence + ["LLM Context Synthesis"],
            warnings=warnings,
            status="Completed"
        )


    def _build_llm_prompt(self, context: AnalysisContext) -> str:
        prompt = ["Please provide a remediation plan for the following defect:\\n"]
        
        prompt.append(f"**Submission Title:** {context.submission.title}")
        prompt.append(f"**Submission Description:** {context.submission.description}\\n")
        
        if context.triage:
            prompt.append(f"**Triage Component:** {context.triage.affected_component}")
            
        if context.log_analysis:
            prompt.append(f"**Exception Type:** {context.log_analysis.exception_type}")
            prompt.append(f"**Failure Point:** {context.log_analysis.failure_point}\\n")
            
        if context.duplicate_detection and context.duplicate_detection.is_duplicate:
            prompt.append(f"**Duplicate Status:** This is a duplicate. Primary matching ID: {context.duplicate_detection.primary_duplicate_id}\\n")
            
        if context.root_cause:
            prompt.append(f"**Root Cause Category:** {context.root_cause.category}")
            prompt.append(f"**Root Cause Hypothesis:** {context.root_cause.root_cause_hypothesis}\\n")
            
        if context.historical_bugs:
            prompt.append("**Historical Bug Evidence:**")
            for bug in context.historical_bugs[:3]:
                prompt.append(f"- ID: {bug.get('bug_id')}, Summary: {bug.get('summary')}, Resolution: {bug.get('resolution', 'Unknown')}")
        
        return "\\n".join(prompt)


    def _generate_deterministic_output(
        self, 
        context: AnalysisContext, 
        confidence: float, 
        confidence_steps: List[str],
        target_location: Optional[str],
        affected_component: Optional[str],
        base_evidence: List[str]
    ) -> RemediationOutput:
        
        strategy, fix, verify, hist_evidence = _determine_fallback_strategy(context)
        
        decision_steps = [
            "1. Synthesized bug context (Submission, Triage, Logs, Root Cause).",
            "2. Mapped root cause category to deterministic remediation strategy.",
            f"3. Derived transparent confidence score of {confidence:.1f}% based on: {' '.join(confidence_steps)}"
        ]
        
        warnings = []
        if not context.log_analysis or context.log_analysis.failure_point.startswith("Not Available"):
            warnings.append("No explicit failure point available; remediation is generalized.")
        warnings.append("Remediation generated by deterministic fallback engine.")
            
        return RemediationOutput(
            remediation_strategy=strategy,
            proposed_fix=fix,
            verification_plan=verify,
            confidence_score=confidence,
            affected_component=affected_component,
            target_location=target_location,
            prerequisites=None,
            potential_risks="Deterministic fallback may lack project-specific context. Proceed with standard regression testing.",
            supporting_historical_evidence=hist_evidence,
            decision_process="\\n".join(decision_steps),
            evidence_used=base_evidence + ["Deterministic Category Mapping"],
            warnings=warnings,
            status="Completed"
        )
