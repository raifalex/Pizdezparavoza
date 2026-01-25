"""
Scheduler for the Autonomous Thought Leadership Engine.

Manages automated task scheduling for research, content generation,
and trend monitoring.
"""

import time
from datetime import datetime
from typing import Optional, Callable

import schedule

from .config import RESEARCH_CONFIG
from .utils import setup_logging, format_timestamp

logger = setup_logging(__name__)


class AgentScheduler:
    """
    Priority-based task scheduler for the content agent.

    Schedules:
    - Trend detection (every 15 minutes)
    - Research cycles (varies by stream)
    - Content generation (scheduled times)
    - Performance analysis (daily/weekly)
    """

    def __init__(
        self,
        research_agent,
        content_generator,
        trend_detector,
        content_router=None,
        performance_tracker=None
    ):
        """
        Initialize the scheduler with agent instances.

        Args:
            research_agent: ResearchAgent instance
            content_generator: ContentGenerator instance
            trend_detector: TrendDetector instance
            content_router: Optional ContentRouter instance
            performance_tracker: Optional PerformanceTracker instance
        """
        self.research_agent = research_agent
        self.content_generator = content_generator
        self.trend_detector = trend_detector
        self.content_router = content_router
        self.performance_tracker = performance_tracker

        self._running = False
        self._last_breaking_news = None

        logger.info("Agent scheduler initialized")

    def _safe_run(self, func: Callable, name: str):
        """
        Safely run a scheduled function with error handling.

        Args:
            func: Function to run
            name: Name for logging
        """
        try:
            logger.info(f"[Scheduler] Starting: {name}")
            start_time = time.time()
            func()
            elapsed = time.time() - start_time
            logger.info(f"[Scheduler] Completed: {name} ({elapsed:.1f}s)")
        except Exception as e:
            logger.error(f"[Scheduler] Error in {name}: {e}")

    def setup_schedules(self):
        """Configure all scheduled tasks."""
        logger.info("Setting up scheduled tasks...")

        # ============================================
        # TREND DETECTION (Real-time monitoring)
        # ============================================

        # Check for breaking news every 15 minutes
        schedule.every(15).minutes.do(
            self._safe_run,
            self._check_breaking_news,
            "Breaking News Check"
        )

        # ============================================
        # RESEARCH CYCLES
        # ============================================

        # Professional stream: Every 2 hours
        schedule.every(2).hours.do(
            self._safe_run,
            lambda: self.research_agent.research_stream('professional'),
            "Professional Research"
        )

        # Cultural stream: Every 6 hours
        schedule.every(6).hours.do(
            self._safe_run,
            lambda: self.research_agent.research_stream('cultural'),
            "Cultural Research"
        )

        # Educational stream: Every 12 hours
        schedule.every(12).hours.do(
            self._safe_run,
            lambda: self.research_agent.research_stream('educational'),
            "Educational Research"
        )

        # ============================================
        # CONTENT GENERATION
        # ============================================

        # Balanced generation every 8 hours
        schedule.every(8).hours.do(
            self._safe_run,
            self._generate_balanced_content,
            "Balanced Content Generation"
        )

        # Specific scheduled posts for optimal timing
        # Monday morning professional post
        schedule.every().monday.at("09:00").do(
            self._safe_run,
            lambda: self._generate_scheduled('professional'),
            "Monday Professional Post"
        )

        # Wednesday evening cultural post
        schedule.every().wednesday.at("19:00").do(
            self._safe_run,
            lambda: self._generate_scheduled('cultural'),
            "Wednesday Cultural Post"
        )

        # Friday morning educational post
        schedule.every().friday.at("10:00").do(
            self._safe_run,
            lambda: self._generate_scheduled('educational'),
            "Friday Educational Post"
        )

        # ============================================
        # ANALYTICS
        # ============================================

        if self.performance_tracker:
            # Daily performance check at 11pm
            schedule.every().day.at("23:00").do(
                self._safe_run,
                self._daily_performance_check,
                "Daily Performance Check"
            )

            # Weekly pattern analysis on Sunday at 9am
            schedule.every().sunday.at("09:00").do(
                self._safe_run,
                self._weekly_analysis,
                "Weekly Pattern Analysis"
            )

            # Monthly report on the 1st at 8am
            schedule.every().day.at("08:00").do(
                self._safe_run,
                self._check_monthly_report,
                "Monthly Report Check"
            )

        logger.info(f"Configured {len(schedule.get_jobs())} scheduled tasks")

    def _check_breaking_news(self):
        """Check for breaking news requiring immediate response."""
        news = self.trend_detector.detect_breaking_security_news(hours_back=2)

        urgent_news = [n for n in news if n.get('urgency', 0) >= 8]

        if urgent_news:
            # Check if we've already responded to this
            latest = urgent_news[0]
            if self._last_breaking_news != latest.get('title'):
                logger.warning(f"URGENT: Breaking news detected - {latest.get('title')}")

                # Generate response angle
                angle = self.trend_detector.suggest_timely_response(latest)

                # Could trigger immediate content generation here
                # For now, just log the opportunity
                logger.info(f"Response angle: {angle.get('headline', 'N/A')}")

                self._last_breaking_news = latest.get('title')

    def _generate_balanced_content(self):
        """Generate content using stream balancing."""
        if self.content_router and self.content_router.should_generate_now():
            result = self.content_generator.generate_balanced_post()
            logger.info(f"Generated balanced post: {result.get('topic')} ({result.get('stream')})")

    def _generate_scheduled(self, stream: str):
        """Generate scheduled content for a specific stream."""
        topic = None
        if self.content_router:
            topic = self.content_router.suggest_topic(stream)

        if not topic:
            topic = f"{stream.capitalize()} Insights"

        content = self.content_generator.generate_post(topic, stream, 'linkedin')
        logger.info(f"Generated scheduled {stream} post: {topic}")

    def _daily_performance_check(self):
        """Run daily performance analytics."""
        if self.performance_tracker:
            top_posts = self.performance_tracker.analyze_top_performers(days=1, limit=3)
            logger.info(f"Daily top posts: {len(top_posts)} posts analyzed")

    def _weekly_analysis(self):
        """Run weekly pattern analysis."""
        if self.performance_tracker:
            patterns = self.performance_tracker.extract_success_patterns()
            logger.info(f"Weekly analysis complete: {len(patterns.get('key_insights', []))} insights")

    def _check_monthly_report(self):
        """Generate monthly report if it's the 1st of the month."""
        if datetime.now().day == 1 and self.performance_tracker:
            report = self.performance_tracker.generate_monthly_report()
            logger.info(f"Monthly report generated: {report.get('totals', {}).get('total_posts', 0)} posts")

    def run_once(self, task_name: str):
        """
        Run a specific task immediately.

        Args:
            task_name: Name of task to run
        """
        tasks = {
            'breaking_news': self._check_breaking_news,
            'research_professional': lambda: self.research_agent.research_stream('professional'),
            'research_cultural': lambda: self.research_agent.research_stream('cultural'),
            'research_educational': lambda: self.research_agent.research_stream('educational'),
            'research_all': self.research_agent.run_full_research_cycle,
            'generate_balanced': self._generate_balanced_content,
            'generate_professional': lambda: self._generate_scheduled('professional'),
            'generate_cultural': lambda: self._generate_scheduled('cultural'),
            'generate_educational': lambda: self._generate_scheduled('educational'),
            'trends': self.trend_detector.run_full_trend_detection,
        }

        if task_name in tasks:
            self._safe_run(tasks[task_name], task_name)
        else:
            logger.error(f"Unknown task: {task_name}")
            logger.info(f"Available tasks: {', '.join(tasks.keys())}")

    def run(self):
        """
        Start the scheduler loop.

        Runs indefinitely until interrupted.
        """
        self.setup_schedules()
        self._running = True

        logger.info(f"[{datetime.now()}] Agent scheduler started")
        logger.info("Press Ctrl+C to stop")

        # Run initial tasks
        logger.info("Running initial breaking news check...")
        self._safe_run(self._check_breaking_news, "Initial Breaking News Check")

        while self._running:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except KeyboardInterrupt:
                logger.info("Scheduler interrupted by user")
                self._running = False
            except Exception as e:
                logger.error(f"Scheduler error: {e}")
                time.sleep(60)  # Continue after error

        logger.info("Scheduler stopped")

    def stop(self):
        """Stop the scheduler."""
        self._running = False
        logger.info("Scheduler stop requested")

    def get_status(self) -> dict:
        """
        Get scheduler status and next scheduled runs.

        Returns:
            Status dict with job information
        """
        jobs = schedule.get_jobs()
        return {
            'running': self._running,
            'job_count': len(jobs),
            'next_runs': [
                {
                    'job': str(job),
                    'next_run': str(job.next_run) if job.next_run else 'N/A'
                }
                for job in jobs[:10]
            ],
            'timestamp': format_timestamp()
        }
