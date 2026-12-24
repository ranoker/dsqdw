
from agents.orchestrator import Orchestrator
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

console = Console()


def main():
    console.print(
        Panel(
            "[bold cyan]AURORA MULTI-AGENT SYSTEM[/]\n"
            "[dim]Planner → Analyst → Critic → Synthesizer[/]",
            border_style="bright_cyan"
        )
    )

    question = input("\nNhập vấn đề cần phân tích: ")

    if not question.strip():
        print("Vui lòng nhập câu hỏi.")
        return

    aurora = Orchestrator(thinking_level="HIGH")

    try:
        console.print("\n[cyan]01 · PLANNER AGENT[/]")
        console.print("[dim]Creating analysis plan...[/]")

        result = aurora.execute(question)

        console.print(
            Panel(
                Markdown(result["plan"]),
                title="PLANNER",
                border_style="blue"
            )
        )

        console.print(
            Panel(
                Markdown(result["analysis"]),
                title="ANALYST",
                border_style="green"
            )
        )

        console.print(
            Panel(
                Markdown(result["critique"]),
                title="CRITIC",
                border_style="yellow"
            )
        )

        console.print(
            Panel(
                Markdown(result["final_answer"]),
                title="AURORA FINAL ANSWER",
                border_style="bright_cyan"
            )
        )

    except Exception as error:
        console.print(f"[bold red]ERROR: {error}[/]")


if __name__ == "__main__":
    main()
