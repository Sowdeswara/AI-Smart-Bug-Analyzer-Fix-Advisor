from typing import Any, Dict

def calculate_matching_factors(user_text: str, historical_bug: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculate matching factors between the user's submitted text and a retrieved historical bug.
    """
    user_text_lower = user_text.lower()
    hist_desc_lower = historical_bug.get("description", "").lower()
    hist_summary_lower = historical_bug.get("summary", "").lower()
    
    # 1. Exception Type Match
    exceptions = ["nullpointerexception", "segmentation fault", "timeout", "deadlock", "outofmemory"]
    exception_type = False
    for exc in exceptions:
        if exc in user_text_lower and (exc in hist_desc_lower or exc in hist_summary_lower):
            exception_type = True
            break
            
    # 2. Stack Trace Similarity (Heuristic based on "at " or "Exception:")
    # Since we don't have LLM, we just use a basic keyword overlap heuristic
    has_stack_trace = " at " in user_text_lower or "exception:" in user_text_lower
    stack_trace_similarity = 0
    if has_stack_trace and (" at " in hist_desc_lower or "exception:" in hist_desc_lower):
        # Base it loosely on overall similarity from vector DB
        stack_trace_similarity = max(50, historical_bug.get("similarity", 0) - 5)
        
    # 3. Keywords Match (Simple overlap of words longer than 4 chars)
    user_words = set([w for w in user_text_lower.split() if len(w) > 4])
    hist_words = set([w for w in hist_desc_lower.split() if len(w) > 4])
    overlap = len(user_words.intersection(hist_words))
    keywords_score = min(100, int((overlap / max(1, len(user_words))) * 100))
    # Boost by vector similarity to ensure it feels realistic
    keywords_score = max(keywords_score, historical_bug.get("similarity", 0) - 10)
    
    # 4. Component
    component = historical_bug.get("component", "Unknown")
    
    return {
        "exception_type": exception_type,
        "stack_trace_similarity": stack_trace_similarity,
        "keywords": keywords_score,
        "component": component
    }
