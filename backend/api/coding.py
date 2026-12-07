"""Coding Interview generation, isolated execution, and AI code review endpoints."""

import json
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ai.openai_client import ai_client
from core.security import get_current_user
from database.session import get_db
from models.entities import CodingSubmission, User
from schemas.schemas import CodingEvaluateRequest, CodingExecuteRequest, CodingGenerateRequest
from services.coding_sandbox import execute_code_in_sandbox

router = APIRouter(tags=["Coding Interview"])


STARTER_TEMPLATES = {
    "python": "import sys\n\ndef solve():\n    data = sys.stdin.read().strip().split()\n    if not data:\n        return\n    # Write your solution here\n    print(data[0])\n\nif __name__ == '__main__':\n    solve()\n",
    "javascript": "const fs = require('fs');\nconst input = fs.readFileSync(0, 'utf8').trim().split(/\\s+/);\n// Write your solution here\nconsole.log(input[0] || '');\n",
    "cpp": "#include <iostream>\nusing namespace std;\nint main() {\n    // Write your solution here\n    return 0;\n}\n",
    "java": "import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        // Write your solution here\n    }\n}\n",
}


@router.post("/coding/generate")
def generate_coding_problem(
    payload: CodingGenerateRequest,
    current_user: User = Depends(get_current_user),
):
    if ai_client.mode == "openai":
        system_prompt = (
            "You are a senior algorithms interviewer. Generate a clear coding interview problem that reads from stdin "
            "and prints to stdout so it can be tested automatically. "
            "Return strict JSON with keys: title (str), difficulty (str), topic (str), description (str), "
            "constraints (list[str]), sample_test_cases (list[{input, expected_output}]), "
            "hidden_test_cases (list[{input, expected_output}]), hints (list[str]), starter_code (str)."
        )
        try:
            res = ai_client.chat_json(system_prompt, json.dumps(payload.model_dump()), temperature=0.4)
            res["ai_mode_used"] = "openai"
            return res
        except Exception:
            pass

    lang = payload.language.lower()
    return {
        "ai_mode_used": "mock",
        "title": "Two Sum Indices",
        "difficulty": payload.difficulty,
        "topic": payload.topic,
        "description": (
            "Given an integer `target` on the first line and space-separated integers `nums` on the second line, "
            "print the 0-based indices `i j` (with i < j) of the two numbers that add up to `target`."
        ),
        "constraints": ["2 <= len(nums) <= 10^4", "Exactly one valid pair exists."],
        "sample_test_cases": [
            {"input": "9\n2 7 11 15", "expected_output": "0 1"},
            {"input": "6\n3 2 4", "expected_output": "1 2"},
        ],
        "hidden_test_cases": [
            {"input": "6\n3 3", "expected_output": "0 1"},
            {"input": "0\n-3 4 3 90", "expected_output": "0 2"},
        ],
        "hints": [
            "Use a hash map to store value -> index as you iterate.",
            "Check if (target - current_value) already exists in the map in O(1) average time.",
        ],
        "starter_code": (
            "import sys\n\ndef solve():\n    lines = sys.stdin.read().strip().splitlines()\n    target = int(lines[0])\n    nums = list(map(int, lines[1].split()))\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            print(seen[target - x], i)\n            return\n        seen[x] = i\n\nif __name__ == '__main__':\n    solve()\n"
            if lang == "python"
            else STARTER_TEMPLATES.get(lang, STARTER_TEMPLATES["python"])
        ),
    }


@router.post("/coding/execute")
def execute_coding_solution(
    payload: CodingExecuteRequest,
    current_user: User = Depends(get_current_user),
):
    return execute_code_in_sandbox(
        language=payload.language,
        source_code=payload.source_code,
        test_cases=[tc.model_dump() for tc in payload.test_cases],
    )


@router.post("/coding/evaluate")
def evaluate_coding_solution(
    payload: CodingEvaluateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    review: dict
    if ai_client.mode == "openai":
        system_prompt = (
            "You are a senior software engineer reviewing a candidate's coding interview submission. "
            "Return strict JSON with keys: score (0-100), time_complexity (str), space_complexity (str), "
            "code_quality_feedback (list[str]), bugs_or_edge_cases (list[str]), optimized_suggestion (str)."
        )
        try:
            review = ai_client.chat_json(system_prompt, json.dumps(payload.model_dump()), temperature=0.3)
            review["ai_mode_used"] = "openai"
        except Exception:
            review = _mock_code_review(payload)
    else:
        review = _mock_code_review(payload)

    sub = CodingSubmission(
        user_id=current_user.id,
        problem_title=payload.problem_title,
        problem_data={"description": payload.problem_description[:500]},
        language=payload.language,
        source_code=payload.source_code,
        passed_tests=payload.passed_tests,
        total_tests=payload.total_tests,
        execution_time_ms=payload.execution_time_ms,
        ai_review=review,
        score=review.get("score"),
    )
    db.add(sub)
    db.commit()
    return review


def _mock_code_review(payload: CodingEvaluateRequest) -> dict:
    pass_rate = (payload.passed_tests / max(payload.total_tests, 1)) * 100
    return {
        "ai_mode_used": "mock",
        "score": round(min(95.0, max(40.0, pass_rate * 0.8 + 15.0)), 1),
        "time_complexity": "O(n) using single-pass lookup (verify if nested loops exist)",
        "space_complexity": "O(n) auxiliary space",
        "code_quality_feedback": [
            "Code is readable and handles standard stdin/stdout.",
            "Consider adding explicit edge-case checks for empty inputs.",
        ],
        "bugs_or_edge_cases": [] if payload.passed_tests == payload.total_tests else ["Some test cases did not pass; verify boundary conditions."],
        "optimized_suggestion": "Prefer O(n) hash-based lookups over O(n^2) brute-force pairs where applicable.",
    }
