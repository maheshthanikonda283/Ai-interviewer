"""Isolated Code Execution Sandbox with timeout, restricted env, and temp-dir isolation."""

import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

from core.config import get_settings

settings = get_settings()

BLOCKED_PYTHON_PATTERNS = [
    "import os", "from os", "import subprocess", "from subprocess",
    "import socket", "from socket", "import shutil", "eval(", "exec(",
    "__import__", "open(", "import urllib", "import requests", "import http",
]


def _check_safety(language: str, source_code: str) -> str | None:
    lower = source_code.lower()
    if language == "python":
        for pat in BLOCKED_PYTHON_PATTERNS:
            if pat in lower:
                return f"Restricted operation detected in sandbox: `{pat}` is not permitted."
    elif language == "javascript":
        for pat in ["require('fs')", 'require("fs")', "child_process", "require('net')", "fetch("]:
            if pat in lower:
                return f"Restricted operation detected in sandbox: `{pat}` is not permitted."
    return None


def execute_code_in_sandbox(
    language: str,
    source_code: str,
    test_cases: List[Dict[str, Any]],
) -> Dict[str, Any]:
    lang = language.lower()
    safety_error = _check_safety(lang, source_code)
    if safety_error:
        return {
            "status": "blocked",
            "error": safety_error,
            "passed_tests": 0,
            "total_tests": len(test_cases),
            "execution_time_ms": 0.0,
            "results": [],
        }

    timeout = settings.CODE_EXECUTION_TIMEOUT_SECONDS
    results = []
    passed = 0
    total_ms = 0.0

    with tempfile.TemporaryDirectory(prefix="ig_sandbox_") as tmpdir:
        tmp_path = Path(tmpdir)
        run_cmd: List[str] = []

        if lang == "python":
            code_file = tmp_path / "solution.py"
            code_file.write_text(source_code, encoding="utf-8")
            import sys
            run_cmd = [sys.executable, "-I", str(code_file)]

        elif lang == "javascript":
            node_bin = shutil.which("node")
            if not node_bin:
                return {"status": "error", "error": "Node.js runtime not found for JavaScript execution.", "passed_tests": 0, "total_tests": len(test_cases), "execution_time_ms": 0.0, "results": []}
            code_file = tmp_path / "solution.js"
            code_file.write_text(source_code, encoding="utf-8")
            run_cmd = [node_bin, str(code_file)]

        elif lang in ("cpp", "c++"):
            gpp = shutil.which("g++")
            if not gpp:
                return {"status": "error", "error": "g++ compiler is not installed on this host. Use Docker or Python/JavaScript.", "passed_tests": 0, "total_tests": len(test_cases), "execution_time_ms": 0.0, "results": []}
            src = tmp_path / "solution.cpp"
            exe = tmp_path / ("solution.exe" if os.name == "nt" else "solution")
            src.write_text(source_code, encoding="utf-8")
            comp = subprocess.run([gpp, "-O2", str(src), "-o", str(exe)], capture_output=True, text=True, timeout=10)
            if comp.returncode != 0:
                return {"status": "compile_error", "error": comp.stderr, "passed_tests": 0, "total_tests": len(test_cases), "execution_time_ms": 0.0, "results": []}
            run_cmd = [str(exe)]

        elif lang == "java":
            javac = shutil.which("javac")
            java_bin = shutil.which("java")
            if not javac or not java_bin:
                return {"status": "error", "error": "Java JDK is not installed on this host. Use Docker or Python/JavaScript.", "passed_tests": 0, "total_tests": len(test_cases), "execution_time_ms": 0.0, "results": []}
            src = tmp_path / "Main.java"
            src.write_text(source_code, encoding="utf-8")
            comp = subprocess.run([javac, str(src)], cwd=tmpdir, capture_output=True, text=True, timeout=10)
            if comp.returncode != 0:
                return {"status": "compile_error", "error": comp.stderr, "passed_tests": 0, "total_tests": len(test_cases), "execution_time_ms": 0.0, "results": []}
            run_cmd = [java_bin, "-Xmx128m", "-cp", tmpdir, "Main"]

        else:
            return {"status": "error", "error": f"Unsupported language: {language}", "passed_tests": 0, "total_tests": len(test_cases), "execution_time_ms": 0.0, "results": []}

        # Minimal isolated environment
        safe_env = {"PATH": os.environ.get("PATH", "")} if os.name == "nt" else {"PATH": "/usr/bin:/bin"}

        cases_to_run = test_cases or [{"input": "", "expected_output": "", "is_hidden": False}]
        for idx, tc in enumerate(cases_to_run):
            t0 = time.perf_counter()
            try:
                proc = subprocess.run(
                    run_cmd,
                    input=tc.get("input", ""),
                    cwd=tmpdir,
                    env=safe_env,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                )
                elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
                total_ms += elapsed_ms
                actual = (proc.stdout or "").strip()
                expected = (tc.get("expected_output") or "").strip()
                is_pass = proc.returncode == 0 and (actual == expected if test_cases else True)
                if is_pass:
                    passed += 1
                results.append({
                    "test_case": idx + 1,
                    "is_hidden": tc.get("is_hidden", False),
                    "passed": is_pass,
                    "actual_output": actual if not tc.get("is_hidden") else ("[hidden]" if is_pass else "Mismatch"),
                    "expected_output": expected if not tc.get("is_hidden") else "[hidden]",
                    "stderr": proc.stderr.strip(),
                    "execution_time_ms": elapsed_ms,
                })
            except subprocess.TimeoutExpired:
                results.append({
                    "test_case": idx + 1,
                    "is_hidden": tc.get("is_hidden", False),
                    "passed": False,
                    "actual_output": "",
                    "expected_output": tc.get("expected_output", "") if not tc.get("is_hidden") else "[hidden]",
                    "stderr": f"Time Limit Exceeded ({timeout}s)",
                    "execution_time_ms": timeout * 1000.0,
                })

    return {
        "status": "completed",
        "passed_tests": passed,
        "total_tests": len(test_cases),
        "execution_time_ms": round(total_ms, 2),
        "results": results,
    }
