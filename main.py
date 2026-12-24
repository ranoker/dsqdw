from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt
from rich.markdown import Markdown
from rich.rule import Rule
from rich import box

from models.manager import ModelManager
from config.settings import (
    LOCAL_MODELS,
    DEFAULT_LOCAL_MODEL,
    DEFAULT_CONTEXT_SIZE,
)


console = Console()


def show_header():

    console.clear()

    header = """
[bold bright_cyan]    ▄▀█ █ █ █▀█ █▀█ █▀█ █▀█[/]
[bold bright_cyan]    █▀█ ▀▄▀ █▄█ █▀▄ █▄█ █▀▀[/]

[bold white]       INTELLIGENCE WORKSPACE[/]
[dim]       Local AI Research Environment[/]
    """

    console.print(
        Panel(
            header,
            border_style="bright_cyan",
            box=box.DOUBLE,
            padding=(1, 2),
        )
    )


def select_model():

    table = Table(
        title="LOCAL MODEL SELECTION",
        box=box.ROUNDED,
        border_style="bright_cyan",
        expand=True,
    )

    table.add_column("KEY", justify="center", style="bold cyan")
    table.add_column("MODEL", style="bold white")

    models = list(LOCAL_MODELS.keys())

    for index, model in enumerate(models, start=1):
        table.add_row(str(index), model)

    console.print(table)

    default_index = (
        models.index(DEFAULT_LOCAL_MODEL) + 1
        if DEFAULT_LOCAL_MODEL in models
        else 1
    )

    choice = Prompt.ask(
        "\n[bold cyan]Select model[/]",
        choices=[str(i) for i in range(1, len(models) + 1)],
        default=str(default_index),
    )

    return models[int(choice) - 1]


def select_mode():

    table = Table(
        title="EXECUTION MODE",
        box=box.ROUNDED,
        border_style="bright_cyan",
        expand=True,
    )

    table.add_column("KEY", justify="center", style="bold cyan")
    table.add_column("MODE", style="bold white")
    table.add_column("DESCRIPTION", style="dim")

    table.add_row(
        "1",
        "FAST",
        "Reasoning disabled - prioritize speed",
    )

    table.add_row(
        "2",
        "DEEP REASONING",
        "Reasoning enabled - complex analysis",
    )

    console.print(table)

    choice = Prompt.ask(
        "\n[bold cyan]Select execution mode[/]",
        choices=["1", "2"],
        default="1",
    )

    return "fast" if choice == "1" else "deep"


def display_answer(answer, model, mode):

    console.print(
        Panel(
            Markdown(answer),
            title="[bold bright_cyan]AURORA AI[/]",
            subtitle=f"[dim]{model} | {mode.upper()}[/]",
            border_style="bright_cyan",
            box=box.ROUNDED,
            padding=(1, 2),
        )
    )


def chat_loop(aurora):

    console.print(
        "\n[dim]Enter a message to begin. "
        "Type 'exit' to quit.[/]\n"
    )

    while True:

        console.print(Rule(style="dim"))

        question = Prompt.ask(
            "[bold bright_cyan]YOU[/]"
        ).strip()

        if question.lower() in ("exit", "quit", "thoat"):
            console.print(
                "\n[bold bright_cyan]AURORA[/] "
                "[dim]Session terminated.[/]"
            )
            break

        if not question:
            continue

        console.print()

        console.print(
            Panel(
                question,
                title="[bold white]YOUR REQUEST[/]",
                border_style="dim",
                box=box.ROUNDED,
            )
        )

        console.print()

        try:

            with console.status(
                "[bold bright_cyan]AURORA is thinking...[/]",
                spinner="dots",
            ):

                answer = aurora.generate(
                    prompt=question,
                )

            display_answer(
                answer,
                aurora.active_model,
                aurora.active_mode,
            )

        except KeyboardInterrupt:
            console.print("\n[yellow]Request interrupted.[/]")
            break

        except Exception as error:
            console.print(
                Panel(
                    f"[red]{str(error)}[/]",
                    title="[bold red]GENERATION ERROR[/]",
                    border_style="red",
                    box=box.ROUNDED,
                )
            )


def main():

    aurora = None

    try:

        show_header()

        aurora = ModelManager()

        model = select_model()
        mode = select_mode()

        console.print()

        with console.status(
            "[bold bright_cyan]Initializing AURORA session...[/]",
            spinner="dots",
        ):

            aurora.start_session(
                provider="local",
                model=model,
                mode=mode,
            )

        select_conversation(aurora)

        show_header()

        console.print(
            Panel(
                f"[green]● SYSTEM ONLINE[/]\n\n"
                f"Model: [bright_cyan]{model}[/]\n"
                f"Mode: [bright_cyan]{mode.upper()}[/]\n"
                f"Context: [bright_cyan]{DEFAULT_CONTEXT_SIZE:,} tokens[/]",
                title="[bold white]SESSION INFORMATION[/]",
                border_style="green",
                box=box.ROUNDED,
            )
        )

        chat_loop(aurora)

    except KeyboardInterrupt:

        console.print(
            "\n[yellow]AURORA interrupted.[/]"
        )

    except Exception as error:

        console.print(
            Panel(
                f"[red]{error}[/]",
                title="[bold red]INITIALIZATION ERROR[/]",
                border_style="red",
            )
        )

    finally:

        if aurora is not None:
            aurora.stop_session()

        console.print(
            "\n[dim]AURORA resources released.[/]"
        )

def select_conversation(aurora):

    conversations = aurora.list_conversations()

    console.print(
        "\n[bold bright_cyan]CONVERSATION MANAGEMENT[/]\n"
    )

    console.print("[1] New conversation")
    console.print("[2] Continue previous conversation")

    if not conversations:
        console.print(
            "\n[dim]No previous conversations found.[/]"
        )

        aurora.new_conversation()
        return

    choice = Prompt.ask(
        "\n[bold cyan]Select option[/]",
        choices=["1", "2"],
        default="1",
    )

    if choice == "1":
        aurora.new_conversation()
        return

    table = Table(
        title="PREVIOUS CONVERSATIONS",
        box=box.ROUNDED,
        border_style="bright_cyan",
        expand=True,
    )

    table.add_column("KEY", justify="center")
    table.add_column("TITLE")
    table.add_column("UPDATED")

    for index, conversation in enumerate(conversations, start=1):

        table.add_row(
            str(index),
            conversation["title"],
            conversation["updated_at"][:16],
        )

    console.print(table)

    selection = Prompt.ask(
        "\n[bold cyan]Select conversation[/]",
        choices=[
            str(i)
            for i in range(1, len(conversations) + 1)
        ],
    )

    selected = conversations[int(selection) - 1]

    aurora.load_conversation(selected["id"])


if __name__ == "__main__":
    main()
