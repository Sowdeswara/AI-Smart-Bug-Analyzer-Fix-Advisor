"""
log_analysis_agent.py

Production-ready Log Analysis Agent that extracts structured information
from stack traces, error logs, and crash dumps.

Supports:
  - Java   (at com.pkg.Class.method(File.java:42), Caused by:, SQL exceptions, exception chains)
  - Python (File "path.py", line 42, in function; Traceback)
  - C++    (signal 11 (SIGSEGV), #0 0x... GDB frames, terminate called, std::exception)
  - Generic (regex fallback for Exception/Error lines and line numbers)

Provides full agent explainability:
  - decision_process: detailed step-by-step parsing mechanics
  - evidence_used: structured evidence chips (language, exception, frames, failure point, framework)
  - warnings: parsing caveats and notifications
  - explicit reasons when values cannot be isolated

This agent is fully independent — it does not depend on the orchestrator
or any other agent.
"""

from __future__ import annotations

import re
from typing import Any, List, Optional

from agents.base_agent import BaseAgent
from models.agent_outputs import LogAnalysisOutput
from models.analysis_context import AnalysisContext


# -----------------------------------------------------------------------
# Regex patterns
# -----------------------------------------------------------------------

# Java: "at com.example.pkg.Class.method(File.java:42)" or Java 9+ "at module/pkg.Class.method(File.java:42)"
_JAVA_FRAME = re.compile(
    r"at\s+"
    r"(?:[\w.]+/)?(?P<package>[\w$.]+)\."
    r"(?P<class>[\w$]+)\."
    r"(?P<method>[\w$<>]+)"
    r"\((?P<file>[^:)]+?)(?::(?P<line>\d+))?\)"
)

# Java: "Exception in thread ... <ExceptionType>: <message>" or "Caused by: <ExceptionType>: <message>"
_JAVA_EXCEPTION = re.compile(
    r"(?:Exception in thread\s+\"[^\"]*\"\s+|Caused by:\s+)"
    r"(?P<exception>[\w$.]+(?:Exception|Error|Throwable))"
    r"(?::\s*(?P<message>[^\n]+))?"
)

# Java: standalone exception line "java.lang.NullPointerException: msg"
_JAVA_EXCEPTION_STANDALONE = re.compile(
    r"^(?P<exception>[\w$.]+(?:Exception|Error|Throwable))"
    r"(?::\s*(?P<message>[^\n]+))?$",
    re.MULTILINE,
)

# Java SQL specific exceptions & patterns
_JAVA_SQL_EXCEPTION = re.compile(
    r"(?P<exception>(?:java\.sql\.|javax\.sql\.|org\.hibernate\.|com\.mysql\.[\w.]*\.|org\.postgresql\.[\w.]*\.|oracle\.jdbc\.[\w.]*\.)?"
    r"(?:SQL(?:Exception|TimeoutException|TransientException|NonTransientException|DataException|FeatureNotSupportedException|IntegrityConstraintViolationException|SyntaxErrorException|ClientInfoException)|CommunicationsException|JDBCConnectionException|PSQLException|BatchUpdateException|DataAccessException))"
    r"(?::\s*(?P<message>[^\n]+))?",
    re.IGNORECASE,
)

_COMMUNICATIONS_LINK_FAILURE = re.compile(
    r"Communications\s+link\s+failure(?::\s*(?P<message>[^\n]+))?",
    re.IGNORECASE,
)

# Python: 'File "path.py", line 42, in func_name'
_PYTHON_FRAME = re.compile(
    r'File\s+"(?P<file>[^"]+)",\s+line\s+(?P<line>\d+)(?:,\s+in\s+(?P<func>\S+))?'
)

# Python: "ExceptionType: message" (standalone line after traceback or inline)
_PYTHON_EXCEPTION = re.compile(
    r"^(?P<exception>[A-Z]\w*(?:Error|Exception|Warning|Interrupt))"
    r"(?::\s*(?P<message>[^\n]+))?$",
    re.MULTILINE,
)

# C++: GDB-style frame "#0 0x00007f3a... in func_name (args) at file.cpp:42"
_CPP_GDB_FRAME = re.compile(
    r"#(?P<frame>\d+)\s+(?:0x[0-9a-fA-F]+\s+in\s+)?"
    r"(?P<func>[\w:~<>]+)\s*"
    r"(?:\([^)]*\)\s*)?"
    r"(?:at\s+(?P<file>[^:]+):(?P<line>\d+))?"
)

# C++: signal handler
_CPP_SIGNAL = re.compile(
    r"signal\s+(?P<signum>\d+)\s+\((?P<signal>SIG\w+)\)"
)

# C++: terminate called after throwing
_CPP_TERMINATE = re.compile(
    r"terminate called after throwing an instance of '(?P<exception>[^']+)'"
)

# Generic: "SomeError: message" or "SomeException: message"
_GENERIC_EXCEPTION = re.compile(
    r"(?P<exception>\b\w*(?:Error|Exception|Fault|Failure))\b"
    r"(?::\s*(?P<message>[^\n]+))?"
)

# Generic line number extraction
_GENERIC_LINE = re.compile(r"(?:line|Line|LINE)\s+(?P<line>\d+)")


# -----------------------------------------------------------------------
# Language detection
# -----------------------------------------------------------------------

_JAVA_KEYWORDS_RE = re.compile(
    r"\b(?:NullPointerException|OutOfMemoryError|ClassNotFoundException|"
    r"NoSuchMethodError|IllegalArgumentException|IllegalStateException|"
    r"ClassCastException|ArrayIndexOutOfBoundsException|StackOverflowError|"
    r"RuntimeException|InvocationTargetException|IndexOutOfBoundsException|"
    r"SecurityException|UnsupportedOperationException|NumberFormatException|"
    r"java\.lang\.|java\.util\.|java\.io\.|java\.net\.|java\.nio\.|"
    r"javax\.|org\.apache\.|org\.springframework\.|org\.hibernate\.)\b",
    re.IGNORECASE,
)

_CPP_KEYWORDS_RE = re.compile(
    r"\b(?:SIGSEGV|SIGABRT|SIGBUS|SIGFPE|SIGILL|std::\w+|segmentation\s+fault|core\s+dumped)\b",
    re.IGNORECASE,
)


def _detect_language(text: str) -> str:
    """
    Detect the programming language from stack trace characteristics.
    Accurately identifies Java, Python, C++, and handles Java SQL / JDBC exceptions.
    """
    if not text or not text.strip():
        return "Not Available"

    # 1. Structural frame matching (highest confidence)
    if _PYTHON_FRAME.search(text) or "traceback (most recent call last):" in text.lower():
        return "Python"

    if _CPP_GDB_FRAME.search(text) or _CPP_SIGNAL.search(text) or _CPP_TERMINATE.search(text):
        return "C++"

    if _JAVA_FRAME.search(text):
        return "Java"

    # 2. Java SQL & JDBC exception patterns
    if _JAVA_SQL_EXCEPTION.search(text) or _COMMUNICATIONS_LINK_FAILURE.search(text):
        return "Java"

    # 3. Java Exception signatures
    if _JAVA_EXCEPTION.search(text):
        return "Java"

    # 4. Specific C++ keywords (signals, memory faults, STL)
    if _CPP_KEYWORDS_RE.search(text):
        return "C++"

    # 5. Specific Java keywords & packages
    if _JAVA_KEYWORDS_RE.search(text):
        return "Java"

    if ".java:" in text:
        return "Java"

    return "Unknown"


# -----------------------------------------------------------------------
# Framework detection
# -----------------------------------------------------------------------

_FRAMEWORK_PATTERNS = {
    "Spring": re.compile(r"\borg\.springframework\b|\bspring-boot\b|\bspring-framework\b", re.I),
    "Hibernate": re.compile(r"\borg\.hibernate\b|\bhibernate\b", re.I),
    "MySQL JDBC": re.compile(r"\bcom\.mysql\.cj\.jdbc\b|\bcom\.mysql\.jdbc\b", re.I),
    "PostgreSQL JDBC": re.compile(r"\borg\.postgresql\b", re.I),
    "Django": re.compile(r"\bdjango\b", re.I),
    "Flask": re.compile(r"\bflask\b", re.I),
    "FastAPI": re.compile(r"\bfastapi\b|\bstarlette\b", re.I),
    "React": re.compile(r"\breact\b", re.I),
    "Node.js": re.compile(r"\bnode_modules\b|\bexpress\b", re.I),
    "JUnit": re.compile(r"\bjunit\b|\borg\.junit\b", re.I),
    "Qt": re.compile(r"\bQt\w+\b"),
    "Boost": re.compile(r"\bboost::\b"),
    "glibc": re.compile(r"\blibc\b|\bglibc\b", re.I),
}


def _detect_framework(text: str) -> str:
    for name, pattern in _FRAMEWORK_PATTERNS.items():
        if pattern.search(text):
            return name
    return "Not Available"


# -----------------------------------------------------------------------
# Parsers
# -----------------------------------------------------------------------

def _parse_java(text: str) -> LogAnalysisOutput:
    """Parse a Java-style stack trace with complete explainability."""
    exception_type = "Not Available: No exception signature identified"
    error_message = "Not Available: No error message in log"

    # Check for Java SQL exceptions first
    sql_match = _JAVA_SQL_EXCEPTION.search(text)
    if sql_match:
        exception_type = sql_match.group("exception")
        error_message = sql_match.group("message") or "Database operation or connection failure"
    else:
        comm_match = _COMMUNICATIONS_LINK_FAILURE.search(text)
        if comm_match:
            exception_type = "SQLException (Communications link failure)"
            error_message = comm_match.group("message") or "Communications link failure: Connection to database failed"
        else:
            for pattern in [_JAVA_EXCEPTION, _JAVA_EXCEPTION_STANDALONE]:
                match = pattern.search(text)
                if match:
                    exception_type = match.group("exception")
                    error_message = match.group("message") or "Not Available: No error message in log"
                    break

    # Extract frames
    frames = list(_JAVA_FRAME.finditer(text))
    code_path: List[str] = []
    class_name = "Not Available: No class isolated in log"
    method_name = "Not Available: No method isolated in log"
    line_number: Optional[int] = None
    file_name = "Not Available: No source file referenced"
    package = "Not Available: No package hierarchy detected"

    for frame in frames:
        pkg = frame.group("package")
        cls = frame.group("class")
        method = frame.group("method")
        fname = frame.group("file")
        ln = frame.group("line")
        code_path.append(f"{pkg}.{cls}.{method}({fname}:{ln or '?'})")

    if frames:
        first = frames[0]
        package = first.group("package")
        class_name = first.group("class")
        method_name = first.group("method")
        file_name = first.group("file")
        if first.group("line"):
            line_number = int(first.group("line"))
        failure_point = (
            f"{class_name}.{method_name}:{line_number}"
            if line_number else f"{class_name}.{method_name}"
        )
    else:
        failure_point = "Not Available: No stack frames available"

    framework = _detect_framework(text)

    # Decision steps
    decision_steps = [
        "1. Identified programming language: Java (detected via Java exception / stack frame signatures).",
        f"2. Parsed execution call hierarchy: extracted {len(frames)} stack frame(s)." if frames else "2. Parsed execution call hierarchy: no stack frames available in log.",
        f"3. Extracted exception type '{exception_type}' with message: '{error_message}'.",
        f"4. Isolated primary failure point to: '{failure_point}'.",
        f"5. Framework / library context: {framework}." if framework != "Not Available" else "5. Framework detection: standard Java runtime environment (no third-party framework detected)."
    ]

    # Evidence used
    evidence: List[str] = ["Language: Java"]
    if not exception_type.startswith("Not Available"):
        evidence.append(f"Exception: {exception_type}")
    if not error_message.startswith("Not Available"):
        clean_msg = error_message if len(error_message) <= 60 else f"{error_message[:57]}..."
        evidence.append(f"Error Message: {clean_msg}")
    if frames:
        evidence.append(f"Stack Frames: {len(frames)} extracted")
    else:
        evidence.append("Stack Frames: None available")
    if not failure_point.startswith("Not Available"):
        evidence.append(f"Failure Point: {failure_point}")
    if framework != "Not Available":
        evidence.append(f"Framework: {framework}")
    if not package.startswith("Not Available"):
        evidence.append(f"Package: {package}")

    warnings: List[str] = []
    if not frames:
        warnings.append("Stack trace contains error details but no executable stack frames.")

    return LogAnalysisOutput(
        exception_type=exception_type,
        error_message=error_message,
        failure_point=failure_point,
        class_name=class_name,
        method_name=method_name,
        line_number=line_number,
        file_name=file_name,
        package=package,
        framework=framework,
        language="Java",
        code_path=code_path,
        status="Completed",
        decision_process="\n".join(decision_steps),
        evidence_used=evidence,
        warnings=warnings,
    )


def _parse_python(text: str) -> LogAnalysisOutput:
    """Parse a Python-style traceback with complete explainability."""
    exception_type = "Not Available: No exception signature identified"
    error_message = "Not Available: No error message in log"

    match = _PYTHON_EXCEPTION.search(text)
    if match:
        exception_type = match.group("exception")
        error_message = match.group("message") or "Not Available: No error message in log"

    frames = list(_PYTHON_FRAME.finditer(text))
    code_path: List[str] = []
    method_name = "Not Available: No function isolated in log"
    line_number: Optional[int] = None
    file_name = "Not Available: No source file referenced"

    for frame in frames:
        fname = frame.group("file")
        ln = frame.group("line")
        func = frame.group("func") or "?"
        code_path.append(f"{fname}:{ln} in {func}")

    # Last frame is typically the failure point in Python tracebacks
    if frames:
        last = frames[-1]
        file_name = last.group("file")
        line_number = int(last.group("line"))
        method_name = last.group("func") or "Not Available: No function isolated in log"
        failure_point = f"{file_name}:{line_number} in {method_name}"
    else:
        failure_point = "Not Available: No stack frames available"

    # Derive class/module name from file path if possible
    class_name = "Not Available: No module isolated in log"
    if file_name != "Not Available: No source file referenced":
        base = file_name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
        if base.endswith(".py"):
            class_name = base[:-3]

    # Package from file path
    package = "Not Available: No package hierarchy detected"
    if file_name != "Not Available: No source file referenced" and ("/" in file_name or "\\" in file_name):
        parts = file_name.replace("\\", "/").split("/")
        if len(parts) >= 2:
            package = ".".join(p for p in parts[:-1] if p and not p.startswith("."))

    framework = _detect_framework(text)

    # Decision steps
    decision_steps = [
        "1. Identified programming language: Python (detected via traceback structure and Python frame pattern).",
        f"2. Parsed execution call hierarchy: extracted {len(frames)} stack frame(s)." if frames else "2. Parsed execution call hierarchy: no stack frames available in log.",
        f"3. Extracted exception type '{exception_type}' with message: '{error_message}'.",
        f"4. Isolated primary failure point (deepest frame) to: '{failure_point}'.",
        f"5. Framework / library context: {framework}." if framework != "Not Available" else "5. Framework detection: standard Python runtime (no third-party web framework detected)."
    ]

    # Evidence used
    evidence: List[str] = ["Language: Python"]
    if not exception_type.startswith("Not Available"):
        evidence.append(f"Exception: {exception_type}")
    if not error_message.startswith("Not Available"):
        clean_msg = error_message if len(error_message) <= 60 else f"{error_message[:57]}..."
        evidence.append(f"Error Message: {clean_msg}")
    if frames:
        evidence.append(f"Stack Frames: {len(frames)} extracted")
    else:
        evidence.append("Stack Frames: None available")
    if not failure_point.startswith("Not Available"):
        evidence.append(f"Failure Point: {failure_point}")
    if framework != "Not Available":
        evidence.append(f"Framework: {framework}")
    if not class_name.startswith("Not Available"):
        evidence.append(f"Module: {class_name}")

    warnings: List[str] = []
    if not frames:
        warnings.append("Traceback contains exception details but no executable stack frames.")

    return LogAnalysisOutput(
        exception_type=exception_type,
        error_message=error_message,
        failure_point=failure_point,
        class_name=class_name,
        method_name=method_name,
        line_number=line_number,
        file_name=file_name,
        package=package,
        framework=framework,
        language="Python",
        code_path=code_path,
        status="Completed",
        decision_process="\n".join(decision_steps),
        evidence_used=evidence,
        warnings=warnings,
    )


def _parse_cpp(text: str) -> LogAnalysisOutput:
    """Parse a C++-style crash dump / GDB backtrace with complete explainability."""
    exception_type = "Not Available: No signal or exception identified"
    error_message = "Not Available: No crash message in log"

    # Check for terminate / signal
    sig_match = _CPP_SIGNAL.search(text)
    if sig_match:
        exception_type = sig_match.group("signal")
        error_message = f"Signal {sig_match.group('signum')} ({sig_match.group('signal')})"

    term_match = _CPP_TERMINATE.search(text)
    if term_match:
        exception_type = term_match.group("exception")
        error_message = f"terminate called after throwing '{exception_type}'"

    if exception_type.startswith("Not Available"):
        if "segmentation fault" in text.lower():
            exception_type = "SIGSEGV"
            error_message = "Segmentation fault"

    # GDB frames
    frames = list(_CPP_GDB_FRAME.finditer(text))
    code_path: List[str] = []
    method_name = "Not Available: No function isolated in log"
    line_number: Optional[int] = None
    file_name = "Not Available: No source file referenced"
    class_name = "Not Available: No class isolated in log"

    for frame in frames:
        func = frame.group("func")
        fname = frame.group("file") or "?"
        ln = frame.group("line") or "?"
        code_path.append(f"#{frame.group('frame')} {func} at {fname}:{ln}")

    if frames:
        first = frames[0]
        method_name = first.group("func")
        if first.group("file"):
            file_name = first.group("file")
        if first.group("line"):
            line_number = int(first.group("line"))

        # Attempt to extract class from C++ qualified name (Class::method)
        if "::" in method_name:
            parts = method_name.split("::")
            class_name = parts[-2] if len(parts) >= 2 else "Not Available: No class isolated in log"
            method_name = parts[-1]

        failure_point = (
            f"{method_name}:{line_number}"
            if line_number else method_name
        )
    else:
        failure_point = "Not Available: No stack frames available"

    framework = _detect_framework(text)

    # Decision steps
    decision_steps = [
        "1. Identified programming language: C++ (detected via GDB backtrace / POSIX signal signature).",
        f"2. Parsed execution call hierarchy: extracted {len(frames)} GDB stack frame(s)." if frames else "2. Parsed execution call hierarchy: no GDB frames available in log.",
        f"3. Extracted crash signal / exception: '{exception_type}' with message: '{error_message}'.",
        f"4. Isolated primary failure point to: '{failure_point}'.",
        f"5. Framework / library context: {framework}." if framework != "Not Available" else "5. Framework detection: standard native runtime."
    ]

    # Evidence used
    evidence: List[str] = ["Language: C++"]
    if not exception_type.startswith("Not Available"):
        evidence.append(f"Exception: {exception_type}")
    if not error_message.startswith("Not Available"):
        clean_msg = error_message if len(error_message) <= 60 else f"{error_message[:57]}..."
        evidence.append(f"Error Message: {clean_msg}")
    if frames:
        evidence.append(f"Stack Frames: {len(frames)} extracted")
    else:
        evidence.append("Stack Frames: None available")
    if not failure_point.startswith("Not Available"):
        evidence.append(f"Failure Point: {failure_point}")
    if framework != "Not Available":
        evidence.append(f"Framework: {framework}")
    if not class_name.startswith("Not Available"):
        evidence.append(f"Class: {class_name}")

    warnings: List[str] = []
    if not frames:
        warnings.append("Crash dump contains signal information but no GDB stack frames.")

    return LogAnalysisOutput(
        exception_type=exception_type,
        error_message=error_message,
        failure_point=failure_point,
        class_name=class_name,
        method_name=method_name,
        line_number=line_number,
        file_name=file_name,
        package="Not Available: No package hierarchy detected",
        framework=framework,
        language="C++",
        code_path=code_path,
        status="Completed",
        decision_process="\n".join(decision_steps),
        evidence_used=evidence,
        warnings=warnings,
    )


def _parse_generic(text: str) -> LogAnalysisOutput:
    """Fallback parser for unrecognized log formats with explainability."""
    exception_type = "Not Available: No explicit exception signature detected"
    error_message = "Not Available: No error message in log"

    match = _GENERIC_EXCEPTION.search(text)
    if match:
        exception_type = match.group("exception")
        error_message = match.group("message") or "Not Available: No error message in log"

    line_number: Optional[int] = None
    ln_match = _GENERIC_LINE.search(text)
    if ln_match:
        line_number = int(ln_match.group("line"))

    failure_point = (
        f"line {line_number}"
        if line_number else "Not Available: No stack frames available"
    )

    framework = _detect_framework(text)

    decision_steps = [
        "1. Analyzed log structure: language could not be uniquely identified (unrecognized stack format).",
        "2. Applied generic pattern matching for error and exception indicators.",
        f"3. Extracted candidate error indicator: '{exception_type}' with message: '{error_message}'.",
        f"4. Line number resolution: {f'detected line {line_number}' if line_number else 'no line number isolated'}.",
        f"5. Framework context: {framework}." if framework != "Not Available" else "5. Framework detection: no known framework matched."
    ]

    evidence: List[str] = ["Language: Unknown"]
    if not exception_type.startswith("Not Available"):
        evidence.append(f"Exception: {exception_type}")
    if not error_message.startswith("Not Available"):
        clean_msg = error_message if len(error_message) <= 60 else f"{error_message[:57]}..."
        evidence.append(f"Error Message: {clean_msg}")
    evidence.append("Stack Frames: None available")
    if not failure_point.startswith("Not Available"):
        evidence.append(f"Failure Point: {failure_point}")
    if framework != "Not Available":
        evidence.append(f"Framework: {framework}")

    warnings: List[str] = [
        "Unrecognized stack trace format; generic heuristic parsing applied."
    ]

    return LogAnalysisOutput(
        exception_type=exception_type,
        error_message=error_message,
        failure_point=failure_point,
        class_name="Not Available: Unrecognized log format",
        method_name="Not Available: Unrecognized log format",
        line_number=line_number,
        file_name="Not Available: Unrecognized log format",
        package="Not Available: Unrecognized log format",
        framework=framework,
        language="Unknown",
        code_path=[],
        status="Completed",
        decision_process="\n".join(decision_steps),
        evidence_used=evidence,
        warnings=warnings,
    )


# -----------------------------------------------------------------------
# Log Analysis Agent
# -----------------------------------------------------------------------

class LogAnalysisAgent(BaseAgent):
    """
    Multi-language stack trace and error log parser.

    Detects the programming language, extracts structured fields, provides
    comprehensive explainability (decision_process, evidence_used, warnings),
    and gracefully degrades for incomplete or missing inputs.
    """

    @property
    def name(self) -> str:
        return "log_analysis"

    def analyze(self, context: AnalysisContext) -> LogAnalysisOutput:
        stack_trace = (context.submission.stack_trace or "").strip() if context.submission else ""

        # Defensive fallback: if stack_trace is empty, check if combined_text contains stack frames or log traces
        if not stack_trace and context.submission and context.submission.combined_text:
            combined = context.submission.combined_text.strip()
            if any(p.search(combined) for p in [_JAVA_FRAME, _JAVA_EXCEPTION, _JAVA_SQL_EXCEPTION, _PYTHON_FRAME, _CPP_GDB_FRAME, _CPP_TERMINATE]):
                stack_trace = combined
                self._logger.info("Found stack trace / log patterns in combined_text (length=%d chars).", len(stack_trace))

        if not stack_trace:
            self._logger.info("No stack trace provided; returning explicit defaults.")
            decision_steps = [
                "1. Inspected submission for stack trace and error logs.",
                "2. Input is empty: no stack trace or log content was provided in submission.",
                "3. Log analysis bypassed; explicit 'Not Available' status assigned."
            ]
            evidence = ["No stack trace or log content supplied"]
            warnings = ["No stack trace or error log supplied in bug report."]

            return LogAnalysisOutput(
                exception_type="Not Available: No stack trace provided",
                error_message="Not Available: No stack trace provided",
                failure_point="Not Available: No stack trace provided",
                class_name="Not Available: No stack trace provided",
                method_name="Not Available: No stack trace provided",
                line_number=None,
                file_name="Not Available: No stack trace provided",
                package="Not Available: No stack trace provided",
                framework="Not Available: No stack trace provided",
                language="Not Available",
                code_path=[],
                status="Completed",
                decision_process="\n".join(decision_steps),
                evidence_used=evidence,
                warnings=warnings,
            )

        language = _detect_language(stack_trace)
        self._logger.info("Detected language: %s", language)

        if language == "Java":
            return _parse_java(stack_trace)
        if language == "Python":
            return _parse_python(stack_trace)
        if language == "C++":
            return _parse_cpp(stack_trace)
        return _parse_generic(stack_trace)

    def validate_output(self, output: Any) -> bool:
        if not isinstance(output, LogAnalysisOutput):
            return False
        if not any(lang in output.language for lang in ("Java", "Python", "C++", "Unknown", "Not Available")):
            return False
        return True
