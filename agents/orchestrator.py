
import json
import re
import time

from models.manager import ModelManager
from tools.simple_math import simple_math


class Orchestrator:

    TASK_TYPES = {
        "general",
        "research",
        "science",
        "computation",
        "coding"
    }

    AGENT_CONFIG = {
        "general": {
            "role": "General Analyst Agent",
            "thinking": "MEDIUM"
        },
        "research": {
            "role": "Research Agent",
            "thinking": "HIGH"
        },
        "science": {
            "role": "Scientific Agent",
            "thinking": "HIGH"
        },
        "computation": {
            "role": "Computational Agent",
            "thinking": "HIGH"
        },
        "coding": {
            "role": "Coding Agent",
            "thinking": "MEDIUM"
        }
    }

    def __init__(
        self,
        thinking_level="HIGH",
        router_thinking_level="LOW",
        verification=True,
        verbose=True
    ):
        self.model = ModelManager()

        self.thinking_level = thinking_level
        self.router_thinking_level = router_thinking_level
        self.verification = verification
        self.verbose = verbose

        self.timings = {}

    # ---------------------------------
    # MODEL EXECUTION
    # ---------------------------------

    def run_agent(self, role, task, thinking_level=None):

        level = thinking_level or self.thinking_level

        if self.verbose:
            print(f"\n[AURORA] Running: {role}")

        start = time.perf_counter()

        try:
            result = self.model.generate(
                prompt=task,
                thinking_level=level
            )

            if not result or not result.strip():
                raise RuntimeError(
                    f"{role} returned an empty response."
                )

        except Exception as error:
            raise RuntimeError(
                f"{role} failed: {error}"
            ) from error

        elapsed = time.perf_counter() - start

        self.timings[role] = round(elapsed, 2)

        if self.verbose:
            print(
                f"[AURORA] {role} completed "
                f"in {elapsed:.2f}s"
            )

        return result

    # ---------------------------------
    # SUPERVISOR ROUTING
    # ---------------------------------

    def classify_task(self, question):

        prompt = f"""
You are the Supervisor of AURORA AI.

Analyze the user's request and select the most
appropriate specialist workflow.

AVAILABLE TASK TYPES:

1. general:
General knowledge, explanations and ordinary questions.

2. research:
Scientific papers, literature reviews, research,
academic sources and evidence gathering.

3. science:
Scientific theories, physics, chemistry,
materials science and scientific reasoning.

4. computation:
Mathematics, numerical calculations, statistics,
simulation, optimization and data analysis.

5. coding:
Software development, programming, debugging,
architecture and code review.

CLASSIFICATION RULES:

- Select exactly one primary task type.
- Select complex when the task requires multiple
  stages or substantial technical reasoning.
- Verification should be enabled for tasks where
  factual or technical errors would be significant.
- Do not select coding merely because the user
  mentions code in passing.
- Do not select research for ordinary factual questions.

Return ONLY valid JSON in this exact structure:

{{
    "task_type": "general",
    "complexity": "standard",
    "verification": false,
    "plan": "Short description of the execution plan"
}}

USER REQUEST:
{question}
"""

        raw = self.run_agent(
            role="Supervisor",
            task=prompt,
            thinking_level=self.router_thinking_level
        )

        try:
            match = re.search(
                r"\{[\s\S]*\}",
                raw
            )

            if not match:
                raise ValueError("JSON not found.")

            route = json.loads(match.group())

            if route.get("task_type") not in self.TASK_TYPES:
                raise ValueError("Invalid task type.")

            if route.get("complexity") not in {
                "simple", "standard", "complex"
            }:
                route["complexity"] = "standard"

            return route

        except (ValueError, json.JSONDecodeError, TypeError):
            if self.verbose:
                print(
                    "[AURORA] Routing fallback: general"
                )

            return {
                "task_type": "general",
                "complexity": "standard",
                "verification": True,
                "plan": "Analyze the request and provide a reliable answer."
            }

    # ---------------------------------
    # SPECIALIST EXECUTION
    # ---------------------------------

    def execute_specialist(self, question, route):

        task_type = route["task_type"]

        config = self.AGENT_CONFIG[task_type]

        instructions = {
            "general": """
Answer the user's request accurately.
Explain important concepts and assumptions.
""",

            "research": """
Approach this as an academic research task.

- Distinguish established findings from hypotheses.
- Identify relevant research areas and methodologies.
- Never fabricate papers, authors, DOI numbers or citations.
- Explicitly identify evidence that still needs external verification.
- Explain conflicting findings when relevant.
""",

            "science": """
Approach this as a scientific investigation.

- Explain the underlying scientific principles.
- Define variables and assumptions.
- Use equations and units where appropriate.
- Distinguish established theories from hypotheses.
- Check dimensional consistency where relevant.
""",

            "computation": """
Approach this as a computational problem.

- Identify the mathematical or numerical method.
- Show equations and calculation steps where appropriate.
- Check units, boundary conditions and assumptions.
- Provide Python code when it materially helps.
- Never claim code was executed unless it actually was.
""",

            "coding": """
Approach this as a software engineering task.

- Analyze the problem before proposing a solution.
- Prefer maintainable and modular architecture.
- Consider edge cases and error handling.
- Provide complete code where appropriate.
- Include testing instructions.
- Never claim code was executed unless it actually was.
"""
        }

        prompt = f"""
You are {config['role']} inside AURORA AI.

YOUR OBJECTIVE:
Solve the user's request using your specialist expertise.

EXECUTION PLAN:
{route.get("plan", "")}

SPECIALIST INSTRUCTIONS:
{instructions[task_type]}

GENERAL REQUIREMENTS:
- Be precise and analytical.
- Separate facts from assumptions.
- Explain uncertainty.
- Avoid fabricated evidence.
- Structure the answer clearly.

USER REQUEST:
{question}
"""

        return self.run_agent(
            role=config["role"],
            task=prompt,
            thinking_level=config["thinking"]
        )

    # ---------------------------------
    # VERIFICATION
    # ---------------------------------

    def verify_result(self, question, analysis):

        prompt = f"""
You are the Verification Agent of AURORA AI.

Your job is to audit the specialist's result.

USER REQUEST:
{question}

SPECIALIST RESULT:
{analysis}

CHECK FOR:

1. Factual inaccuracies.
2. Logical errors.
3. Mathematical or computational mistakes.
4. Unsupported assumptions.
5. Missing important considerations.
6. Incorrect or fabricated references.
7. Potential software bugs, if code is involved.

IMPORTANT:

- Do not invent problems.
- Do not claim external sources were checked if they were not.
- Distinguish confirmed errors from potential issues.
- If something cannot be verified, state that explicitly.

Return a structured verification report.
"""

        return self.run_agent(
            role="Verification Agent",
            task=prompt,
            thinking_level="MEDIUM"
        )

    # ---------------------------------
    # FINAL SYNTHESIS
    # ---------------------------------

    def synthesize(self, question, analysis, critique):

        prompt = f"""
You are the Final Synthesis Agent of AURORA AI.

USER REQUEST:
{question}

SPECIALIST RESULT:
{analysis}

VERIFICATION REPORT:
{critique}

INSTRUCTIONS:

- Correct genuine errors.
- Do not blindly accept every criticism.
- Preserve valid technical details.
- Clearly distinguish verified information
  from assumptions and unresolved questions.
- Present a coherent, useful final answer.

Produce the final response.
"""

        return self.run_agent(
            role="Synthesis Agent",
            task=prompt,
            thinking_level="LOW"
        )

    # ---------------------------------
    # MAIN EXECUTION
    # ---------------------------------

    def execute(self, question):

        self.timings = {}

        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        # Handle simple calculations locally
        quick_result = simple_math(question)

        if quick_result is not None:
            if self.verbose:
                print("\n[AURORA] Local calculation completed.")

            return {
                "plan": "Simple local calculation",
                "route": {"task_type": "computation"},
                "analysis": quick_result,
                "critique": "Not required.",
                "final_answer": quick_result,
                "timings": {"total": 0}
            }

        total_start = time.perf_counter()

        # 1. Supervisor classifies the request
        route = self.classify_task(question)

        task_type = route["task_type"]
        complexity = route["complexity"]

        if self.verbose:
            print("\n[AURORA] Selected workflow")
            print(f"Task: {task_type}")
            print(f"Complexity: {complexity}")

        # 2. Execute the appropriate specialist
        analysis = self.execute_specialist(
            question,
            route
        )

        # 3. Decide whether verification is necessary
        needs_verification = (
            self.verification
            and (
                route.get("verification", False)
                or complexity == "complex"
                or task_type in {
                    "research",
                    "science",
                    "computation",
                    "coding"
                }
            )
        )

        if needs_verification:

            critique = self.verify_result(
                question,
                analysis
            )

            final_answer = self.synthesize(
                question,
                analysis,
                critique
            )

        else:
            critique = "Verification skipped for this request."
            final_answer = analysis

        total_elapsed = time.perf_counter() - total_start

        self.timings["total"] = round(
            total_elapsed,
            2
        )

        if self.verbose:
            print(
                f"\n[AURORA] Total execution: "
                f"{total_elapsed:.2f}s"
            )

        return {
            "plan": route.get("plan", ""),
            "route": route,
            "analysis": analysis,
            "critique": critique,
            "final_answer": final_answer,
            "timings": self.timings.copy()
        }
