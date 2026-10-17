import argparse
import sys
import logging
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.logging import RichHandler
from rich.table import Table
from rich.columns import Columns

from .analyzer import PythonProjectAnalyzer
from .graph import ProjectGraph

# Setup rich console
console = Console()
STYLE_WARN = "bold yellow"
STYLE_ERROR = "bold red"
STYLE_SUCCESS = "bold green"

PROJECT_PATH_HELP = "Project path to analyze"


def setup_logging(verbose: bool):
    """Configure logging with RichHandler."""
    level = logging.DEBUG if verbose else logging.WARNING
    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(rich_tracebacks=True, console=console, show_path=False)],
    )
    logging.getLogger("dean").setLevel(level)


def main():
    """Main entry point for the DEAN Suite."""
    # Windows cp949 consoles crash on emoji output (rich legacy renderer);
    # prefer UTF-8 so ✔/🔍/💀 glyphs print instead of raising UnicodeEncodeError.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = argparse.ArgumentParser(
        description="DEAN: Dependency Explainer & Architectural Auditor",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # 1. Analyze (Visual Graph)
    analyze_parser = subparsers.add_parser(
        "analyze", help="Generate dependency visualizations (Graph, JSON, Tree)"
    )
    analyze_parser.add_argument("path", nargs="?", default=".", help=PROJECT_PATH_HELP)
    analyze_parser.add_argument("--output", help="Output filename")
    analyze_parser.add_argument(
        "--format", choices=["mermaid", "json", "text", "dot"], help="Output format"
    )
    analyze_parser.add_argument(
        "--direction", default="TD", choices=["TD", "LR"], help="Graph direction"
    )
    analyze_parser.add_argument("--depth", type=int, help="Traversal depth")
    analyze_parser.add_argument(
        "--external", action="store_true", help="Include external dependencies"
    )
    analyze_parser.add_argument(
        "--full", action="store_true", help="Include function calls"
    )
    analyze_parser.add_argument("--verbose", action="store_true", help="Verbose logs")

    # 2. Audit (System Health Check)
    audit_parser = subparsers.add_parser(
        "audit", help="Run full architectural health audit & tiering"
    )
    audit_parser.add_argument("path", nargs="?", default=".", help=PROJECT_PATH_HELP)
    audit_parser.add_argument(
        "--compare", help="Compare with a previous audit JSON file"
    )
    audit_parser.add_argument("--export", help="Export audit results to JSON")
    audit_parser.add_argument(
        "--verbose", action="store_true", help="Show full detail list"
    )

    # 3. Impact (Impact Analysis)
    impact_parser = subparsers.add_parser(
        "impact", help="Analyze impact of changing a specific file/module"
    )
    impact_parser.add_argument("path", nargs="?", default=".", help=PROJECT_PATH_HELP)
    impact_parser.add_argument("target", help="Module or file to analyze impact for")

    # 4. Deadcode (Specialized Report)
    deadcode_parser = subparsers.add_parser(
        "deadcode", help="Find unused classes and functions"
    )
    deadcode_parser.add_argument("path", nargs="?", default=".", help=PROJECT_PATH_HELP)
    deadcode_parser.add_argument("--verbose", action="store_true", help="Verbose logs")

    # 5. Cycle (Circular Dependency Detection)
    cycle_parser = subparsers.add_parser(
        "cycle", help="Detect circular dependency chains"
    )
    cycle_parser.add_argument("path", nargs="?", default=".", help=PROJECT_PATH_HELP)

    # Auto-fallback to help or 'analyze' if no valid command
    if len(sys.argv) == 1:
        parser.print_help()
        return

    # Legacy support for old 'graph' command
    if sys.argv[1] == "graph":
        sys.argv[1] = "analyze"

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    setup_logging(args.verbose if hasattr(args, "verbose") else False)
    console.print(
        Panel.fit("[bold blue]DEAN[/bold blue] Project Analyzer", border_style="blue")
    )

    try:
        if args.command == "analyze":
            run_analyze(args)
        elif args.command == "audit":
            run_audit(args)
        elif args.command == "impact":
            run_impact(args)
        elif args.command == "deadcode":
            run_deadcode(args)
        elif args.command == "cycle":
            run_cycle(args)
    except Exception as e:
        console.print(f"[{STYLE_ERROR}]Execution Error:[/{STYLE_ERROR}] {e}")
        if hasattr(args, "verbose") and args.verbose:
            console.print_exception()
        sys.exit(1)


def run_analyze(args):
    ext_to_format = {"json": "json", "txt": "text", "dot": "dot", "md": "mermaid"}
    if args.output and not args.format:
        ext = args.output.split(".")[-1].lower()
        if ext in ext_to_format:
            args.format = ext_to_format[ext]

    args.format = args.format or "mermaid"
    if not args.output:
        ext_map = {"mermaid": ".md", "json": ".json", "text": ".txt", "dot": ".dot"}
        args.output = f"dean{ext_map.get(args.format, '.md')}"

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task1 = progress.add_task("[cyan]Analyzing project...", total=1)
        analyzer = PythonProjectAnalyzer(
            args.path, internal_only=not args.external, full_graph=args.full
        )
        data = analyzer.analyze()
        progress.update(task1, completed=1)

        task2 = progress.add_task("[magenta]Building graph...", total=1)
        graph = ProjectGraph(depth=args.depth)
        graph.build(data)
        progress.update(task2, completed=1)

        task3 = progress.add_task(f"[green]Exporting {args.format}...", total=1)
        if args.format == "mermaid":
            content = graph.to_mermaid(direction=args.direction)
        elif args.format == "json":
            content = graph.to_json()
        elif args.format == "text":
            content = graph.to_text()
        elif args.format == "dot":
            content = graph.to_dot()
        else:
            content = "Unsupported"

        Path(args.output).write_text(content, encoding="utf-8")
        progress.update(task3, completed=1)

    console.print(
        f"\n[{STYLE_SUCCESS}]✔ Success![/{STYLE_SUCCESS}] Results saved to [underline]{args.output}[/underline]"
    )


def run_audit(args):
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task1 = progress.add_task("[cyan]Performing full audit...", total=1)
        analyzer = PythonProjectAnalyzer(args.path, full_graph=True)
        analyzer.analyze()
        report = analyzer.calculate_audit_score()
        progress.update(task1, completed=1)

    # 1. Handle Export
    if args.export:
        import json

        Path(args.export).write_text(json.dumps(report, indent=2), encoding="utf-8")
        console.print(
            f"[{STYLE_SUCCESS}]✔ Audit results exported to {args.export}[/{STYLE_SUCCESS}]"
        )

    # 2. Handle Comparison
    old_report = None
    if args.compare:
        import json

        try:
            old_report = json.loads(Path(args.compare).read_text(encoding="utf-8"))
            console.print(f"[blue]Comparing with baseline: {args.compare}[/blue]")
        except Exception as e:
            console.print(f"[red]⚠ Failed to load comparison file: {e}[/red]")

    # 3. Main Score Panel
    tier_colors = {
        "A": "bright_green",
        "B": "green",
        "C": "yellow",
        "D": "orange3",
        "F": "red",
    }
    t_color = tier_colors.get(report["tier"], "white")

    score_text = f"[bold {t_color}]Tier - {report['tier']}, {report['overall']}%[/]"
    if old_report:
        diff = report["overall"] - old_report["overall"]
        diff_color = "green" if diff >= 0 else "red"
        score_text += f" [{diff_color}]({diff:+.1f}%)[/]"

    score_panel = Panel(
        score_text, title="Architectural Health", border_style=t_color, padding=(1, 2)
    )

    # 4. Health Metrics Table
    metrics_table = Table(title="Health Metrics", box=None)
    metrics_table.add_column("Metric", style="cyan")
    metrics_table.add_column("Value", style="bold")
    metrics_table.add_column("Delta", justify="right")

    for key, val in report["metrics"].items():
        name = key.replace("_", " ").title()
        delta_str = ""
        if old_report and key in old_report["metrics"]:
            d = val - old_report["metrics"][key]
            d_color = "green" if d >= 0 else "red"
            delta_str = f"[{d_color}]{d:+.1f}%[/]"
        metrics_table.add_row(name, f"{val}%", delta_str)

    console.print(Columns([score_panel, metrics_table]))

    # 5. Analysis Insights (God Modules, SCC, Depth)
    ent = report["structural"]
    insight_table = Table(
        title="Analysis Insights", show_header=True, header_style="bold magenta"
    )
    insight_table.add_column("Insight")
    insight_table.add_column("Result")
    insight_table.add_row("Weighted Coupling Strength", f"{ent['weighted_coupling']}")
    insight_table.add_row("Dependency Depth (Max)", f"{ent['max_depth']}")
    insight_table.add_row("SCC Clusters (Cycles)", f"{ent['scc_count']}")
    console.print(insight_table)

    # 6. God Module Alerts
    if ent["god_modules"]:
        console.print(
            f"\n[{STYLE_ERROR}]✘ God Module Alerts (High Risk):[/{STYLE_ERROR}]"
        )
        god_table = Table(show_header=True, header_style=STYLE_ERROR)
        god_table.add_column("Module")
        god_table.add_column("Risk (Stability-Weighted)", style="bold")
        god_table.add_column("Centrality", justify="right")
        god_table.add_column("LOC", justify="right")
        for gm in ent["god_modules"]:
            god_table.add_row(
                gm["name"], str(gm["risk"]), str(gm["centrality"]), str(gm["loc"])
            )
        console.print(god_table)

    # 7. Layer Violations
    violations = analyzer.find_layer_violations()
    if violations:
        console.print(f"\n[{STYLE_ERROR}]✘ Layer Violations Detected:[/{STYLE_ERROR}]")
        v_table = Table(show_header=True, header_style=STYLE_ERROR)
        v_table.add_column("Source")
        v_table.add_column("Imported (Illegal)")
        for v in violations:
            v_table.add_row(
                v["src"], f"{v['dst']} ({v['dst_layer']} -> {v['src_layer']})"
            )
        console.print(v_table)
    else:
        console.print(
            f"\n[{STYLE_SUCCESS}]✔ Architectural layering respected.[/{STYLE_SUCCESS}]"
        )


def run_impact(args):
    analyzer = PythonProjectAnalyzer(args.path, full_graph=True)
    analyzer.analyze()

    # Resolve target to an internal module name
    target = args.target
    if target.endswith(".py"):
        target = target[:-3]
    target = target.replace("/", ".").replace("\\", ".")

    # Find the best match in analyzed modules, prioritizing specificity
    match = None
    sorted_modules = sorted(analyzer.module_map.keys(), key=len, reverse=True)
    for mod in sorted_modules:
        if mod == target or mod.endswith(f".{target}"):
            match = mod
            break

    if not match:
        console.print(f"[red]✘ Could not find module '{args.target}' in project.[/red]")
        return

    res = analyzer.find_impact(match)

    console.print(
        f"\n[bold cyan]🔍 Impact Analysis: Results for [underline]{match}[/underline][/bold cyan]"
    )

    # Impact Stats
    stats_table = Table(box=None, padding=(0, 2))
    stats_table.add_column("Blast Radius", style="bold red")
    stats_table.add_column("Ripple Depth", style="bold yellow")
    stats_table.add_row(f"{res['blast_radius']}%", str(res["ripple_depth"]))
    console.print(Panel(stats_table, title="Impact Statistics", expand=False))

    # Downstream Table
    if res["downstream"]:
        table = Table(title="Downstream Impacts (Affected)")
        table.add_column("Module", style="yellow")
        for mod in res["downstream"]:
            table.add_row(mod)
        console.print(table)
    else:
        console.print(
            f"  [{STYLE_SUCCESS}]✔ No downstream impacts detected.[/{STYLE_SUCCESS}]"
        )

    # Upstream Table
    if res["upstream"]:
        u_table = Table(title="Upstream Dependencies (Required)")
        u_table.add_column("Module", style="blue")
        for mod in res["upstream"]:
            u_table.add_row(mod)
        console.print(u_table)


def run_deadcode(args):
    analyzer = PythonProjectAnalyzer(args.path, full_graph=True)
    analyzer.analyze()
    dead = analyzer.find_dead_code()

    console.print(f"\n[{STYLE_WARN}]💀 Dead Code Report[/{STYLE_WARN}]")
    if dead:
        table = Table(show_header=True, header_style=STYLE_WARN)
        table.add_column("Type")
        table.add_column("Name")
        table.add_column("Module")
        for item in dead:
            table.add_row(item["type"], item["name"], item["module"])
        console.print(table)
    else:
        console.print(
            f"  [{STYLE_SUCCESS}]✔ Your codebase is lean. No dead code found![/{STYLE_SUCCESS}]"
        )


def run_cycle(args):
    analyzer = PythonProjectAnalyzer(args.path)
    analyzer.analyze()
    cycles = analyzer.find_cycles()

    console.print(f"\n[{STYLE_ERROR}]♻️ Circular Dependency Report[/{STYLE_ERROR}]")
    if cycles:
        for i, cycle in enumerate(cycles, 1):
            console.print(f"  {i}. [{STYLE_ERROR}]{' -> '.join(cycle)}[/{STYLE_ERROR}]")
    else:
        console.print(
            f"  [{STYLE_SUCCESS}]✔ Clear layers detected. No cycles found.[/{STYLE_SUCCESS}]"
        )


if __name__ == "__main__":
    main()
