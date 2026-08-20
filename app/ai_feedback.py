"""Calls the Anthropic API to review a student's test case or requirement
statement.

Requires the ANTHROPIC_API_KEY environment variable to be set on the
server. If it isn't set, both functions raise AIFeedbackUnavailable so
the route can show a friendly message instead of crashing.
"""
import json
import os

import requests

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-sonnet-4-6"


class AIFeedbackUnavailable(Exception):
    pass


def _call(system_prompt, user_prompt):
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise AIFeedbackUnavailable(
            "AI feedback isn't configured on this server. Ask your "
            "instructor to set the ANTHROPIC_API_KEY environment variable."
        )

    payload = {
        "model": MODEL,
        "max_tokens": 1000,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }

    try:
        resp = requests.post(ANTHROPIC_API_URL, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        raise AIFeedbackUnavailable(f"Couldn't reach the AI feedback service: {exc}") from exc

    text = "".join(block.get("text", "") for block in data.get("content", []))
    cleaned = text.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(cleaned)
    except (TypeError, ValueError) as exc:
        raise AIFeedbackUnavailable("The AI response couldn't be parsed. Try again.") from exc


# ------------------------------------------------------------ test cases ----

TC_SYSTEM_PROMPT = (
    "You are a QA mentor reviewing a student's test case for a training "
    "exercise about a small Scratch platformer game. Be specific, "
    "concrete, and encouraging but honest. Reference the actual module "
    "context given. Respond with ONLY a raw JSON object, no markdown "
    "fences, no preamble, matching exactly this shape: "
    "{\"score\": <integer 1-5>, \"strengths\": [<=3 short strings], "
    "\"gaps\": [<=3 short strings], \"suggestions\": [<=3 short, actionable "
    "strings]}. Score reflects clarity and testability, not whether the "
    "student is 'right' about game behavior."
)


def _build_tc_prompt(module, test_case):
    steps_text = " ".join(f"{i + 1}. {s}" for i, s in enumerate(test_case.steps))
    return (
        f"Module: {module['name']} (sprite: {module['sprite']})\n"
        f"Module description: {module['description']}\n"
        f"Known considerations for this module: {' | '.join(module['hints'])}\n\n"
        "Student's test case:\n"
        f"Title: {test_case.title}\n"
        f"Type: {test_case.test_type}\n"
        f"Priority: {test_case.priority}\n"
        f"Preconditions: {test_case.preconditions or '(none given)'}\n"
        f"Steps: {steps_text or '(none given)'}\n"
        f"Test data: {test_case.test_data or '(none given)'}\n"
        f"Expected result: {test_case.expected}\n\n"
        "Review this test case."
    )


def get_testcase_feedback(module, test_case):
    return _call(TC_SYSTEM_PROMPT, _build_tc_prompt(module, test_case))


# ---------------------------------------------------------- requirements ----

REQ_SYSTEM_PROMPT = (
    "You are a requirements-engineering mentor reviewing a student's "
    "requirement statement for a training exercise about a small Scratch "
    "platformer game. Judge it against the INVEST criteria adapted for "
    "requirements (clear, unambiguous, verifiable/testable, and scoped to "
    "one behavior). Be specific, concrete, and encouraging but honest. "
    "Respond with ONLY a raw JSON object, no markdown fences, no preamble, "
    "matching exactly this shape: {\"score\": <integer 1-5>, "
    "\"strengths\": [<=3 short strings], \"gaps\": [<=3 short strings], "
    "\"suggestions\": [<=3 short, actionable strings]}. Score reflects "
    "clarity, testability, and scoping of the requirement statement itself."
)


def _build_req_prompt(module, requirement):
    return (
        f"Module: {module['name']} (sprite: {module['sprite']})\n"
        f"Module description: {module['description']}\n"
        f"Known considerations for this module: {' | '.join(module['hints'])}\n\n"
        "Student's requirement:\n"
        f"Type: {requirement.req_type}\n"
        f"Priority (MoSCoW): {requirement.priority}\n"
        f"Statement: {requirement.statement}\n"
        f"Acceptance criteria: {requirement.acceptance_criteria or '(none given)'}\n"
        f"Notes: {requirement.notes or '(none given)'}\n\n"
        "Review this requirement statement."
    )


def get_requirement_feedback(module, requirement):
    return _call(REQ_SYSTEM_PROMPT, _build_req_prompt(module, requirement))
