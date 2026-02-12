"""
CLI interface for skills management.

Integrates with alex_agent.py to provide skill management commands:
    python alex_agent.py skills list
    python alex_agent.py skills install <github-url>
    python alex_agent.py skills remove <name>
    python alex_agent.py skills analyze <path-or-url>
    python alex_agent.py skills explain
"""

import argparse
import sys

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from alex_agent.skills_manager.manager import SkillsManager
from alex_agent.skills_manager.models import InstallScope, SafetyLevel
from alex_agent.skills_manager.safety_analyzer import SkillSafetyAnalyzer

console = Console()


def add_skills_parser(subparsers):
    """Add skills subcommands to the main argument parser."""
    skills_parser = subparsers.add_parser(
        "skills",
        help="Manage Claude Code skills and plugins",
    )
    skills_sub = skills_parser.add_subparsers(dest="skills_command")

    # skills list
    skills_sub.add_parser("list", help="List installed skills")

    # skills install
    install_p = skills_sub.add_parser("install", help="Install a skill from GitHub or local path")
    install_p.add_argument("source", help="GitHub URL or local path")
    install_p.add_argument(
        "--scope",
        choices=["project", "user"],
        default="project",
        help="Install scope (default: project)",
    )
    install_p.add_argument(
        "--subdir",
        default="",
        help="Subdirectory within repo (if skill is not at root)",
    )
    install_p.add_argument(
        "--skip-safety",
        action="store_true",
        help="Skip safety analysis before installing",
    )

    # skills remove
    remove_p = skills_sub.add_parser("remove", help="Remove an installed skill")
    remove_p.add_argument("name", help="Name of skill to remove")

    # skills analyze
    analyze_p = skills_sub.add_parser("analyze", help="Analyze skill safety (without installing)")
    analyze_p.add_argument("source", help="GitHub URL or local path to analyze")
    analyze_p.add_argument(
        "--subdir",
        default="",
        help="Subdirectory within repo",
    )

    # skills info
    info_p = skills_sub.add_parser("info", help="Show detailed info about an installed skill")
    info_p.add_argument("name", help="Name of skill")

    # skills explain
    skills_sub.add_parser("explain", help="Explain what Claude Code skills are")

    return skills_parser


def handle_skills_command(args):
    """Route skills subcommands to the appropriate handler."""
    if args.skills_command == "list":
        _cmd_list()
    elif args.skills_command == "install":
        _cmd_install(args)
    elif args.skills_command == "remove":
        _cmd_remove(args)
    elif args.skills_command == "analyze":
        _cmd_analyze(args)
    elif args.skills_command == "info":
        _cmd_info(args)
    elif args.skills_command == "explain":
        _cmd_explain()
    else:
        console.print("[yellow]Usage: python alex_agent.py skills <command>[/yellow]")
        console.print("Commands: list, install, remove, analyze, info, explain")


def _cmd_list():
    """List all installed skills."""
    manager = SkillsManager()
    skills = manager.list_installed()

    if not skills:
        console.print(Panel(
            "No skills installed yet.\n\n"
            "Install one with:\n"
            "  python alex_agent.py skills install <github-url>\n\n"
            "Or learn about skills:\n"
            "  python alex_agent.py skills explain",
            title="Skills",
            border_style="yellow",
        ))
        return

    table = Table(title="Installed Skills & Plugins")
    table.add_column("Name", style="cyan", min_width=20)
    table.add_column("Type", style="magenta")
    table.add_column("Scope", style="green")
    table.add_column("Version", style="yellow")
    table.add_column("Source", style="dim", max_width=40)

    for skill in skills:
        source_display = skill.source
        if len(source_display) > 40:
            source_display = "..." + source_display[-37:]

        table.add_row(
            skill.name,
            skill.skill_type.value,
            skill.scope.value,
            skill.version or "-",
            source_display,
        )

    console.print(table)


def _cmd_install(args):
    """Install a skill from GitHub or local path."""
    manager = SkillsManager()
    analyzer = SkillSafetyAnalyzer()
    scope = InstallScope.USER if args.scope == "user" else InstallScope.PROJECT

    source = args.source
    is_github = source.startswith("http") or source.startswith("git@")

    # Safety analysis first (unless skipped)
    if not args.skip_safety:
        console.print(Panel("Running safety analysis...", style="yellow"))
        try:
            if is_github:
                report = analyzer.analyze_github_url(source, args.subdir)
            else:
                report = analyzer.analyze(source)

            _display_safety_report(report)

            if report.overall_level == SafetyLevel.DANGEROUS:
                console.print("\n[bold red]This skill has DANGEROUS findings.[/bold red]")
                console.print("Use --skip-safety to install anyway (at your own risk).")
                return

        except Exception as e:
            console.print(f"[yellow]Safety analysis warning: {e}[/yellow]")
            console.print("Proceeding with installation...")

    # Install
    console.print(Panel(f"Installing from {source}...", style="blue"))
    try:
        if is_github:
            installed = manager.install_from_github(source, scope, args.subdir)
        else:
            installed = manager.install_from_local(source, scope)

        console.print(f"\n[green]Installed:[/green] {installed.name}")
        console.print(f"  Type: {installed.skill_type.value}")
        console.print(f"  Scope: {installed.scope.value}")
        console.print(f"  Path: {installed.install_path}")

        if installed.metadata and installed.metadata.description:
            console.print(f"  Description: {installed.metadata.description}")

        console.print(f"\n[green]Done.[/green] Skill is ready to use.")

    except Exception as e:
        console.print(f"[red]Installation failed: {e}[/red]")
        sys.exit(1)


def _cmd_remove(args):
    """Remove an installed skill."""
    manager = SkillsManager()

    if manager.remove(args.name):
        console.print(f"[green]Removed:[/green] {args.name}")
    else:
        console.print(f"[red]Skill not found:[/red] {args.name}")
        sys.exit(1)


def _cmd_analyze(args):
    """Analyze a skill without installing."""
    analyzer = SkillSafetyAnalyzer()

    source = args.source
    is_github = source.startswith("http") or source.startswith("git@")

    console.print(Panel(f"Analyzing: {source}", style="cyan"))

    try:
        if is_github:
            report = analyzer.analyze_github_url(source, args.subdir)
        else:
            report = analyzer.analyze(source)

        _display_safety_report(report)

    except Exception as e:
        console.print(f"[red]Analysis failed: {e}[/red]")
        sys.exit(1)


def _cmd_info(args):
    """Show info about an installed skill."""
    manager = SkillsManager()
    skill = manager.get_skill_info(args.name)

    if not skill:
        console.print(f"[red]Skill not found:[/red] {args.name}")
        sys.exit(1)

    console.print(Panel(f"Skill: {skill.name}", style="cyan"))
    console.print(f"  Type: {skill.skill_type.value}")
    console.print(f"  Scope: {skill.scope.value}")
    console.print(f"  Source: {skill.source}")
    console.print(f"  Path: {skill.install_path}")
    console.print(f"  Version: {skill.version or 'N/A'}")

    if skill.metadata:
        m = skill.metadata
        console.print(f"\n  Description: {m.description or 'N/A'}")
        console.print(f"  User-invocable: {m.user_invocable}")
        console.print(f"  Auto-invoke: {not m.disable_model_invocation}")
        if m.allowed_tools:
            console.print(f"  Allowed tools: {', '.join(m.allowed_tools)}")
        if m.argument_hint:
            console.print(f"  Argument hint: {m.argument_hint}")
        if m.context:
            console.print(f"  Context: {m.context}")
        if m.model:
            console.print(f"  Model override: {m.model}")


def _cmd_explain():
    """Explain what Claude Code skills are."""
    explanation = """
[bold cyan]What are Claude Code Skills?[/bold cyan]

Skills are extensions that add new capabilities to Claude Code.
Think of them as "instruction packs" that teach Claude new workflows.

[bold]Types of Extensions:[/bold]

  [cyan]1. Skills[/cyan] (SKILL.md files)
     - Instructions Claude follows for specific tasks
     - Invoked via /skill-name or automatically by Claude
     - Can restrict which tools Claude uses
     - Example: /explain-code, /review-pr, /deploy

  [cyan]2. Plugins[/cyan] (packaged extensions)
     - Bundle of skills + hooks + MCP servers + agents
     - Shareable across projects and teams
     - Have a plugin.json manifest with metadata
     - Skills namespaced as /plugin-name:skill-name

  [cyan]3. Hooks[/cyan] (lifecycle automation)
     - Shell commands that run on events (before/after tool use, etc.)
     - Can block dangerous operations (PreToolUse)
     - Can auto-format code (PostToolUse)
     - Can verify work is complete (Stop)

  [cyan]4. MCP Servers[/cyan] (external tool connections)
     - Connect Claude to external APIs and databases
     - Examples: GitHub, Slack, PostgreSQL, Sentry
     - Run locally or connect to remote services

[bold]Where Skills Live:[/bold]

  .claude/skills/       -> Project-level (this repo only)
  ~/.claude/skills/     -> User-level (all your projects)
  plugin/skills/        -> Inside a plugin package

[bold]Skill Safety:[/bold]

  Before installing any skill, this tool can analyze it:
  [green]SAFE[/green]      - Read-only, no shell commands
  [yellow]CAUTION[/yellow]   - Has shell commands or write access (review first)
  [red]DANGEROUS[/red] - Unrestricted shell/network access (high risk)

[bold]Commands:[/bold]

  python alex_agent.py skills install <url>    Install from GitHub
  python alex_agent.py skills analyze <url>    Check safety first
  python alex_agent.py skills list             See what's installed
  python alex_agent.py skills remove <name>    Uninstall a skill
  python alex_agent.py skills info <name>      Detailed skill info

[bold]Example:[/bold]

  # Analyze a skill before installing
  python alex_agent.py skills analyze https://github.com/backnotprop/plannotator

  # Install if it looks safe
  python alex_agent.py skills install https://github.com/backnotprop/plannotator

  # Or install for all projects
  python alex_agent.py skills install https://github.com/a5c-ai/babysitter --scope user
"""
    console.print(Panel(explanation, title="Claude Code Skills - Explained", border_style="cyan"))


def _display_safety_report(report):
    """Display a safety report with rich formatting."""
    level = report.overall_level
    level_styles = {
        SafetyLevel.SAFE: ("green", "SAFE"),
        SafetyLevel.CAUTION: ("yellow", "CAUTION"),
        SafetyLevel.DANGEROUS: ("red", "DANGEROUS"),
        SafetyLevel.UNKNOWN: ("dim", "UNKNOWN"),
    }
    style, label = level_styles.get(level, ("dim", "?"))

    console.print(Panel(
        f"[bold {style}]{label}[/bold {style}]",
        title=f"Safety: {report.name}",
        border_style=style,
    ))

    # Findings table
    if report.findings:
        table = Table(title="Findings")
        table.add_column("Level", style="bold", min_width=10)
        table.add_column("Category", style="cyan")
        table.add_column("Details", max_width=60)
        table.add_column("File", style="dim")

        for f in report.findings:
            lvl_style = {
                SafetyLevel.SAFE: "green",
                SafetyLevel.CAUTION: "yellow",
                SafetyLevel.DANGEROUS: "red",
            }.get(f.severity, "dim")

            table.add_row(
                Text(f.severity.value.upper(), style=lvl_style),
                f.category,
                f.message[:60],
                f.file_path or "",
            )

        console.print(table)

    # Summary counts
    counts = report.finding_counts
    console.print(f"\nFindings: "
                  f"[red]{counts.get('dangerous', 0)} dangerous[/red] | "
                  f"[yellow]{counts.get('caution', 0)} caution[/yellow] | "
                  f"[green]{counts.get('safe', 0)} safe[/green]")

    if report.shell_commands_found:
        console.print(f"\nShell commands ({len(report.shell_commands_found)}):")
        for cmd in report.shell_commands_found[:5]:
            console.print(f"  $ {cmd}")

    if report.tool_restrictions:
        console.print(f"\nTool restrictions: {', '.join(report.tool_restrictions)}")

    console.print(f"\n[bold]Recommendation:[/bold]\n{report.recommendation}")
