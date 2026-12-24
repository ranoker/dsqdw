import json
import re
import time

from models.manager import ModelManager
from tools.simple_math import simple_math


class Orchestrator:
    """Multi-step agent workflow using the already-running local model session.

    Fast/Deep is owned by ModelManager and is never inferred or changed here.
    Task routing chooses a specialist workflow only; it does not choose a
    reasoning mode.
    """

    TASK_TYPES = {"general", "research", "science", "computation", "coding"}
    AGENT_CONFIG = {
        "general": "General Analyst Agent",
        "research": "Research Agent",
        "science": "Scientific Agent",
        "computation": "Computational Agent",
        "coding": "Coding Agent",
    }

    def __init__(self, model_manager: ModelManager, verification=True, verbose=False):
        if model_manager is None:
            raise ValueError("Pass the active ModelManager instance to Orchestrator.")
        self.model = model_manager
        self.verification = verification
        self.verbose = verbose
        self.timings = {}

    def run_agent(self, role, task):
        if self.verbose:
            print(f"\n[AURORA] Running: {role}")
        started = time.perf_counter()
        try:
            result = self.model.generate_task(task)
            if not result or not result.strip():
                raise RuntimeError("Agent returned an empty response.")
        except Exception as error:
            raise RuntimeError(f"{role} failed: {error}") from error
        elapsed = time.perf_counter() - started
        self.timings[role] = round(elapsed, 2)
        if self.verbose:
            print(f"[AURORA] {role} completed in {elapsed:.2f}s")
        return result

    def classify_task(self, question):
        prompt = f"""
You are the workflow router for AURORA AI. Choose one specialist workflow.
Do not choose or modify the user's Fast/Deep mode.
Task types:
- general: ordinary explanations and general questions
- research: literature reviews, academic evidence and research methodology
- science: physics, chemistry, materials science and scientific theory
- computation: mathematics, statistics, numerical methods and data analysis
- coding: software engineering, debugging and code review

Return only JSON:
{{"task_type":"general","complexity":"standard","verification":false,
"plan":"A short execution plan"}}

User request:
{question}
"""
        raw = self.run_agent("Workflow Router", prompt)
        try:
            match = re.search(r"\{[\s\S]*\}", raw)
            if not match:
                raise ValueError("JSON not found")
            route = json.loads(match.group())
            if route.get("task_type") not in self.TASK_TYPES:
                raise ValueError("Unknown task type")
            if route.get("complexity") not in {"simple", "standard", "complex"}:
                route["complexity"] = "standard"
            route["verification"] = bool(route.get("verification", False))
            return route
        except (ValueError, TypeError, json.JSONDecodeError):
            return {
                "task_type": "general",
                "complexity": "standard",
                "verification": True,
                "plan": "Answer carefully and identify uncertainty.",
            }

    def execute_specialist(self, question, route):
        task_type = route["task_type"]
        role = self.AGENT_CONFIG[task_type]
        instructions = {
            "general": "Answer clearly and accurately; explain assumptions.",
            "research": (
                "Treat this as academic research. Separate established findings "
                "from hypotheses. Never fabricate papers, authors, DOI numbers "
                "or citations. Flag evidence requiring external verification."
            ),
            "science": (
                "Explain underlying principles. Define variables and assumptions. "
                "Use equations and units where useful; check dimensional consistency."
            ),
            "computation": (
                "Identify the numerical method. Show equations and calculation "
                "steps. Check units, assumptions and boundary conditions. Never "
                "claim code was executed unless it actually was."
            ),
            "coding": (
                "Work as a software engineer. Analyze before changing code; cover "
                "edge cases, maintainability and tests. Never claim code was run "
                "unless it actually was."
            ),
        }
        prompt = f"""
You are the {role} inside AURORA AI.

Execution plan:
{route.get("plan", "")}

Specialist instructions:
{instructions[task_type]}

General requirements: be precise, separate facts from assumptions, state
uncertainty, and do not fabricate evidence.

User request:
{question}
"""
        return self.run_agent(role, prompt)

    def verify_result(self, question, analysis):
        prompt = f"""
Audit this specialist response for factual, logical, mathematical and
technical errors, unsupported assumptions, missing considerations, and
fabricated references. Do not invent errors or claim external checks were made.
Clearly distinguish confirmed errors from possible issues.

User request:
{question}

Specialist response:
{analysis}

Return a concise structured verification report.
"""
        return self.run_agent("Verification Agent", prompt)

    def synthesize(self, question, analysis, critique):
        prompt = f"""
Prepare the final answer to the user's request.
Correct genuine errors identified by the verification report, but do not
blindly accept unsupported criticism. Preserve valid technical detail and
distinguish established information, assumptions and unresolved questions.

User request:
{question}

Specialist response:
{analysis}

Verification report:
{critique}
"""
        return self.run_agent("Synthesis Agent", prompt)

    def execute(self, question):
        self.timings = {}
        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")
        if self.model.active_provider is None:
            raise RuntimeError("Start the local model session before running agents.")

        quick_result = simple_math(question)
        if quick_result is not None:
            return {
                "plan": "Safe local arithmetic evaluation",
                "route": {"task_type": "computation"},
                "analysis": quick_result,
                "critique": "Not required.",
                "final_answer": quick_result,
                "timings": {"total": 0},
            }

        total_started = time.perf_counter()
        route = self.classify_task(question)
        analysis = self.execute_specialist(question, route)
        needs_verification = self.verification and (
            route.get("verification", False)
            or route.get("complexity") == "complex"
            or route["task_type"] in {"research", "science", "computation", "coding"}
        )

        if needs_verification:
            critique = self.verify_result(question, analysis)
            final_answer = self.synthesize(question, analysis, critique)
        else:
            critique = "Verification skipped for this request."
            final_answer = analysis

        self.timings["total"] = round(time.perf_counter() - total_started, 2)
        return {
            "plan": route.get("plan", ""),
            "route": route,
            "analysis": analysis,
            "critique": critique,
            "final_answer": final_answer,
            "timings": self.timings.copy(),
        }
