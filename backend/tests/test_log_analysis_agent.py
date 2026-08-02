"""
test_log_analysis_agent.py

Standalone validation script for the Log Analysis Agent.
Tests against Java, Python, C++, generic, malformed, and missing traces.

Usage:
    cd backend
    python tests/test_log_analysis_agent.py
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents.log_analysis_agent import LogAnalysisAgent
from models.agent_outputs import SubmissionData
from models.analysis_context import AnalysisContext


TEST_CASES = [
    {
        "id": 1,
        "name": "Java NullPointerException",
        "stack_trace": (
            'Exception in thread "main" java.lang.NullPointerException: Cannot invoke "String.length()" because "username" is null\n'
            "\tat com.example.auth.UserService.validateUsername(UserService.java:45)\n"
            "\tat com.example.auth.UserService.login(UserService.java:28)\n"
            "\tat com.example.App.main(App.java:14)"
        ),
        "expected_language": "Java",
        "expected_exception": "NullPointerException",
        "expected_class": "UserService",
        "expected_method": "validateUsername",
        "expected_line": 45,
    },
    {
        "id": 2,
        "name": "Java OutOfMemoryError",
        "stack_trace": (
            "java.lang.OutOfMemoryError: Java heap space\n"
            "\tat java.util.Arrays.copyOf(Arrays.java:3210)\n"
            "\tat java.util.ArrayList.grow(ArrayList.java:265)\n"
            "\tat com.example.DataLoader.loadAll(DataLoader.java:89)"
        ),
        "expected_language": "Java",
        "expected_exception": "OutOfMemoryError",
        "expected_class": "Arrays",
        "expected_method": "copyOf",
        "expected_line": 3210,
    },
    {
        "id": 3,
        "name": "Java Caused by chain",
        "stack_trace": (
            'Exception in thread "main" java.lang.RuntimeException: Failed to init\n'
            "\tat com.example.App.main(App.java:10)\n"
            "Caused by: java.lang.ClassNotFoundException: com.missing.Driver\n"
            "\tat java.net.URLClassLoader.findClass(URLClassLoader.java:382)"
        ),
        "expected_language": "Java",
        "expected_exception": "RuntimeException",
        "expected_class": "App",
        "expected_method": "main",
        "expected_line": 10,
    },
    {
        "id": 4,
        "name": "Python TypeError",
        "stack_trace": (
            "Traceback (most recent call last):\n"
            '  File "/app/main.py", line 42, in process_data\n'
            "    result = int(value)\n"
            "TypeError: int() argument must be a string, a bytes-like object or a real number, not 'NoneType'"
        ),
        "expected_language": "Python",
        "expected_exception": "TypeError",
        "expected_method": "process_data",
        "expected_line": 42,
        "expected_class": "main",
    },
    {
        "id": 5,
        "name": "Python ConnectionRefusedError",
        "stack_trace": (
            "Traceback (most recent call last):\n"
            '  File "/srv/api/server.py", line 88, in connect_db\n'
            "    conn = psycopg2.connect(host=db_host)\n"
            '  File "/usr/lib/python3.11/site-packages/psycopg2/__init__.py", line 122, in connect\n'
            "    raise OperationalError\n"
            "ConnectionRefusedError: [Errno 111] Connection refused"
        ),
        "expected_language": "Python",
        "expected_exception": "ConnectionRefusedError",
        "expected_line": 122,
    },
    {
        "id": 6,
        "name": "C++ SIGSEGV crash",
        "stack_trace": (
            "signal 11 (SIGSEGV), address not mapped to object\n"
            "#0 0x00007f3a2c in Graphics::renderFrame() at src/graphics.cpp:142\n"
            "#1 0x00007f3a1b in Engine::tick() at src/engine.cpp:88\n"
            "#2 0x00007f3a0a in main() at src/main.cpp:12"
        ),
        "expected_language": "C++",
        "expected_exception": "SIGSEGV",
        "expected_method": "renderFrame",
        "expected_class": "Graphics",
        "expected_line": 142,
    },
    {
        "id": 7,
        "name": "C++ terminate / bad_alloc",
        "stack_trace": (
            "terminate called after throwing an instance of 'std::bad_alloc'\n"
            "#0 0x00007f in __cxa_throw()\n"
            "#1 0x00007e in Allocator::alloc() at src/alloc.cpp:55"
        ),
        "expected_language": "C++",
        "expected_exception": "std::bad_alloc",
    },
    {
        "id": 8,
        "name": "Generic error log",
        "stack_trace": "Error: Connection timed out after 30000ms at line 142",
        "expected_language": "Unknown",
        "expected_exception": "Error",
        "expected_line": 142,
    },
    {
        "id": 9,
        "name": "Malformed / truncated trace",
        "stack_trace": (
            "at com.example.Broken.method(\n"
            "  ... 15 more\n"
            "some garbage text here"
        ),
        "expected_language": "Unknown",
    },
    {
        "id": 10,
        "name": "No stack trace",
        "stack_trace": "",
        "expected_language": "Not Available",
        "expected_exception": "Not Available",
    },
    {
        "id": 11,
        "name": "Spring framework detection",
        "stack_trace": (
            'Exception in thread "main" org.springframework.beans.factory.BeanCreationException: Error creating bean\n'
            "\tat org.springframework.beans.factory.support.AbstractAutowireCapableBeanFactory.createBean(AbstractAutowireCapableBeanFactory.java:517)\n"
            "\tat com.example.App.main(App.java:15)"
        ),
        "expected_language": "Java",
        "expected_framework": "Spring",
    },
    {
        "id": 12,
        "name": "Java SQLException with Communications link failure",
        "stack_trace": (
            "java.sql.SQLException: Communications link failure\n"
            "The last packet successfully received from the server was 24 milliseconds ago.\n"
            "\tat com.mysql.cj.jdbc.exceptions.SQLError.createCommunicationsException(SQLError.java:174)\n"
            "\tat com.mysql.cj.jdbc.exceptions.SQLError.createSQLException(SQLError.java:129)\n"
            "\tat com.example.dao.UserDAO.findById(UserDAO.java:58)"
        ),
        "expected_language": "Java",
        "expected_exception": "SQLException",
        "expected_class": "SQLError",
        "expected_method": "createCommunicationsException",
        "expected_line": 174,
    },
    {
        "id": 13,
        "name": "Java SQLTimeoutException without stack frames",
        "stack_trace": "java.sql.SQLTimeoutException: Query execution exceeded timeout limit of 30000ms",
        "expected_language": "Java",
        "expected_exception": "SQLTimeoutException",
    },
    {
        "id": 14,
        "name": "Java Communications link failure standalone phrase",
        "stack_trace": "Communications link failure: Connection to database host 192.168.1.50 failed",
        "expected_language": "Java",
        "expected_exception": "Communications link failure",
    },
]


def _build_context(case: dict) -> AnalysisContext:
    return AnalysisContext(
        submission=SubmissionData(
            title="Test Bug",
            description="Test description",
            stack_trace=case.get("stack_trace", ""),
        ),
    )


def main() -> None:
    agent = LogAnalysisAgent()
    agent.initialize()

    passed = 0
    failed = 0
    total = len(TEST_CASES)

    print("=" * 72)
    print("  LOG ANALYSIS AGENT -- STANDALONE VALIDATION")
    print("=" * 72)

    for case in TEST_CASES:
        ctx = _build_context(case)
        output, elapsed = agent.run(ctx)

        checks_ok = True
        details = []

        # Explainability checks: decision_process and evidence_used MUST be populated
        if not output.decision_process or not output.decision_process.strip():
            details.append("  Explainability: decision_process is EMPTY (MISMATCH)")
            checks_ok = False
        else:
            details.append("  Explainability: decision_process populated OK")

        if not output.evidence_used or len(output.evidence_used) == 0:
            details.append("  Explainability: evidence_used is EMPTY (MISMATCH)")
            checks_ok = False
        else:
            details.append(f"  Explainability: evidence_used populated ({len(output.evidence_used)} items) OK")

        # Language check
        if "expected_language" in case:
            ok = output.language == case["expected_language"]
            details.append(f"  Language:  expected={case['expected_language']}, got={output.language} {'OK' if ok else 'MISMATCH'}")
            if not ok:
                checks_ok = False

        # Exception check
        if "expected_exception" in case:
            ok = case["expected_exception"].lower() in output.exception_type.lower()
            details.append(f"  Exception: expected contains '{case['expected_exception']}', got='{output.exception_type}' {'OK' if ok else 'MISMATCH'}")
            if not ok:
                checks_ok = False

        # Class check
        if "expected_class" in case:
            ok = output.class_name == case["expected_class"]
            details.append(f"  Class:     expected={case['expected_class']}, got={output.class_name} {'OK' if ok else 'MISMATCH'}")
            if not ok:
                checks_ok = False

        # Method check
        if "expected_method" in case:
            ok = output.method_name == case["expected_method"]
            details.append(f"  Method:    expected={case['expected_method']}, got={output.method_name} {'OK' if ok else 'MISMATCH'}")
            if not ok:
                checks_ok = False

        # Line check
        if "expected_line" in case:
            ok = output.line_number == case["expected_line"]
            details.append(f"  Line:      expected={case['expected_line']}, got={output.line_number} {'OK' if ok else 'MISMATCH'}")
            if not ok:
                checks_ok = False

        # Framework check
        if "expected_framework" in case:
            ok = output.framework == case["expected_framework"]
            details.append(f"  Framework: expected={case['expected_framework']}, got={output.framework} {'OK' if ok else 'MISMATCH'}")
            if not ok:
                checks_ok = False

        status = "PASS" if checks_ok else "FAIL"
        if checks_ok:
            passed += 1
        else:
            failed += 1

        print(f"\n[{status}] Test #{case['id']}: {case['name']}")
        for d in details:
            print(d)
        print(f"  Time:      {elapsed:.4f}s")
        if output.code_path:
            print(f"  Code path: {output.code_path[:3]}{'...' if len(output.code_path) > 3 else ''}")

    print("\n" + "=" * 72)
    print(f"  RESULTS: {passed}/{total} passed, {failed}/{total} failed")
    print("=" * 72)

    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
