"""
Alex Agent - Daily Scheduler
Orchestrates the entire daily workflow:
1. Morning: Research trending topics
2. Throughout day: Generate and post content
3. Evening: Analyze performance (future feature)
"""

import schedule
import time
from datetime import datetime
from typing import Dict, Any
import yaml
import json
import os
from pathlib import Path

# Import Alex Agent modules
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

from alex_agent.knowledge_base.persona import AlexPersona
from alex_agent.content_generators.generator import ContentGenerator
from alex_agent.research_engine.researcher import ResearchEngine, ContentIdeaGenerator
from alex_agent.posting_agents.poster import PostingCoordinator
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


class AlexAgentScheduler:
    """
    Main scheduler that orchestrates daily content creation and posting
    """

    def __init__(self, config_path: str = "alex_agent/config/config.yaml"):
        console.print(Panel.fit("🤖 Initializing Alex Agent...", style="bold cyan"))

        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        # Initialize components
        self.persona = AlexPersona(data_dir="data")
        self.content_generator = ContentGenerator(self.persona, config_path)
        self.research_engine = ResearchEngine(self.config)
        self.idea_generator = ContentIdeaGenerator(self.research_engine, self.persona)
        self.posting_coordinator = PostingCoordinator(self.config)

        # State
        self.daily_content_plan = None
        self.generated_content = []

        console.print("[green]✓[/green] Alex Agent initialized successfully!")

    def morning_research(self):
        """
        Morning routine: Research trending topics and create content plan
        """
        console.print(Panel.fit("☀️ Starting Morning Research...", style="bold yellow"))

        try:
            # Generate daily content plan
            self.daily_content_plan = self.idea_generator.generate_daily_content_plan()

            # Save the plan
            plan_file = f"data/plans/plan_{datetime.now().strftime('%Y%m%d')}.json"
            os.makedirs("data/plans", exist_ok=True)

            with open(plan_file, 'w') as f:
                json.dump(self.daily_content_plan, indent=2, fp=f)

            # Display summary
            console.print(f"\n[green]✓[/green] Research complete!")
            console.print(f"Found {len(self.daily_content_plan['opportunities'])} content opportunities")

            return self.daily_content_plan

        except Exception as e:
            console.print(f"[red]✗[/red] Error in morning research: {e}")
            return None

    def generate_and_post_linkedin(self):
        """
        Generate and post LinkedIn content
        """
        console.print(Panel.fit("💼 Generating LinkedIn Post...", style="bold blue"))

        try:
            # Get topic from daily plan
            topic = None
            research_context = None

            if self.daily_content_plan:
                linkedin_suggestions = self.daily_content_plan["suggested_posts"].get("linkedin", [])
                if linkedin_suggestions:
                    topic = linkedin_suggestions[0]["topic"]
                    research_context = linkedin_suggestions[0].get("angle", "")

            # Generate content
            post_content = self.content_generator.generate_linkedin_post(
                topic=topic,
                research_context=research_context
            )

            # Post to LinkedIn
            result = self.posting_coordinator.post_content(post_content)

            if result.get("success"):
                console.print(f"[green]✓[/green] LinkedIn post published!")
                console.print(f"Preview: {post_content['content'][:100]}...")
            else:
                console.print(f"[red]✗[/red] Failed to post to LinkedIn: {result.get('error')}")

            # Save generated content
            self._save_generated_content(post_content, result)

            return result

        except Exception as e:
            console.print(f"[red]✗[/red] Error generating LinkedIn post: {e}")
            return {"success": False, "error": str(e)}

    def generate_and_post_twitter(self):
        """
        Generate and post Twitter content
        """
        console.print(Panel.fit("🐦 Generating Twitter Post...", style="bold cyan"))

        try:
            # Get topic from daily plan
            topic = None
            research_context = None

            if self.daily_content_plan:
                twitter_suggestions = self.daily_content_plan["suggested_posts"].get("twitter", [])
                if twitter_suggestions:
                    topic = twitter_suggestions[0]["topic"]
                    research_context = twitter_suggestions[0].get("angle", "")

            # Generate content (decide if thread or single tweet)
            is_thread = len(topic) > 100 if topic else False

            tweet_content = self.content_generator.generate_twitter_post(
                topic=topic,
                research_context=research_context,
                thread=is_thread
            )

            # Post to Twitter
            result = self.posting_coordinator.post_content(tweet_content)

            if result.get("success"):
                console.print(f"[green]✓[/green] Twitter post published!")
                console.print(f"Preview: {tweet_content['tweets'][0][:100]}...")
            else:
                console.print(f"[red]✗[/red] Failed to post to Twitter: {result.get('error')}")

            # Save generated content
            self._save_generated_content(tweet_content, result)

            return result

        except Exception as e:
            console.print(f"[red]✗[/red] Error generating Twitter post: {e}")
            return {"success": False, "error": str(e)}

    def generate_and_post_facebook(self):
        """
        Generate and post Facebook content
        """
        console.print(Panel.fit("😄 Generating Hilarious Facebook Post...", style="bold magenta"))

        try:
            # Get topic from daily plan (or use random funny topic)
            topic = "something funny and relatable"

            if self.daily_content_plan:
                facebook_suggestions = self.daily_content_plan["suggested_posts"].get("facebook", [])
                if facebook_suggestions:
                    topic = facebook_suggestions[0]["topic"]

            # Generate content
            post_content = self.content_generator.generate_facebook_post(topic=topic)

            # Post to Facebook
            result = self.posting_coordinator.post_content(post_content)

            if result.get("success"):
                console.print(f"[green]✓[/green] Facebook post published!")
                console.print(f"Preview: {post_content['content'][:100]}...")
            else:
                console.print(f"[red]✗[/red] Failed to post to Facebook: {result.get('error')}")

            # Save generated content
            self._save_generated_content(post_content, result)

            return result

        except Exception as e:
            console.print(f"[red]✗[/red] Error generating Facebook post: {e}")
            return {"success": False, "error": str(e)}

    def _save_generated_content(self, content: Dict, result: Dict):
        """Save generated content and results for review"""
        save_dir = Path("data/generated_content")
        save_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        platform = content.get("platform", "unknown")

        save_data = {
            "content": content,
            "posting_result": result,
            "generated_at": timestamp
        }

        save_file = save_dir / f"{platform}_{timestamp}.json"

        with open(save_file, 'w') as f:
            json.dump(save_data, indent=2, fp=f)

    def run_daily_workflow(self):
        """
        Run the complete daily workflow
        """
        console.print(Panel.fit(
            f"🚀 Running Daily Workflow - {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            style="bold green"
        ))

        # 1. Morning research
        self.morning_research()

        # 2. Generate and post LinkedIn
        time.sleep(2)  # Small delay between operations
        self.generate_and_post_linkedin()

        # 3. Generate and post Twitter (3x per day, but starting with 1)
        time.sleep(2)
        self.generate_and_post_twitter()

        # 4. Generate and post Facebook
        time.sleep(2)
        self.generate_and_post_facebook()

        # Summary
        console.print(Panel.fit(
            "✅ Daily workflow completed!",
            style="bold green"
        ))

    def setup_schedule(self):
        """
        Set up the daily schedule based on config
        """
        post_times = self.config['content']['post_times']

        # Morning research
        research_time = self.config['research']['daily_research_time']
        schedule.every().day.at(research_time).do(self.morning_research)
        console.print(f"📅 Scheduled: Daily research at {research_time}")

        # LinkedIn posts
        for post_time in post_times.get('linkedin', []):
            schedule.every().day.at(post_time).do(self.generate_and_post_linkedin)
            console.print(f"📅 Scheduled: LinkedIn post at {post_time}")

        # Twitter posts
        for post_time in post_times.get('twitter', []):
            schedule.every().day.at(post_time).do(self.generate_and_post_twitter)
            console.print(f"📅 Scheduled: Twitter post at {post_time}")

        # Facebook posts
        for post_time in post_times.get('facebook', []):
            schedule.every().day.at(post_time).do(self.generate_and_post_facebook)
            console.print(f"📅 Scheduled: Facebook post at {post_time}")

    def run_forever(self):
        """
        Run the scheduler continuously
        """
        self.setup_schedule()

        console.print(Panel.fit(
            "🤖 Alex Agent is now running!\nPress Ctrl+C to stop.",
            style="bold green"
        ))

        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            console.print("\n[yellow]Stopping Alex Agent...[/yellow]")
            console.print("[green]✓[/green] Alex Agent stopped successfully!")


if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv("alex_agent/config/.env")

    # Initialize and run
    agent = AlexAgentScheduler()

    # For testing: run workflow immediately
    # agent.run_daily_workflow()

    # For production: run on schedule
    agent.run_forever()
