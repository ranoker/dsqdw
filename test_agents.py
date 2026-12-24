from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from config.settings import DEFAULT_LOCAL_MODEL
from models.manager import ModelManager
from agents.orchestrator import Orchestrator


console = Console()


def main():
    console.print(
        Panel(
            "[bold cyan]AURORA MULTI-AGENT SYSTEM[/]\n"
            "[dim]Workflow Router → Specialist → Verifier → Synthesis[/]",
            border_style="bright_cyan",
        )
    )
    question = input("\nNhập vấn đề cần phân tích: ").strip()
    if not question:
        print("Vui lòng nhập câu hỏi.")
        return

    model = ModelManager()
    try:
        console.print("[cyan]Starting local model session (Fast mode)...[/]")
        model.start_session(model="Qwen3.5-9B Q4_K_M", mode="fast")
        aurora = Orchestrator(model, verification=True, verbose=True)
        result = aurora.execute(question)

        console.print(Panel(Markdown(result["plan"]), title="PLAN", border_style="blue"))
        console.print(Panel(Markdown(result["analysis"]), title="SPECIALIST", border_style="green"))
        console.print(Panel(Markdown(result["critique"]), title="VERIFICATION", border_style="yellow"))
        console.print(Panel(Markdown(result["final_answer"]), title="AURORA FINAL ANSWER", border_style="bright_cyan"))
    except Exception as error:
        console.print(f"[bold red]ERROR: {error}[/]")
    finally:
        model.stop_session()


if __name__ == "__main__":
    main()
