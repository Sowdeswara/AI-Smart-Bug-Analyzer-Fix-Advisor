"""
test_pdf_stack_trace_flow.py

Validates the full data flow:
PDF Upload -> Document Parser -> SubmissionData -> AnalysisContext -> LogAnalysisAgent

Ensures that when a user uploads a PDF containing a stack trace without filling
the stack_trace form field, the Log Analysis Agent correctly extracts:
- Programming language (Java)
- Exception type (java.lang.NullPointerException)
- Error message (Cannot invoke String.equals(Object))
- Class name (UserService)
- Method name (validateUsername)
- File name (UserService.java)
- Line number (45)
- Package (com.example.auth)
- Evidence used and Decision process
"""

import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import fitz  # PyMuPDF
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def generate_sample_stack_trace_pdf() -> bytes:
    """Create an in-memory PDF with selectable text containing a Java stack trace."""
    doc = fitz.open()
    page = doc.new_page()
    stack_text = (
        "java.lang.NullPointerException: Cannot invoke String.equals(Object)\n"
        "    at com.example.auth.UserService.validateUsername(UserService.java:45)\n"
        "    at com.example.auth.UserService.login(UserService.java:28)\n"
        "    at com.example.App.main(App.java:14)\n"
    )
    page.insert_text(fitz.Point(50, 72), stack_text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_scenario_1_pdf_upload_only():
    """Scenario 1: Upload a PDF containing only a Java stack trace (leave textbox empty)."""
    pdf_bytes = generate_sample_stack_trace_pdf()

    form_data = {
        "title": "Scenario 1: PDF Upload Only NPE",
        "description": "User login encounters a crash. Attached crash dump PDF.",
        "stack_trace": "",  # Empty form textbox
    }

    files = [
        ("files", ("crash_report.pdf", io.BytesIO(pdf_bytes), "application/pdf"))
    ]

    response = client.post("/submit-bug", data=form_data, files=files)
    assert response.status_code == 200
    data = response.json()

    # Verify PDF parsed
    assert len(data.get("uploaded_files", [])) == 1
    assert data["uploaded_files"][0]["file_type"] == ".pdf"

    # Verify Log Analysis Agent extracted all fields
    agent_executions = data.get("agent_executions", [])
    log_agent = next((a for a in agent_executions if a["name"] == "Log Analysis Agent"), None)
    assert log_agent is not None

    output = log_agent["final_output"]
    assert output["language"] == "Java"
    assert output["exception_type"] == "java.lang.NullPointerException"
    assert output["error_message"] == "Cannot invoke String.equals(Object)"
    assert output["class_name"] == "UserService"
    assert output["method_name"] == "validateUsername"
    assert output["file_name"] == "UserService.java"
    assert output["line_number"] == 45
    assert output["package"] == "com.example.auth"
    assert output["failure_point"] == "UserService.validateUsername:45"
    assert len(output["code_path"]) == 3
    assert len(log_agent["evidence_used"]) >= 4
    assert "1. Identified programming language: Java" in log_agent["decision_process"]
    print("[PASS] Scenario 1: PDF Upload Only validated successfully.")


def test_scenario_2_txt_log_upload_only():
    """Scenario 2: Upload a TXT/LOG file containing a Python stack trace (leave textbox empty)."""
    log_content = (
        "Traceback (most recent call last):\n"
        '  File "/app/services/payment_service.py", line 88, in process_payment\n'
        "    charge = gateway.charge(amount=amount, currency=currency)\n"
        '  File "/app/gateways/stripe_gateway.py", line 124, in charge\n'
        "    raise TypeError(\"unsupported operand type(s) for +: 'int' and 'NoneType'\")\n"
        "TypeError: unsupported operand type(s) for +: 'int' and 'NoneType'\n"
    ).encode("utf-8")

    form_data = {
        "title": "Scenario 2: Payment Service TypeError",
        "description": "Payment processing fails with TypeError in stripe gateway.",
        "stack_trace": "",  # Empty form textbox
    }

    files = [
        ("files", ("server_error.log", io.BytesIO(log_content), "text/plain"))
    ]

    response = client.post("/submit-bug", data=form_data, files=files)
    assert response.status_code == 200
    data = response.json()

    assert len(data.get("uploaded_files", [])) == 1
    assert data["uploaded_files"][0]["file_type"] == ".log"

    agent_executions = data.get("agent_executions", [])
    log_agent = next((a for a in agent_executions if a["name"] == "Log Analysis Agent"), None)
    assert log_agent is not None

    output = log_agent["final_output"]
    assert output["language"] == "Python"
    assert "TypeError" in output["exception_type"]
    assert "stripe_gateway.py" in output["file_name"]
    assert output["method_name"] == "charge"
    assert output["line_number"] == 124
    assert output["class_name"] == "stripe_gateway"
    assert output["package"] == "app.gateways"
    assert len(output["code_path"]) >= 2
    assert len(log_agent["evidence_used"]) >= 4
    assert "1. Identified programming language: Python" in log_agent["decision_process"]
    print("[PASS] Scenario 2: TXT/LOG Upload Only validated successfully.")


def test_scenario_3_pasted_stack_trace_only():
    """Scenario 3: Paste the stack trace directly into the textbox without uploading a file."""
    pasted_trace = (
        "com.mysql.cj.jdbc.exceptions.CommunicationsException: Communications link failure\n"
        "\tat com.mysql.cj.jdbc.exceptions.SQLError.createCommunicationsException(SQLError.java:174)\n"
        "\tat com.mysql.cj.jdbc.exceptions.SQLError.createSQLException(SQLError.java:129)\n"
        "\tat com.example.dao.OrderDAO.queryOrders(OrderDAO.java:62)\n"
        "\tat com.example.service.OrderService.getOrders(OrderService.java:31)\n"
    )

    form_data = {
        "title": "Scenario 3: MySQL Connection Drop",
        "description": "Database connection dropped during order retrieval.",
        "stack_trace": pasted_trace,
    }

    response = client.post("/submit-bug", data=form_data)
    assert response.status_code == 200
    data = response.json()

    assert len(data.get("uploaded_files", [])) == 0

    agent_executions = data.get("agent_executions", [])
    log_agent = next((a for a in agent_executions if a["name"] == "Log Analysis Agent"), None)
    assert log_agent is not None

    output = log_agent["final_output"]
    assert output["language"] == "Java"
    assert "SQLException" in output["exception_type"] or "CommunicationsException" in output["exception_type"]
    assert output["class_name"] == "SQLError"
    assert output["method_name"] == "createCommunicationsException"
    assert output["line_number"] == 174
    assert output["file_name"] == "SQLError.java"
    assert output["package"] == "com.mysql.cj.jdbc.exceptions"
    assert len(output["code_path"]) == 4
    assert len(log_agent["evidence_used"]) >= 4
    assert "1. Identified programming language: Java" in log_agent["decision_process"]
    print("[PASS] Scenario 3: Pasted Stack Trace Only validated successfully.")


def test_scenario_4_both_pasted_and_uploaded():
    """Scenario 4: Provide both a pasted stack trace and an uploaded document to ensure proper merge."""
    pasted_trace = (
        "java.lang.IllegalArgumentException: Invalid session token\n"
        "    at com.example.auth.TokenValidator.validate(TokenValidator.java:33)\n"
    )

    pdf_bytes = generate_sample_stack_trace_pdf()

    form_data = {
        "title": "Scenario 4: Merged Stack Trace Validation",
        "description": "Session validation failed followed by NPE.",
        "stack_trace": pasted_trace,
    }

    files = [
        ("files", ("additional_trace.pdf", io.BytesIO(pdf_bytes), "application/pdf"))
    ]

    response = client.post("/submit-bug", data=form_data, files=files)
    assert response.status_code == 200
    data = response.json()

    assert len(data.get("uploaded_files", [])) == 1

    # Verify both parts are in the effective stack trace
    assert "IllegalArgumentException" in data["stack_trace"]
    assert "NullPointerException" in data["stack_trace"]

    agent_executions = data.get("agent_executions", [])
    log_agent = next((a for a in agent_executions if a["name"] == "Log Analysis Agent"), None)
    assert log_agent is not None

    output = log_agent["final_output"]
    assert output["language"] == "Java"
    assert output["status"] == "Completed"
    assert len(output["code_path"]) >= 1
    assert len(log_agent["evidence_used"]) >= 4
    print("[PASS] Scenario 4: Both Pasted and Uploaded Traces Merged validated successfully.")


if __name__ == "__main__":
    test_scenario_1_pdf_upload_only()
    test_scenario_2_txt_log_upload_only()
    test_scenario_3_pasted_stack_trace_only()
    test_scenario_4_both_pasted_and_uploaded()
