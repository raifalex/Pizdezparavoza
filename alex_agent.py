#!/usr/bin/env python3
"""
Alex Agent - Main Entry Point
Your personal AI content creation system

Usage:
    python alex_agent.py run              # Run the scheduler (production mode)
    python alex_agent.py test             # Test workflow immediately
    python alex_agent.py feed <text>      # Feed information about yourself
    python alex_agent.py feed-file <path> # Feed information from file
    python alex_agent.py generate         # Generate content without posting
    python alex_agent.py status           # Check system status
    python alex_agent.py skills list      # List installed skills/plugins
    python alex_agent.py skills install   # Install a skill from GitHub
    python alex_agent.py skills analyze   # Analyze skill safety
    python alex_agent.py skills explain   # Learn what skills are
"""

import sys
import os
from pathlib import Path
import argparse
from dotenv import load_dotenv

# Load environment variables
load_dotenv("alex_agent/config/.env")

from alex_agent.knowledge_base.persona import AlexPersona
from alex_agent.input_processors.processor import InputProcessor
from alex_agent.scheduler.daily_scheduler import AlexAgentScheduler
from alex_agent.skills_manager.cli import add_skills_parser, handle_skills_command
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import json

console = Console()


def display_banner():
    """Display welcome banner"""
    banner = """
    ╔═══════════════════════════════════════╗
    ║                                       ║
    ║         🤖  ALEX AGENT  🤖            ║
    ║                                       ║
    ║   Your Personal AI Content Creator    ║
    ║                                       ║
    ╚═══════════════════════════════════════╝
    """
    console.print(banner, style="bold cyan")


def run_scheduler():
    """Run the agent in production mode (scheduled posts)"""
    console.print(Panel.fit("Starting Alex Agent in Production Mode", style="bold green"))
    scheduler = AlexAgentScheduler()
    scheduler.run_forever()


def run_test():
    """Test the workflow immediately"""
    console.print(Panel.fit("Running Test Workflow", style="bold yellow"))
    scheduler = AlexAgentScheduler()
    scheduler.run_daily_workflow()


def feed_text(text: str, category: str = "general"):
    """Feed text information to the knowledge base"""
    console.print(Panel.fit("📝 Adding Information to Knowledge Base", style="bold blue"))

    persona = AlexPersona()
    processor = InputProcessor(persona)

    result = processor.process_text(text, category)
    console.print(f"[green]✓[/green] {result}")

    # Show updated statistics
    stats = persona.get_statistics()
    console.print("\n📊 Knowledge Base Statistics:")
    console.print(f"  Total memories: {stats['total_memories']}")
    console.print(f"  Interests: {stats['interests_count']}")
    console.print(f"  Expertise areas: {stats['expertise_count']}")


def feed_file(file_path: str, category: str = "general"):
    """Feed information from a file"""
    console.print(Panel.fit(f"📄 Processing File: {file_path}", style="bold blue"))

    persona = AlexPersona()
    processor = InputProcessor(persona)

    try:
        result = processor.process_file(file_path, category)
        console.print(f"[green]✓[/green] {result}")

        # Show updated statistics
        stats = persona.get_statistics()
        console.print("\n📊 Knowledge Base Statistics:")
        console.print(f"  Total memories: {stats['total_memories']}")
        console.print(f"  Interests: {stats['interests_count']}")
        console.print(f"  Expertise areas: {stats['expertise_count']}")

    except Exception as e:
        console.print(f"[red]✗[/red] Error processing file: {e}")


def feed_profile(profile_data: dict):
    """Feed structured profile data"""
    console.print(Panel.fit("👤 Updating Profile", style="bold blue"))

    persona = AlexPersona()
    processor = InputProcessor(persona)

    result = processor.process_structured_profile(profile_data)
    console.print(f"[green]✓[/green] {result}")

    # Show persona summary
    console.print("\n📋 Current Persona Summary:")
    console.print(persona.get_persona_summary())


def generate_content_only():
    """Generate content without posting"""
    console.print(Panel.fit("✍️ Generating Content (No Posting)", style="bold magenta"))

    scheduler = AlexAgentScheduler()

    # Generate content for all platforms
    from alex_agent.content_generators.generator import ContentGenerator

    generator = ContentGenerator(scheduler.persona)

    console.print("\n📝 Generating LinkedIn Post...")
    linkedin_post = generator.generate_linkedin_post()
    console.print(Panel(linkedin_post['content'], title="LinkedIn Post", border_style="blue"))

    console.print("\n🐦 Generating Twitter Post...")
    twitter_post = generator.generate_twitter_post()
    console.print(Panel(twitter_post['tweets'][0], title="Twitter Post", border_style="cyan"))

    console.print("\n😄 Generating Facebook Post...")
    facebook_post = generator.generate_facebook_post()
    console.print(Panel(facebook_post['content'], title="Facebook Post", border_style="magenta"))

    # Save to file
    save_dir = Path("data/preview_content")
    save_dir.mkdir(parents=True, exist_ok=True)

    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    with open(save_dir / f"preview_{timestamp}.json", 'w') as f:
        json.dump({
            "linkedin": linkedin_post,
            "twitter": twitter_post,
            "facebook": facebook_post
        }, f, indent=2)

    console.print(f"\n[green]✓[/green] Content saved to {save_dir / f'preview_{timestamp}.json'}")


def show_status():
    """Show system status and statistics"""
    console.print(Panel.fit("📊 Alex Agent Status", style="bold cyan"))

    # Knowledge base statistics
    persona = AlexPersona()
    stats = persona.get_statistics()

    table = Table(title="Knowledge Base Statistics")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Total Memories", str(stats['total_memories']))
    table.add_row("Total Inputs", str(stats['total_inputs']))
    table.add_row("Interests", str(stats['interests_count']))
    table.add_row("Expertise Areas", str(stats['expertise_count']))
    table.add_row("Vector DB Count", str(stats['vector_db_count']))
    table.add_row("Last Update", stats['last_update'])

    console.print(table)

    # Show persona summary
    console.print("\n📋 Persona Summary:")
    console.print(Panel(persona.get_persona_summary(), border_style="blue"))

    # Check if API keys are configured
    console.print("\n🔑 API Configuration:")
    api_status = {
        "Anthropic (Claude)": "✓" if os.getenv("ANTHROPIC_API_KEY") else "✗",
        "Twitter": "✓" if os.getenv("TWITTER_API_KEY") else "✗",
        "LinkedIn": "✓" if os.getenv("LINKEDIN_ACCESS_TOKEN") else "✗",
        "Facebook": "✓" if os.getenv("FACEBOOK_ACCESS_TOKEN") else "✗",
    }

    for service, status in api_status.items():
        color = "green" if status == "✓" else "red"
        console.print(f"  {service}: [{color}]{status}[/{color}]")


def main():
    display_banner()

    parser = argparse.ArgumentParser(description="Alex Agent - Personal AI Content Creator")
    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Run command
    subparsers.add_parser('run', help='Run the scheduler (production mode)')

    # Test command
    subparsers.add_parser('test', help='Test workflow immediately')

    # Feed commands
    feed_parser = subparsers.add_parser('feed', help='Feed text information')
    feed_parser.add_argument('text', help='Text to add to knowledge base')
    feed_parser.add_argument('--category', default='general', help='Category of information')

    feed_file_parser = subparsers.add_parser('feed-file', help='Feed information from file')
    feed_file_parser.add_argument('path', help='Path to file')
    feed_file_parser.add_argument('--category', default='general', help='Category of information')

    # Generate command
    subparsers.add_parser('generate', help='Generate content without posting')

    # Status command
    subparsers.add_parser('status', help='Show system status')

    # Skills management commands
    add_skills_parser(subparsers)

    args = parser.parse_args()

    if args.command == 'run':
        run_scheduler()
    elif args.command == 'test':
        run_test()
    elif args.command == 'feed':
        feed_text(args.text, args.category)
    elif args.command == 'feed-file':
        feed_file(args.path, args.category)
    elif args.command == 'generate':
        generate_content_only()
    elif args.command == 'status':
        show_status()
    elif args.command == 'skills':
        handle_skills_command(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
