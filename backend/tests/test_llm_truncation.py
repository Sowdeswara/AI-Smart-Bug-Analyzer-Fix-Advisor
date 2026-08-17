import os, sys, json
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from services.llm_service import generate_completion

prompt = """Please provide a remediation plan for the following defect:
**Submission Title:** App crashes when checking out empty cart
**Submission Description:** Whenever a user clicks checkout without adding any items to their cart, the application crashes entirely and shows a 500 error page. It should just show a warning.
"""
system_prompt = '''You are an expert Principal Software Engineer analyzing a bug.
Provide the response ONLY as a valid JSON object matching this schema:
{
  "remediation_strategy": "High-level strategy category (e.g., Code Fix, Configuration Update)",
  "proposed_fix": "Recommended fix instructions. Use markdown. Do not provide a concrete patch/diff unless evidence is sufficient.",
  "verification_plan": "Steps to verify the fix.",
  "prerequisites": "Required configuration/migration, or null if none.",
  "potential_risks": "Possible regressions or side effects, or null.",
  "supporting_historical_evidence": ["Historical fix 1", "Historical fix 2"],
  "warnings": ["Warning 1"]
}'''

res = generate_completion(prompt, system_prompt, 0.1, 2048)
print(repr(res))
