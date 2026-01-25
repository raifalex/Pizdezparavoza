"""
Content Router for the Autonomous Thought Leadership Engine.

Manages stream balancing and topic selection to maintain optimal
content distribution across professional, cultural, and educational streams.
"""

import sqlite3
import random
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

from .config import STREAM_DISTRIBUTION, FOCUS_AREAS
from .utils import setup_logging, format_timestamp

logger = setup_logging(__name__)


class ContentRouter:
    """
    Routes content generation to maintain balance across streams.

    Responsibilities:
    - Track current stream balance
    - Select next stream based on targets and deficits
    - Suggest topics based on recent discoveries
    - Record generation for balance tracking
    """

    def __init__(self, db_path: str):
        """
        Initialize the content router.

        Args:
            db_path: Path to SQLite database
        """
        self.db_path = db_path
        self._init_database()

        logger.info("Content router initialized")

    def _init_database(self):
        """Ensure stream_balance table exists."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stream_balance (
                date DATE PRIMARY KEY,
                professional_count INTEGER DEFAULT 0,
                cultural_count INTEGER DEFAULT 0,
                educational_count INTEGER DEFAULT 0
            )
        ''')

        conn.commit()
        conn.close()

    def get_stream_balance(self, days: int = 7) -> Dict[str, Any]:
        """
        Get content stream balance for the last N days.

        Args:
            days: Number of days to analyze

        Returns:
            Dict with stream counts and targets
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cutoff_date = (datetime.now() - timedelta(days=days)).date().isoformat()

            # Get counts from generated_posts
            cursor.execute('''
                SELECT stream, COUNT(*) as count
                FROM generated_posts
                WHERE date(generated_at) > ?
                GROUP BY stream
            ''', (cutoff_date,))

            counts = {
                'professional': 0,
                'cultural': 0,
                'educational': 0
            }

            for row in cursor.fetchall():
                if row[0] in counts:
                    counts[row[0]] = row[1]

            # Add targets
            counts['target'] = STREAM_DISTRIBUTION
            counts['total'] = sum(counts[s] for s in ['professional', 'cultural', 'educational'])
            counts['days_analyzed'] = days

            return counts

        except Exception as e:
            logger.error(f"Error getting stream balance: {e}")
            return {
                'professional': 0,
                'cultural': 0,
                'educational': 0,
                'target': STREAM_DISTRIBUTION,
                'total': 0,
                'days_analyzed': days
            }
        finally:
            conn.close()

    def select_next_stream(self) -> str:
        """
        Select the next stream to generate content for.

        Algorithm:
        1. Get current balance
        2. Calculate deficit for each stream vs target
        3. Weight by deficit and random factor
        4. Consider day of week (weekends favor cultural)

        Returns:
            Stream name: 'professional', 'cultural', or 'educational'
        """
        balance = self.get_stream_balance(days=7)
        total = balance.get('total', 0)

        # If no posts yet, start with professional
        if total == 0:
            logger.info("No posts yet, selecting 'professional' stream")
            return 'professional'

        # Calculate current percentages
        current_pct = {}
        for stream in ['professional', 'cultural', 'educational']:
            current_pct[stream] = balance.get(stream, 0) / total if total > 0 else 0

        # Calculate deficits (how far below target)
        deficits = {}
        for stream, target in STREAM_DISTRIBUTION.items():
            deficits[stream] = target - current_pct.get(stream, 0)

        # Day of week adjustment (weekends favor cultural)
        day_of_week = datetime.now().weekday()
        if day_of_week >= 5:  # Saturday or Sunday
            deficits['cultural'] += 0.1
            deficits['professional'] -= 0.05

        # Weight selection by deficits
        weights = []
        streams = []
        for stream, deficit in deficits.items():
            # Ensure minimum weight
            weight = max(0.1, deficit + 0.5)
            weights.append(weight)
            streams.append(stream)

        # Weighted random selection
        total_weight = sum(weights)
        r = random.random() * total_weight

        cumulative = 0
        selected = 'professional'  # Default
        for stream, weight in zip(streams, weights):
            cumulative += weight
            if r <= cumulative:
                selected = stream
                break

        logger.info(f"Selected stream '{selected}' (deficits: {deficits})")
        return selected

    def suggest_topic(
        self,
        stream: str,
        knowledge_base=None
    ) -> str:
        """
        Suggest a topic based on recent discoveries and focus areas.

        Args:
            stream: Content stream
            knowledge_base: Optional KnowledgeBase instance

        Returns:
            Topic string
        """
        # Try to get from recent discoveries in knowledge base
        if knowledge_base:
            try:
                # Query for recent high-relevance discoveries
                results = knowledge_base.query_similar(
                    query=f"{stream} insights trends",
                    stream=stream,
                    source_type='discovered',
                    top_k=5
                )

                if results:
                    # Extract topics from results
                    for result in results:
                        topic = result.get('metadata', {}).get('topic', '')
                        if topic:
                            logger.info(f"Suggesting discovered topic: {topic}")
                            return topic

            except Exception as e:
                logger.debug(f"Error querying knowledge base: {e}")

        # Fallback to focus areas
        focus_areas = FOCUS_AREAS.get(stream, [])
        if focus_areas:
            topic = random.choice(focus_areas)
            logger.info(f"Suggesting focus area topic: {topic}")
            return topic

        # Ultimate fallback
        fallback_topics = {
            'professional': 'Enterprise Security Best Practices',
            'cultural': 'Life Lessons from Unexpected Places',
            'educational': 'Career Growth in Cybersecurity'
        }

        return fallback_topics.get(stream, 'Thought Leadership')

    def record_generation(
        self,
        stream: str,
        platform: str,
        content: str
    ):
        """
        Record a content generation for balance tracking.

        Args:
            stream: Content stream
            platform: Target platform
            content: Generated content (for length tracking)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            today = datetime.now().date().isoformat()

            # Update or insert stream_balance
            cursor.execute('''
                INSERT INTO stream_balance (date, professional_count, cultural_count, educational_count)
                VALUES (?, 0, 0, 0)
                ON CONFLICT(date) DO NOTHING
            ''', (today,))

            # Increment the appropriate counter
            column = f"{stream}_count"
            cursor.execute(f'''
                UPDATE stream_balance
                SET {column} = {column} + 1
                WHERE date = ?
            ''', (today,))

            conn.commit()
            logger.debug(f"Recorded generation: stream={stream}, platform={platform}")

        except Exception as e:
            logger.error(f"Error recording generation: {e}")
        finally:
            conn.close()

    def get_generation_stats(self, days: int = 30) -> Dict[str, Any]:
        """
        Get detailed generation statistics.

        Args:
            days: Number of days to analyze

        Returns:
            Statistics dict
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        try:
            cutoff_date = (datetime.now() - timedelta(days=days)).date().isoformat()

            # Daily counts
            cursor.execute('''
                SELECT date, professional_count, cultural_count, educational_count
                FROM stream_balance
                WHERE date > ?
                ORDER BY date DESC
            ''', (cutoff_date,))

            daily_counts = [dict(row) for row in cursor.fetchall()]

            # Calculate totals and averages
            totals = {'professional': 0, 'cultural': 0, 'educational': 0}
            for day in daily_counts:
                totals['professional'] += day.get('professional_count', 0)
                totals['cultural'] += day.get('cultural_count', 0)
                totals['educational'] += day.get('educational_count', 0)

            grand_total = sum(totals.values())

            return {
                'period_days': days,
                'daily_counts': daily_counts,
                'totals': totals,
                'grand_total': grand_total,
                'avg_posts_per_day': grand_total / max(len(daily_counts), 1),
                'stream_percentages': {
                    stream: (count / grand_total * 100) if grand_total > 0 else 0
                    for stream, count in totals.items()
                }
            }

        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {'error': str(e)}
        finally:
            conn.close()

    def get_recommended_platforms(
        self,
        stream: str,
        topic: str
    ) -> List[str]:
        """
        Get recommended platforms for a stream/topic combination.

        Args:
            stream: Content stream
            topic: Content topic

        Returns:
            Ordered list of recommended platforms
        """
        # Platform preferences by stream
        preferences = {
            'professional': ['linkedin', 'twitter', 'facebook'],
            'cultural': ['facebook', 'linkedin', 'twitter'],
            'educational': ['linkedin', 'twitter', 'facebook']
        }

        return preferences.get(stream, ['linkedin', 'twitter', 'facebook'])

    def should_generate_now(self) -> bool:
        """
        Determine if content should be generated now based on timing.

        Returns:
            Boolean indicating if generation is recommended
        """
        now = datetime.now()
        hour = now.hour
        day = now.weekday()

        # Avoid generating late at night (11pm-6am)
        if hour < 6 or hour >= 23:
            return False

        # Optimal hours: 7-9am, 11am-1pm, 5-7pm
        optimal_hours = [7, 8, 9, 11, 12, 13, 17, 18, 19]
        if hour in optimal_hours:
            return True

        # Check if we've already generated enough today
        balance = self.get_stream_balance(days=1)
        today_total = balance.get('total', 0)

        # Aim for 1-2 posts per day
        if today_total < 2:
            return True

        return False
