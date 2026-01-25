"""
Performance Tracker for the Autonomous Thought Leadership Engine.

Tracks post performance, analyzes patterns, and provides insights
to improve future content generation.
"""

import os
import json
import sqlite3
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

import anthropic

from .config import ANTHROPIC_API_KEY, OUTPUT_DIR, RATE_LIMITS
from .utils import (
    setup_logging,
    format_timestamp,
    calculate_engagement_score,
    RateLimiter
)

logger = setup_logging(__name__)


class PerformanceTracker:
    """
    Analytics and learning system for content performance.

    Tracks metrics, identifies patterns, and generates insights
    to continuously improve content strategy.
    """

    def __init__(self, db_path: str):
        """
        Initialize the performance tracker.

        Args:
            db_path: Path to SQLite database
        """
        self.db_path = db_path
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.rate_limiter = RateLimiter(RATE_LIMITS['claude_requests_per_minute'])

        logger.info("Performance tracker initialized")

    def record_post_performance(
        self,
        post_id: int,
        platform: str,
        metrics: Dict[str, int]
    ) -> bool:
        """
        Record performance metrics for a published post.

        Args:
            post_id: Database post ID
            platform: Platform where posted
            metrics: Dict with views, likes, comments, shares, etc.

        Returns:
            Success boolean
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            # Calculate engagement score
            engagement_score = calculate_engagement_score(
                likes=metrics.get('likes', 0),
                comments=metrics.get('comments', 0),
                shares=metrics.get('shares', 0)
            )

            cursor.execute('''
                INSERT INTO performance_metrics
                (post_id, platform, posted_at, recorded_at, views, likes,
                 comments, shares, profile_visits, followers_gained, engagement_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                post_id,
                platform,
                metrics.get('posted_at', format_timestamp()),
                format_timestamp(),
                metrics.get('views', 0),
                metrics.get('likes', 0),
                metrics.get('comments', 0),
                metrics.get('shares', 0),
                metrics.get('profile_visits', 0),
                metrics.get('followers_gained', 0),
                engagement_score
            ))

            # Update the generated_posts table
            cursor.execute('''
                UPDATE generated_posts
                SET status = 'posted',
                    posted_at = ?,
                    engagement = ?
                WHERE id = ?
            ''', (
                metrics.get('posted_at', format_timestamp()),
                int(engagement_score),
                post_id
            ))

            conn.commit()
            logger.info(f"Recorded performance for post {post_id}: engagement={engagement_score}")
            return True

        except Exception as e:
            logger.error(f"Error recording performance: {e}")
            return False
        finally:
            conn.close()

    def analyze_top_performers(
        self,
        days: int = 30,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Identify highest-performing posts.

        Args:
            days: Number of days to analyze
            limit: Maximum posts to return

        Returns:
            List of top performing posts with metadata
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        try:
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()

            cursor.execute('''
                SELECT
                    gp.id, gp.stream, gp.platform, gp.content, gp.topic,
                    gp.generated_at, pm.likes, pm.comments, pm.shares,
                    pm.views, pm.engagement_score
                FROM generated_posts gp
                JOIN performance_metrics pm ON gp.id = pm.post_id
                WHERE gp.posted_at > ?
                ORDER BY pm.engagement_score DESC
                LIMIT ?
            ''', (cutoff_date, limit))

            posts = [dict(row) for row in cursor.fetchall()]

            # Extract common attributes
            if posts:
                self._extract_common_attributes(posts)

            return posts

        except Exception as e:
            logger.error(f"Error analyzing top performers: {e}")
            return []
        finally:
            conn.close()

    def _extract_common_attributes(
        self,
        posts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Extract common patterns from top posts."""
        attributes = {
            'avg_length': 0,
            'common_streams': {},
            'common_platforms': {},
            'top_topics': []
        }

        for post in posts:
            content = post.get('content', '')
            attributes['avg_length'] += len(content)

            stream = post.get('stream', 'unknown')
            attributes['common_streams'][stream] = attributes['common_streams'].get(stream, 0) + 1

            platform = post.get('platform', 'unknown')
            attributes['common_platforms'][platform] = attributes['common_platforms'].get(platform, 0) + 1

        if posts:
            attributes['avg_length'] //= len(posts)

        return attributes

    def extract_success_patterns(self) -> Dict[str, Any]:
        """
        Use Claude to analyze top performers and extract patterns.

        Returns:
            Insights dict with actionable recommendations
        """
        top_posts = self.analyze_top_performers(days=60, limit=15)

        if not top_posts:
            return {'error': 'Not enough data for analysis'}

        self.rate_limiter.wait()

        posts_text = ""
        for i, post in enumerate(top_posts[:10], 1):
            posts_text += f"\n--- Post {i} (engagement: {post.get('engagement_score', 0)}) ---\n"
            posts_text += f"Stream: {post.get('stream')}\n"
            posts_text += f"Platform: {post.get('platform')}\n"
            posts_text += f"Content: {post.get('content', '')[:300]}...\n"
            posts_text += f"Metrics: likes={post.get('likes', 0)}, comments={post.get('comments', 0)}, shares={post.get('shares', 0)}\n"

        prompt = f"""Analyze these top-performing posts to extract success patterns.

TOP PERFORMING POSTS:
{posts_text}

Find patterns and return JSON:
{{
    "topics_that_resonate": ["topic 1", "topic 2"],
    "optimal_post_length": {{
        "linkedin": "range",
        "twitter": "range",
        "facebook": "range"
    }},
    "effective_hooks": ["pattern 1", "pattern 2"],
    "successful_ctas": ["cta type 1", "cta type 2"],
    "best_posting_times": ["time 1", "time 2"],
    "stream_performance": {{
        "professional": "assessment",
        "cultural": "assessment",
        "educational": "assessment"
    }},
    "key_insights": [
        {{
            "insight": "description",
            "action": "what to do about it",
            "expected_impact": "high|medium|low"
        }}
    ],
    "recommendations": ["recommendation 1", "recommendation 2", "recommendation 3"]
}}"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if match:
                insights = json.loads(match.group())
                insights['analyzed_at'] = format_timestamp()
                insights['posts_analyzed'] = len(top_posts)

                # Store patterns in database
                self._store_success_patterns(insights)

                logger.info("Extracted success patterns from top performers")
                return insights

        except Exception as e:
            logger.error(f"Error extracting patterns: {e}")

        return {'error': 'Pattern extraction failed'}

    def _store_success_patterns(self, insights: Dict[str, Any]):
        """Store extracted patterns in database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            for key_insight in insights.get('key_insights', []):
                cursor.execute('''
                    INSERT INTO success_patterns
                    (pattern_type, pattern_value, avg_engagement, sample_size, identified_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    'insight',
                    json.dumps(key_insight),
                    0,  # Could calculate from posts
                    insights.get('posts_analyzed', 0),
                    format_timestamp()
                ))

            conn.commit()

        except Exception as e:
            logger.error(f"Error storing patterns: {e}")
        finally:
            conn.close()

    def identify_underperforming_patterns(self) -> Dict[str, Any]:
        """
        Analyze bottom performers to identify what's not working.

        Returns:
            Patterns to avoid
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        try:
            cursor.execute('''
                SELECT
                    gp.stream, gp.platform, gp.content, gp.topic,
                    pm.engagement_score
                FROM generated_posts gp
                JOIN performance_metrics pm ON gp.id = pm.post_id
                WHERE pm.engagement_score > 0
                ORDER BY pm.engagement_score ASC
                LIMIT 10
            ''')

            bottom_posts = [dict(row) for row in cursor.fetchall()]

            if not bottom_posts:
                return {'error': 'Not enough data'}

            self.rate_limiter.wait()

            posts_text = "\n".join([
                f"- Stream: {p['stream']}, Platform: {p['platform']}, "
                f"Score: {p['engagement_score']}, Content: {p['content'][:150]}..."
                for p in bottom_posts
            ])

            prompt = f"""Analyze these underperforming posts to identify patterns to AVOID.

BOTTOM PERFORMERS:
{posts_text}

Return JSON:
{{
    "topics_to_avoid": ["topic 1", "topic 2"],
    "ineffective_hooks": ["pattern 1", "pattern 2"],
    "poor_timing": ["time pattern 1"],
    "format_issues": ["issue 1", "issue 2"],
    "warnings": ["warning 1", "warning 2"]
}}"""

            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if match:
                return json.loads(match.group())

        except Exception as e:
            logger.error(f"Error analyzing underperformers: {e}")

        return {}

    def generate_monthly_report(self) -> Dict[str, Any]:
        """
        Create comprehensive monthly performance summary.

        Returns:
            Report dict with all metrics and insights
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        try:
            # Get date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)

            # Total metrics
            cursor.execute('''
                SELECT
                    COUNT(*) as total_posts,
                    SUM(pm.likes) as total_likes,
                    SUM(pm.comments) as total_comments,
                    SUM(pm.shares) as total_shares,
                    SUM(pm.views) as total_views,
                    AVG(pm.engagement_score) as avg_engagement
                FROM performance_metrics pm
                JOIN generated_posts gp ON pm.post_id = gp.id
                WHERE gp.posted_at > ?
            ''', (start_date.isoformat(),))

            totals = dict(cursor.fetchone())

            # Top 5 posts
            top_posts = self.analyze_top_performers(days=30, limit=5)

            # Stream breakdown
            cursor.execute('''
                SELECT
                    gp.stream,
                    COUNT(*) as post_count,
                    AVG(pm.engagement_score) as avg_engagement
                FROM generated_posts gp
                JOIN performance_metrics pm ON gp.id = pm.post_id
                WHERE gp.posted_at > ?
                GROUP BY gp.stream
            ''', (start_date.isoformat(),))

            stream_breakdown = {row['stream']: {
                'count': row['post_count'],
                'avg_engagement': row['avg_engagement']
            } for row in cursor.fetchall()}

            # Platform breakdown
            cursor.execute('''
                SELECT
                    pm.platform,
                    COUNT(*) as post_count,
                    AVG(pm.engagement_score) as avg_engagement
                FROM performance_metrics pm
                JOIN generated_posts gp ON pm.post_id = gp.id
                WHERE gp.posted_at > ?
                GROUP BY pm.platform
            ''', (start_date.isoformat(),))

            platform_breakdown = {row['platform']: {
                'count': row['post_count'],
                'avg_engagement': row['avg_engagement']
            } for row in cursor.fetchall()}

            # Viral hits (>10K views equivalent)
            cursor.execute('''
                SELECT COUNT(*) as viral_count
                FROM performance_metrics pm
                WHERE pm.engagement_score > 500
                AND pm.posted_at > ?
            ''', (start_date.isoformat(),))

            viral_count = cursor.fetchone()['viral_count']

            report = {
                'period': {
                    'start': start_date.isoformat(),
                    'end': end_date.isoformat()
                },
                'totals': totals,
                'top_posts': top_posts,
                'stream_performance': stream_breakdown,
                'platform_performance': platform_breakdown,
                'viral_posts': viral_count,
                'generated_at': format_timestamp()
            }

            # Generate recommendations
            insights = self.extract_success_patterns()
            if 'recommendations' in insights:
                report['recommendations'] = insights['recommendations']

            # Save report
            self._save_report(report)

            return report

        except Exception as e:
            logger.error(f"Error generating monthly report: {e}")
            return {'error': str(e)}
        finally:
            conn.close()

    def _save_report(self, report: Dict[str, Any]):
        """Save report to analytics directory."""
        try:
            month = datetime.now().strftime("%Y-%m")
            filepath = os.path.join(
                OUTPUT_DIR,
                'analytics',
                f'report_{month}.json'
            )

            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, default=str)

            logger.info(f"Saved monthly report to {filepath}")

        except Exception as e:
            logger.error(f"Error saving report: {e}")


# Import re for the pattern extraction
import re
