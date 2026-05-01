from __future__ import annotations

import argparse
from pathlib import Path

from rich.console import Console
from rich.table import Table

from .orchestrator import DeliveryWorkflowOrchestrator

console = Console()


def run_command(args: argparse.Namespace) -> None:
    orchestrator = DeliveryWorkflowOrchestrator(provider=args.provider)
    response = orchestrator.run(
        input_paths=args.input,
        repo_paths=args.repo,
        output_dir=args.output,
        goal=args.goal,
    )
    table = Table(title="DevFlow Agents Run")
    table.add_column("Field")
    table.add_column("Value")
    table.add_row("Request ID", response.request_id)
    table.add_row("Output Dir", response.output_dir)
    table.add_row("Final Report", response.final_report_path)
    table.add_row("Total Tokens", str(response.token_usage.total_tokens))
    table.add_row("Blockers", str(len(response.blockers)))
    console.print(table)
    if response.blockers:
        console.print("\n[bold yellow]Blockers[/bold yellow]")
        for blocker in response.blockers:
            console.print(f"- {blocker}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Multi-agent R&D delivery workflow")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Run the five-agent workflow")
    run.add_argument("--input", action="append", required=True, help="Input document path. Can be repeated.")
    run.add_argument("--repo", action="append", default=[], help="Repository root path. Can be repeated.")
    run.add_argument("--provider", choices=["mock", "openai_compatible"], default="mock")
    run.add_argument("--output", default="runs/default")
    run.add_argument("--goal", default=None)
    run.set_defaults(func=run_command)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    for path in args.input:
        if not Path(path).exists():
            parser.error(f"input not found: {path}")
    for path in args.repo:
        if not Path(path).exists():
            parser.error(f"repo not found: {path}")
    args.func(args)


if __name__ == "__main__":
    main()
