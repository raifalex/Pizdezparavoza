"""
Content Strategist for the Autonomous Thought Leadership Engine.

Plans content strategically to build authority and maximize viral potential
through careful topic selection, format optimization, and signature framework development.
"""

import json
import re
import sqlite3
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

import anthropic

from .config import (
    ANTHROPIC_API_KEY,
    STREAM_DISTRIBUTION,
    AUTHORITY_CONTENT_TYPES,
    PLATFORM_CONFIG,
    PERSONA,
    RATE_LIMITS
)
from .utils import setup_logging, format_timestamp, RateLimiter

logger = setup_logging(__name__)


class ContentStrategist:
    """
    Strategic content planning for thought leadership building.

    Responsibilities:
    - Generate content calendars
    - Identify authority-building opportunities
    - Plan viral attempts
    - Recommend platform-specific formats
    - Develop signature frameworks
    """

    def __init__(self, knowledge_base, viral_analyzer, trend_detector):
        """
        Initialize the content strategist.

        Args:
            knowledge_base: KnowledgeBase instance
            viral_analyzer: ViralAnalyzer instance
            trend_detector: TrendDetector instance
        """
        self.kb = knowledge_base
        self.viral_analyzer = viral_analyzer
        self.trend_detector = trend_detector
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.rate_limiter = RateLimiter(RATE_LIMITS['claude_requests_per_minute'])

        logger.info("Content strategist initialized")

    def generate_content_calendar(
        self,
        weeks: int = 4,
        db_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a strategic content plan for the specified period.

        Mix:
        - 40% timely/trending (trend-jacking)
        - 30% evergreen thought leadership
        - 20% personal/cultural
        - 10% engagement posts (polls, questions)

        Args:
            weeks: Number of weeks to plan
            db_path: Optional database path to store calendar

        Returns:
            Content calendar dict
        """
        self.rate_limiter.wait()

        # Get recent trends and opportunities
        trends = self.trend_detector.run_full_trend_detection()

        trending_topics = [
            n.get('title', '')[:50] for n in trends.get('breaking_news', [])[:5]
        ]

        prompt = f"""Create a {weeks}-week content calendar for Alex Raif's thought leadership.

Alex Raif profile:
- CISO in Israel
- "Assume Breach" philosophy advocate
- Russian-Israeli immigrant
- Building 24-week cybersecurity career course
- Direct, no-BS communication style

Current trending topics:
{json.dumps(trending_topics, indent=2)}

Content mix targets:
- 40% Timely/Trending (respond to news, trend-jack)
- 30% Evergreen Thought Leadership (frameworks, guides)
- 20% Personal/Cultural (humanization, immigrant stories)
- 10% Engagement (polls, questions, debates)

Stream distribution:
- Professional: 40%
- Cultural: 30%
- Educational: 30%

For each week, plan 5-7 posts across LinkedIn, Twitter/X, and Facebook.

Return JSON:
{{
    "weeks": [
        {{
            "week_number": 1,
            "theme": "weekly theme if any",
            "posts": [
                {{
                    "day": "Monday",
                    "stream": "professional|cultural|educational",
                    "platform": "linkedin|twitter|facebook",
                    "type": "trending|evergreen|personal|engagement",
                    "topic": "specific topic",
                    "format": "post|thread|carousel|poll",
                    "hook_idea": "opening hook concept",
                    "priority": 1-10
                }}
            ]
        }}
    ],
    "signature_posts": [
        {{
            "title": "Framework or series name",
            "description": "What makes this signature content",
            "platform": "best platform",
            "scheduled_week": 1-4
        }}
    ]
}}

CRITICAL: All content must be framed as independent expertise, never as company representative."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2500,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if match:
                calendar = json.loads(match.group())
                calendar['generated_at'] = format_timestamp()
                calendar['weeks_planned'] = weeks

                # Store in database if path provided
                if db_path:
                    self._store_calendar(db_path, calendar)

                logger.info(f"Generated {weeks}-week content calendar")
                return calendar

        except Exception as e:
            logger.error(f"Error generating content calendar: {e}")

        # Return minimal fallback
        return {
            'weeks': [],
            'signature_posts': [],
            'generated_at': format_timestamp(),
            'weeks_planned': weeks,
            'error': 'Generation failed'
        }

    def _store_calendar(self, db_path: str, calendar: Dict[str, Any]):
        """Store content calendar in database."""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        try:
            for week in calendar.get('weeks', []):
                week_num = week.get('week_number', 1)
                base_date = datetime.now() + timedelta(weeks=week_num - 1)

                for post in week.get('posts', []):
                    # Calculate date based on day
                    day_map = {
                        'Monday': 0, 'Tuesday': 1, 'Wednesday': 2,
                        'Thursday': 3, 'Friday': 4, 'Saturday': 5, 'Sunday': 6
                    }
                    day_offset = day_map.get(post.get('day', 'Monday'), 0)
                    scheduled_date = base_date + timedelta(days=day_offset)

                    cursor.execute('''
                        INSERT INTO content_calendar
                        (scheduled_date, stream, platform, topic, format, priority, status)
                        VALUES (?, ?, ?, ?, ?, ?, 'planned')
                    ''', (
                        scheduled_date.date().isoformat(),
                        post.get('stream', ''),
                        post.get('platform', ''),
                        post.get('topic', ''),
                        post.get('format', 'post'),
                        post.get('priority', 5)
                    ))

            conn.commit()
            logger.info("Content calendar stored in database")

        except Exception as e:
            logger.error(f"Error storing calendar: {e}")
        finally:
            conn.close()

    def identify_authority_opportunities(
        self,
        stream: str
    ) -> List[Dict[str, Any]]:
        """
        Find opportunities to establish authority in a stream.

        Args:
            stream: Content stream

        Returns:
            List of authority-building content ideas
        """
        self.rate_limiter.wait()

        content_types = AUTHORITY_CONTENT_TYPES.get(stream, [])

        # Get recent discoveries for context
        recent_content = self.kb.query_similar(
            query=f"{stream} thought leadership insights",
            stream=stream,
            source_type='discovered',
            top_k=5
        )

        context = "\n".join([
            f"- {c['content'][:200]}" for c in recent_content
        ])

        prompt = f"""Identify authority-building content opportunities for Alex Raif's {stream} stream.

Alex's signature:
- "Assume Breach" philosophy
- Russian-Israeli CISO perspective
- 24-week career course creator
- Semi-Trailer Principle (backup plans)

Content types to consider for {stream}: {content_types}

Recent discoveries in this space:
{context if context else "No recent discoveries"}

Generate 5 authority-building content ideas that would establish Alex as a definitive expert.

Return JSON:
[
    {{
        "title": "Content piece title",
        "type": "{content_types[0] if content_types else 'framework'}",
        "description": "What this content establishes",
        "unique_angle": "Why Alex's perspective is unique",
        "platform": "best platform for this",
        "format": "post|thread|carousel|series",
        "signature_potential": 1-10,
        "talking_points": ["point 1", "point 2", "point 3"]
    }}
]

CRITICAL: Frame all content as independent expertise. Never reference employer."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1200,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if match:
                opportunities = json.loads(match.group())
                # Sort by signature potential
                opportunities.sort(
                    key=lambda x: x.get('signature_potential', 0),
                    reverse=True
                )
                logger.info(f"Identified {len(opportunities)} authority opportunities for {stream}")
                return opportunities

        except Exception as e:
            logger.error(f"Error identifying authority opportunities: {e}")

        return []

    def plan_viral_attempt(
        self,
        topic: str,
        stream: str = 'professional'
    ) -> Dict[str, Any]:
        """
        Plan a post specifically optimized for viral potential.

        Args:
            topic: Topic for the viral attempt
            stream: Content stream

        Returns:
            Viral post plan dict
        """
        # Get viral template from analyzer
        template = self.viral_analyzer.get_viral_template(topic, 'linkedin')
        hooks = self.viral_analyzer.get_hook_suggestions(topic, count=3)

        self.rate_limiter.wait()

        prompt = f"""Plan a viral post for Alex Raif on the topic: "{topic}"

Stream: {stream}

Viral patterns from successful posts:
{json.dumps(template, indent=2) if template else "No specific patterns available"}

Effective hooks for this topic:
{json.dumps(hooks, indent=2) if hooks else "No specific hooks available"}

Alex's unique angles:
- "Assume Breach" philosophy
- CISO practical experience
- Immigrant resilience perspective
- Teaching complex things simply

Create a viral post plan with these elements:
1. Hook: Shocking stat, contrarian statement, or compelling question
2. Story: Personal anecdote or case study
3. Framework: Original model or actionable steps
4. CTA: Engagement prompt

Return JSON:
{{
    "hook_options": [
        {{
            "hook": "opening line",
            "type": "contrarian|statistic|question|story",
            "predicted_impact": 1-10
        }}
    ],
    "story_element": {{
        "type": "personal|case_study|industry_observation",
        "outline": "what to include"
    }},
    "framework": {{
        "name": "memorable name",
        "components": ["step 1", "step 2", "step 3"],
        "visual_potential": 1-10
    }},
    "cta": {{
        "text": "call to action",
        "type": "question|challenge|share_story"
    }},
    "recommended_format": "post|thread|carousel",
    "platform_priority": ["linkedin", "twitter", "facebook"],
    "hashtags": ["tag1", "tag2"],
    "posting_time": "best time to post",
    "viral_probability": 1-10
}}

CRITICAL: Content must be framed as independent expertise, never as company representative."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if match:
                plan = json.loads(match.group())
                plan['topic'] = topic
                plan['stream'] = stream
                plan['planned_at'] = format_timestamp()
                logger.info(f"Created viral plan for '{topic}' (probability: {plan.get('viral_probability')})")
                return plan

        except Exception as e:
            logger.error(f"Error planning viral attempt: {e}")

        return {
            'topic': topic,
            'stream': stream,
            'error': 'Planning failed',
            'planned_at': format_timestamp()
        }

    def suggest_platform_specific_formats(
        self,
        topic: str,
        stream: str
    ) -> Dict[str, Dict[str, Any]]:
        """
        Recommend best content format for each platform.

        Args:
            topic: Topic for the content
            stream: Content stream

        Returns:
            Dict mapping platforms to format recommendations
        """
        recommendations = {}

        for platform, config in PLATFORM_CONFIG.items():
            self.rate_limiter.wait()

            prompt = f"""Recommend the best content format for this topic on {platform}.

Topic: {topic}
Stream: {stream}

{platform} capabilities:
- Formats: {config.get('formats', [])}
- Optimal length: {config.get('optimal_length', 'varies')}
- Best times: {config.get('optimal_times', [])}
- Hashtag count: {config.get('hashtag_count', '3-5')}

Return JSON:
{{
    "recommended_format": "best format",
    "length_target": "specific length",
    "structure": ["section 1", "section 2"],
    "visual_elements": "any visuals needed",
    "engagement_hooks": ["hook 1", "hook 2"],
    "hashtags": ["tag1", "tag2"],
    "best_time": "recommended posting time",
    "reasoning": "why this format works"
}}"""

            try:
                response = self.client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=400,
                    messages=[{"role": "user", "content": prompt}]
                )

                response_text = response.content[0].text.strip()
                match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if match:
                    recommendations[platform] = json.loads(match.group())

            except Exception as e:
                logger.error(f"Error getting format for {platform}: {e}")
                recommendations[platform] = {
                    'recommended_format': config.get('formats', ['post'])[0],
                    'error': str(e)
                }

        return recommendations

    def develop_signature_frameworks(self) -> List[Dict[str, Any]]:
        """
        Create original mental models/frameworks associated with Alex.

        These frameworks become signature content that builds brand recognition.

        Returns:
            List of framework definitions to develop
        """
        self.rate_limiter.wait()

        existing_frameworks = PERSONA.get('signature_frameworks', [])

        prompt = f"""Develop signature frameworks for Alex Raif's thought leadership brand.

Existing frameworks:
{json.dumps(existing_frameworks, indent=2)}

Alex's unique aspects:
- "Assume Breach" security philosophy
- Russian-Israeli immigrant CISO
- 24-week cybersecurity career course creator
- Semi-trailer license as backup plan
- Father using security metaphors for parenting

Create 3-5 NEW signature frameworks that could become associated with Alex's brand.
These should be memorable, actionable, and unique to Alex's perspective.

Requirements:
- Easy to remember names
- Can be explained in a single post but expanded into a series
- Combine security expertise with unique life experience
- Applicable to multiple situations
- Not tied to any specific employer

Return JSON:
[
    {{
        "name": "Framework Name",
        "tagline": "one-line description",
        "origin_story": "why Alex created this",
        "core_principle": "main idea",
        "components": ["step/element 1", "step/element 2", "step/element 3"],
        "applications": ["use case 1", "use case 2"],
        "content_series_potential": {{
            "introduction_post": "intro topic",
            "deep_dive_topics": ["topic 1", "topic 2", "topic 3"],
            "case_studies": ["example 1", "example 2"]
        }},
        "memorability_score": 1-10
    }}
]"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if match:
                frameworks = json.loads(match.group())

                # Store in knowledge base
                for fw in frameworks:
                    self.kb.add_authority_framework(
                        name=fw.get('name', ''),
                        description=fw.get('tagline', ''),
                        components=fw.get('components', [])
                    )

                frameworks.sort(
                    key=lambda x: x.get('memorability_score', 0),
                    reverse=True
                )
                logger.info(f"Developed {len(frameworks)} signature frameworks")
                return frameworks

        except Exception as e:
            logger.error(f"Error developing frameworks: {e}")

        return []

    def get_weekly_priorities(
        self,
        db_path: str
    ) -> List[Dict[str, Any]]:
        """
        Get prioritized content tasks for the current week.

        Args:
            db_path: Database path

        Returns:
            Ordered list of priority content tasks
        """
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        try:
            # Get this week's planned content
            today = datetime.now().date()
            week_end = today + timedelta(days=7)

            cursor.execute('''
                SELECT * FROM content_calendar
                WHERE scheduled_date BETWEEN ? AND ?
                AND status = 'planned'
                ORDER BY priority DESC, scheduled_date ASC
            ''', (today.isoformat(), week_end.isoformat()))

            priorities = [dict(row) for row in cursor.fetchall()]

            # Add urgent trending topics
            trends = self.trend_detector.detect_breaking_security_news()
            for news in trends[:2]:
                if news.get('urgency', 0) >= 8:
                    priorities.insert(0, {
                        'topic': news.get('title', 'Breaking news'),
                        'stream': 'professional',
                        'platform': 'linkedin',
                        'format': 'post',
                        'priority': 10,
                        'status': 'urgent',
                        'reason': 'Breaking news response'
                    })

            return priorities

        except Exception as e:
            logger.error(f"Error getting priorities: {e}")
            return []
        finally:
            conn.close()
