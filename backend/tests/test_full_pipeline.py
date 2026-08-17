import os
import sys
import logging
import asyncio

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config import settings
from services.llm_service import get_configured_provider, is_llm_configured
from orchestrator.agent_orchestrator import AgentOrchestrator
from models.agent_outputs import SubmissionData

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test")

def run_test():
    print(f"LLM_PROVIDER: {settings.LLM_PROVIDER}")
    print(f"GEMINI_API_KEY: {'configured' if settings.GEMINI_API_KEY else 'missing'}")
    print(f"LLM_MODEL: {settings.LLM_MODEL}")
    print(f"Detected provider: {get_configured_provider()}")

    submission = SubmissionData(
        title="App crashes when checking out empty cart",
        description="Whenever a user clicks checkout without adding any items to their cart, the application crashes entirely and shows a 500 error page. It should just show a warning.",
        stack_trace="""java.lang.NullPointerException: Cannot invoke "java.util.List.iterator()" because "this.items" is null
	at com.shop.CartService.calculateTotal(CartService.java:45)
	at com.shop.CheckoutController.processCheckout(CheckoutController.java:22)
	at org.springframework.web.servlet.mvc.method.annotation.ServletInvocableHandlerMethod.invokeAndHandle(ServletInvocableHandlerMethod.java:106)"""
    )

    orchestrator = AgentOrchestrator()
    result = orchestrator.analyze(submission)
    
    print("\n--- RESULTS ---")
    rc_warnings = result.root_cause.warnings if result.root_cause else []
    rem_warnings = result.remediation.warnings if result.remediation else []
    
    print("Root Cause warnings:", rc_warnings)
    print("Remediation warnings:", rem_warnings)
    
    # Check if the output contains the fallback warning
    if any("fallback" in w.lower() for w in rc_warnings):
        print("Root Cause LLM path: FALLBACK")
    else:
        print("Root Cause LLM path: LLM")
        
    if any("fallback" in w.lower() for w in rem_warnings):
        print("Remediation actual API path: FALLBACK")
    else:
        print("Remediation actual API path: LLM")

if __name__ == "__main__":
    run_test()
