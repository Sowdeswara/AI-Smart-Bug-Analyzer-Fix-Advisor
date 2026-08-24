import os
import sys

# Prepend the backend directory to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config import settings
from services.llm_service import get_configured_provider, is_llm_configured, generate_completion

def run_diagnostic():
    print("--- Diagnostics ---")
    print(f"GEMINI_API_KEY: {'configured' if settings.GEMINI_API_KEY else 'missing'}")
    print(f"LLM_PROVIDER: {settings.LLM_PROVIDER}")
    print(f"LLM_MODEL: {settings.LLM_MODEL}")
    
    provider = get_configured_provider()
    configured = is_llm_configured()
    print(f"Detected provider: {provider}")
    print(f"is_llm_configured: {configured}")
    
    if provider == "gemini":
        print("\n--- Testing Gemini Connection ---")
        try:
            res = generate_completion("Return exactly: GEMINI_CONNECTION_TEST_OK")
            if res:
                print("Gemini request: SUCCESS")
                print(f"Response received: {res}")
            else:
                print("Gemini request: FAILED (Returned None)")
        except Exception as e:
            print(f"Gemini request: FAILED")
            print(f"Error: {type(e).__name__}: {e}")

if __name__ == "__main__":
    run_diagnostic()
