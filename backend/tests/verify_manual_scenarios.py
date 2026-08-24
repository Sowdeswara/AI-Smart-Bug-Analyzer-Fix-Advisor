"""
verify_manual_scenarios.py

Executes 5 diverse manual verification scenarios against the backend API to evaluate
the Root Cause Agent's grounded output, explainability traces, confidence calculations,
and fallback logic.
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

SCENARIOS = [
    {
        "name": "Scenario 1: Java NullPointerException (Critical Backend Crash)",
        "payload": {
            "title": "NullPointerException in OrderProcessingService.completeCheckout",
            "description": "Checkout fails abruptly when customer profile lacks a billing address object.",
            "stack_trace": """java.lang.NullPointerException: Cannot invoke "com.store.Address.getZipCode()" because "billingAddress" is null
    at com.store.service.OrderProcessingService.completeCheckout(OrderProcessingService.java:112)
    at com.store.controller.CheckoutController.handlePost(CheckoutController.java:54)
    at org.springframework.web.servlet.FrameworkServlet.service(FrameworkServlet.java:880)""",
        },
    },
    {
        "name": "Scenario 2: MySQL Connection Timeout (Database Layer Failure)",
        "payload": {
            "title": "Database connection pool exhausted causing SQLTimeoutException",
            "description": "High traffic spike causes MySQL database connection timeouts during report generation.",
            "stack_trace": """java.sql.SQLTimeoutException: Timeout after 30000ms waiting for connection from pool
    at com.zaxxer.hikari.pool.HikariPool.getConnection(HikariPool.java:188)
    at com.zaxxer.hikari.HikariDataSource.getConnection(HikariDataSource.java:100)
    at com.analytics.dao.ReportDao.fetchMonthlySummary(ReportDao.java:78)""",
        },
    },
    {
        "name": "Scenario 3: Authentication / Token Validation Failure (Security & Access)",
        "payload": {
            "title": "JWT Signature Verification Failure in Auth Middleware",
            "description": "Users are intermittently rejected with 401 Unauthorized due to clock skew on expired JWT tokens.",
            "stack_trace": """Traceback (most recent call last):
  File "/app/middleware/auth_middleware.py", line 42, in process_request
    claims = jwt.decode(token, secret_key, algorithms=["HS256"])
  File "/usr/local/lib/python3.11/site-packages/jwt/api_jwt.py", line 125, in decode
    raise ExpiredSignatureError("Signature has expired")
jwt.exceptions.ExpiredSignatureError: Signature has expired""",
        },
    },
    {
        "name": "Scenario 4: Java Heap Space OutOfMemoryError (Resource Exhaustion)",
        "payload": {
            "title": "OutOfMemoryError during large CSV export batch job",
            "description": "Background worker crashing when exporting reports containing more than 500,000 rows.",
            "stack_trace": """java.lang.OutOfMemoryError: Java heap space
    at java.util.Arrays.copyOf(Arrays.java:3745)
    at java.lang.AbstractStringBuilder.ensureCapacityInternal(AbstractStringBuilder.java:172)
    at com.exporter.CsvBatchExporter.processRecords(CsvBatchExporter.java:215)
    at com.exporter.WorkerThread.run(WorkerThread.java:45)""",
        },
    },
    {
        "name": "Scenario 5: Description-Only UI / Performance Bug (No Stack Trace)",
        "payload": {
            "title": "Billing modal dropdown freezes UI on rapid clicks",
            "description": "Clicking rapidly on the country selection dropdown in the payment modal freezes the browser tab due to unbounded re-renders.",
            "stack_trace": "",
        },
    },
]


def run_all_manual_verifications():
    print("=" * 80)
    print("  RUNNING 5 COMPREHENSIVE MANUAL VERIFICATION SCENARIOS FOR ROOT CAUSE AGENT")
    print("=" * 80)

    results = []

    for i, scenario in enumerate(SCENARIOS, start=1):
        print(f"\n[{i}/5] Testing: {scenario['name']}")
        response = client.post("/submit-bug", data=scenario["payload"])
        assert response.status_code == 200, f"Failed HTTP {response.status_code}: {response.text}"

        data = response.json()
        agent_executions = data.get("agent_executions", [])
        rc_agent = next((a for a in agent_executions if "root cause" in a["name"].lower()), None)
        assert rc_agent is not None, "Root Cause Agent execution missing in response!"

        final_output = rc_agent.get("final_output", {})

        print(f"  - Status:             {rc_agent['status']}")
        print(f"  - Execution Time:     {rc_agent['execution_time_ms']} ms ({rc_agent.get('execution_time_display', '')})")
        print(f"  - Category:           {final_output.get('category')}")
        print(f"  - Primary Indicator:  {final_output.get('primary_indicator')}")
        print(f"  - Confidence:         {final_output.get('confidence') * 100 if isinstance(final_output.get('confidence'), float) else final_output.get('confidence')}%")
        print(f"  - Hypothesis:         {final_output.get('root_cause_hypothesis')}")
        print(f"  - Contributing:       {final_output.get('contributing_factors')}")
        print(f"  - Evidence Used:      {rc_agent.get('evidence_used')}")
        print(f"  - Warnings:           {rc_agent.get('warnings')}")
        print(f"  - Decision Process Preview:")
        for line in rc_agent.get("decision_process", "").split("\n"):
            if line.strip():
                print(f"      {line.strip()}")

        results.append({
            "scenario": scenario["name"],
            "category": final_output.get("category"),
            "hypothesis": final_output.get("root_cause_hypothesis"),
            "indicator": final_output.get("primary_indicator"),
            "confidence": final_output.get("confidence"),
            "contributing_factors": final_output.get("contributing_factors"),
            "evidence_used": rc_agent.get("evidence_used"),
            "warnings": rc_agent.get("warnings"),
            "decision_process": rc_agent.get("decision_process"),
            "execution_time_ms": rc_agent["execution_time_ms"],
        })

    print("\n" + "=" * 80)
    print("  ALL 5 SCENARIOS VERIFIED SUCCESSFULLY WITH FULL EXPLAINABILITY TRACES")
    print("=" * 80)
    return results


if __name__ == "__main__":
    run_all_manual_verifications()
