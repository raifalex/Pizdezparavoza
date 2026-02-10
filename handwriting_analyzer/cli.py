"""
CLI Interface for Handwriting Psychology Analyzer

Provides a command-line interface using Rich for beautiful terminal output.

Usage:
    python -m handwriting_analyzer analyze sample.png
    python -m handwriting_analyzer analyze sample.png --output ./reports
    python -m handwriting_analyzer analyze sample.png --format json
    python -m handwriting_analyzer compare sample1.png sample2.png
"""

import sys
import os
import argparse

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    from rich.columns import Columns
    from rich.progress import Progress, SpinnerColumn, TextColumn
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

from handwriting_analyzer.analyzer import HandwritingAnalyzer


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="handwriting-analyzer",
        description="Graphological Handwriting Psychology Analyzer - "
                    "Analyze handwriting images for personality insights",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Analyze command
    analyze_parser = subparsers.add_parser(
        "analyze", help="Analyze a handwriting sample image"
    )
    analyze_parser.add_argument(
        "image", help="Path to the handwriting image file"
    )
    analyze_parser.add_argument(
        "--output", "-o", default=None,
        help="Directory to save report files"
    )
    analyze_parser.add_argument(
        "--format", "-f", choices=["text", "json", "html", "all"],
        default="text", help="Output format (default: text)"
    )

    # Compare command
    compare_parser = subparsers.add_parser(
        "compare", help="Compare multiple handwriting samples"
    )
    compare_parser.add_argument(
        "images", nargs="+", help="Paths to handwriting image files"
    )
    compare_parser.add_argument(
        "--output", "-o", default=None,
        help="Directory to save comparison report"
    )

    # Info command
    subparsers.add_parser(
        "info", help="Show information about the analysis methodology"
    )

    return parser


def run_analysis(args):
    """Run handwriting analysis on an image."""
    if not os.path.exists(args.image):
        print(f"Error: File not found: {args.image}")
        sys.exit(1)

    analyzer = HandwritingAnalyzer()

    if HAS_RICH:
        console = Console()
        console.print()
        console.print(Panel.fit(
            "[bold]Graphological Handwriting Psychology Analyzer[/bold]",
            border_style="blue",
        ))
        console.print()

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Processing image...", total=None)
            progress.update(task, description="Preprocessing image...")
            result = analyzer.analyze(args.image)
            progress.update(task, description="Analysis complete!")

        # Display results
        if args.format in ("text", "all"):
            console.print(result.text_report)

        if args.format == "json":
            console.print_json(result.json_report)

        if args.output:
            saved = analyzer.save_result(result, args.output)
            console.print()
            console.print(Panel(
                f"[green]Reports saved to:[/green]\n"
                f"  Text: {saved['text']}\n"
                f"  JSON: {saved['json']}\n"
                f"  HTML: {saved['html']}",
                title="Output Files",
                border_style="green",
            ))

        # Show Big Five summary as a rich table
        console.print()
        table = Table(title="Big Five Personality Profile", border_style="blue")
        table.add_column("Trait", style="bold")
        table.add_column("Score", justify="center")
        table.add_column("Bar", justify="left", min_width=20)
        table.add_column("Interpretation", style="italic")

        bf = result.profile.big_five
        colors = {
            "Openness to Experience": "magenta",
            "Conscientiousness": "green",
            "Extraversion": "yellow",
            "Agreeableness": "blue",
            "Neuroticism": "red",
        }
        for trait_name, score in bf.as_dict().items():
            color = colors.get(trait_name, "white")
            pct = f"{score:.0%}"
            filled = int(score * 20)
            bar = f"[{color}]{'█' * filled}[/{color}]{'░' * (20 - filled)}"
            if score >= 0.65:
                interp = "High"
            elif score <= 0.35:
                interp = "Low"
            else:
                interp = "Moderate"
            table.add_row(trait_name, pct, bar, interp)

        console.print(table)

    else:
        # Fallback without rich
        result = analyzer.analyze(args.image)

        if args.format in ("text", "all"):
            print(result.text_report)
        elif args.format == "json":
            print(result.json_report)

        if args.output:
            saved = analyzer.save_result(result, args.output)
            print(f"\nReports saved to: {args.output}")


def run_compare(args):
    """Compare multiple handwriting samples."""
    for img in args.images:
        if not os.path.exists(img):
            print(f"Error: File not found: {img}")
            sys.exit(1)

    analyzer = HandwritingAnalyzer()

    if HAS_RICH:
        console = Console()
        console.print(Panel.fit(
            "[bold]Handwriting Comparison Analysis[/bold]",
            border_style="blue",
        ))

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Analyzing samples...", total=len(args.images))
            results = []
            for i, img in enumerate(args.images):
                progress.update(task, description=f"Analyzing {os.path.basename(img)}...")
                results.append(analyzer.analyze(img))
                progress.advance(task)

        comparison = analyzer.compare_samples(results)

        # Display comparison
        console.print()
        console.print(f"[bold]Samples analyzed:[/bold] {comparison['sample_count']}")
        console.print()

        if comparison.get("consistent_features"):
            table = Table(title="Consistent Features", border_style="green")
            table.add_column("Feature", style="bold")
            table.add_column("Value")
            for cf in comparison["consistent_features"]:
                table.add_row(cf["feature"].title(), cf["value"].replace("_", " ").title())
            console.print(table)

        if comparison.get("variable_features"):
            console.print()
            table = Table(title="Variable Features", border_style="yellow")
            table.add_column("Feature", style="bold")
            table.add_column("Values")
            for vf in comparison["variable_features"]:
                vals = ", ".join(v.replace("_", " ").title() for v in vf["values"])
                table.add_row(vf["feature"].title(), vals)
            console.print(table)

        if comparison.get("average_big_five"):
            console.print()
            table = Table(title="Average Big Five Profile", border_style="blue")
            table.add_column("Trait", style="bold")
            table.add_column("Mean", justify="center")
            table.add_column("Std Dev", justify="center")
            table.add_column("Stable?", justify="center")
            for trait, data in comparison["average_big_five"].items():
                stable = "[green]Yes[/green]" if data["stable"] else "[yellow]No[/yellow]"
                table.add_row(
                    trait.title(), f"{data['mean']:.0%}",
                    f"{data['std']:.2f}", stable
                )
            console.print(table)

        if args.output:
            os.makedirs(args.output, exist_ok=True)
            import json
            path = os.path.join(args.output, "comparison_report.json")
            with open(path, "w") as f:
                json.dump(comparison, f, indent=2)
            console.print(f"\n[green]Comparison saved to {path}[/green]")
    else:
        results = [analyzer.analyze(img) for img in args.images]
        comparison = analyzer.compare_samples(results)
        import json
        print(json.dumps(comparison, indent=2))


def show_info():
    """Show methodology information."""
    info = """
GRAPHOLOGICAL HANDWRITING PSYCHOLOGY ANALYZER
=============================================

METHODOLOGY
-----------
This analyzer extracts measurable features from handwriting images and maps
them to psychological personality traits using two frameworks:

1. BIG FIVE (OCEAN) PERSONALITY MODEL
   - Openness to Experience: curiosity, creativity, intellectual interests
   - Conscientiousness: organization, dependability, self-discipline
   - Extraversion: sociability, assertiveness, positive emotions
   - Agreeableness: cooperation, trust, empathy
   - Neuroticism: emotional instability, anxiety, moodiness

2. TRADITIONAL GRAPHOLOGY TRAITS
   - Emotional: expressiveness, stability, intensity
   - Social: orientation, personal space needs, communication style
   - Intellectual: thinking style, creativity, attention to detail
   - Drive: energy level, determination, ambition
   - Self-image: confidence, discipline
   - Mood: optimism, current emotional state

FEATURES ANALYZED
-----------------
- Slant angle: Emotional expression direction
- Pressure: Emotional intensity and energy
- Size: Self-perception and social interaction style
- Spacing: Social boundary preferences
- Baseline: Mood and emotional stability
- Zones: Psychological drive distribution (Pulver model)
- Margins: Relationship with environment
- Connectivity: Thinking and reasoning style

SCIENTIFIC CONTEXT
------------------
Graphology is classified as a projective technique. While traditional
manual graphology has limited scientific validation, recent research using
machine learning has shown promising accuracy (80-84%) for predicting
Big Five traits from handwriting features (Gavrilescu & Vizireanu, 2018).

This tool uses computer vision (OpenCV) for objective feature measurement,
reducing the subjective bias inherent in manual graphology.

Results should be interpreted as personality hypotheses for self-reflection,
not as clinical diagnoses.

REFERENCES
----------
- Gavrilescu & Vizireanu (2018): Neural network Big Five prediction, 84%
- Samsuryadi et al. (2023): ML classification framework for graphology
- Max Pulver: Three-zone model (upper/middle/lower)
- Traditional graphology methodology and trait mapping
"""
    print(info)


def main():
    parser = create_parser()
    args = parser.parse_args()

    if args.command == "analyze":
        run_analysis(args)
    elif args.command == "compare":
        run_compare(args)
    elif args.command == "info":
        show_info()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
