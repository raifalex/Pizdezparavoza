"""
Engagement Optimizer for the Autonomous Thought Leadership Engine.

Optimizes every post for maximum engagement through hooks, CTAs,
timing, and platform-specific formatting.
"""

import re
import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

import pytz
import anthropic

from .config import (
    ANTHROPIC_API_KEY,
    PLATFORM_CONFIG,
    VIRAL_HOOKS,
    RATE_LIMITS
)
from .utils import setup_logging, format_timestamp, RateLimiter

logger = setup_logging(__name__)


class EngagementOptimizer:
    """
    Ensures every post is optimized for maximum engagement.

    Handles:
    - Hook optimization
    - Engagement mechanics insertion
    - Posting time optimization
    - Hashtag selection
    - A/B variant creation
    """

    def __init__(self, viral_analyzer=None):
        """
        Initialize the engagement optimizer.

        Args:
            viral_analyzer: Optional ViralAnalyzer instance for patterns
        """
        self.viral_analyzer = viral_analyzer
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.rate_limiter = RateLimiter(RATE_LIMITS['claude_requests_per_minute'])

        logger.info("Engagement optimizer initialized")

    def optimize_hook(
        self,
        draft_post: str,
        platform: str,
        topic: str = ''
    ) -> Dict[str, Any]:
        """
        Rewrite first line for maximum stopping power.

        Args:
            draft_post: Original post content
            platform: Target platform
            topic: Post topic for context

        Returns:
            Dict with optimized hook options
        """
        self.rate_limiter.wait()

        # Extract current hook
        lines = draft_post.split('\n')
        current_hook = lines[0] if lines else ''

        prompt = f"""Optimize this post's opening hook for {platform}.

CURRENT POST:
{draft_post[:500]}

CURRENT HOOK: "{current_hook}"
TOPIC: {topic}

Generate 5 alternative hooks using these techniques:
1. CONTRARIAN: Challenge common belief ("Everyone's wrong about...")
2. STATISTIC: Shocking number ("73% of CISOs admit...")
3. CONFESSION: Personal vulnerability ("I almost got fired for...")
4. QUESTION: Provoke thought ("Are you making this critical mistake?")
5. BOLD CLAIM: Strong statement ("Penetration testing is security theater")

Return JSON:
{{
    "original_hook": "{current_hook}",
    "alternatives": [
        {{
            "hook": "the optimized opening line",
            "type": "contrarian|statistic|confession|question|bold_claim",
            "predicted_stop_rate": 1-10,
            "reasoning": "why this works"
        }}
    ],
    "recommended": 0-4
}}

Hooks must:
- Stop the scroll in first 5 words
- Create curiosity gap
- Promise value
- NOT mention any employer or company"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=800,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if match:
                result = json.loads(match.group())
                logger.debug(f"Generated {len(result.get('alternatives', []))} hook alternatives")
                return result

        except Exception as e:
            logger.error(f"Error optimizing hook: {e}")

        return {
            'original_hook': current_hook,
            'alternatives': [],
            'recommended': None
        }

    def add_engagement_mechanics(
        self,
        content: str,
        platform: str
    ) -> str:
        """
        Insert engagement triggers into content.

        Args:
            content: Post content
            platform: Target platform

        Returns:
            Content with engagement mechanics added
        """
        lines = content.strip().split('\n')

        if platform == 'linkedin':
            # Add line breaks for readability
            formatted_lines = []
            for line in lines:
                formatted_lines.append(line)
                # Add extra break after substantial lines
                if len(line) > 100:
                    formatted_lines.append('')
            content = '\n'.join(formatted_lines)

            # Ensure ends with question if not already
            if not content.rstrip().endswith('?'):
                # Check if there are hashtags at the end
                hashtag_match = re.search(r'(#\w+\s*)+$', content)
                if hashtag_match:
                    hashtags = hashtag_match.group()
                    content = content[:hashtag_match.start()].rstrip()
                    content += "\n\nWhat's your take?\n\n" + hashtags
                else:
                    content += "\n\nWhat's your take?"

        elif platform == 'twitter':
            # For threads, add numbering if not present
            if content.count('\n\n') > 2 and not re.search(r'^\d+[./)]', content):
                paragraphs = content.split('\n\n')
                if len(paragraphs) > 3:
                    numbered = []
                    for i, p in enumerate(paragraphs):
                        if i == 0:
                            numbered.append(p)
                        elif p.strip().startswith('#'):
                            numbered.append(p)
                        else:
                            numbered.append(f"{i}. {p}")
                    content = '\n\n'.join(numbered)

            # Add thread indicator if long
            if len(content) > 500:
                if '(thread)' not in content.lower() and '🧵' not in content:
                    content = content + "\n\n(Thread)"

        elif platform == 'facebook':
            # Invite stories
            if not re.search(r'\?$', content.rstrip().split('\n')[-1]):
                hashtag_match = re.search(r'(#\w+\s*)+$', content)
                if hashtag_match:
                    hashtags = hashtag_match.group()
                    content = content[:hashtag_match.start()].rstrip()
                    content += "\n\nTell me about your experience.\n\n" + hashtags
                else:
                    content += "\n\nTell me about your experience."

        return content

    def optimize_posting_time(
        self,
        platform: str,
        timezone: str = 'Asia/Jerusalem'
    ) -> datetime:
        """
        Calculate optimal posting time for a platform.

        Args:
            platform: Target platform
            timezone: User's timezone

        Returns:
            Optimal datetime for posting
        """
        tz = pytz.timezone(timezone)
        now = datetime.now(tz)

        # Get platform config
        config = PLATFORM_CONFIG.get(platform, {})
        optimal_times = config.get('optimal_times', ['Tue 9am'])

        # Parse optimal times and find next available
        day_map = {
            'Mon': 0, 'Tue': 1, 'Wed': 2, 'Thu': 3,
            'Fri': 4, 'Sat': 5, 'Sun': 6
        }

        best_times = []
        for time_str in optimal_times:
            parts = time_str.split()
            if len(parts) >= 2:
                day = parts[0]
                hour_str = parts[1].lower()

                # Parse hour
                hour = 9  # default
                if 'am' in hour_str:
                    hour = int(hour_str.replace('am', '').replace(':', ''))
                elif 'pm' in hour_str:
                    hour = int(hour_str.replace('pm', '').replace(':', '')) + 12

                # Find next occurrence of this day/time
                target_day = day_map.get(day, 1)
                days_ahead = target_day - now.weekday()
                if days_ahead < 0:
                    days_ahead += 7
                elif days_ahead == 0 and now.hour >= hour:
                    days_ahead += 7

                target_date = now + timedelta(days=days_ahead)
                target_time = target_date.replace(
                    hour=hour, minute=0, second=0, microsecond=0
                )
                best_times.append(target_time)

        # Return soonest optimal time
        if best_times:
            return min(best_times)

        # Default: tomorrow at 9am
        return (now + timedelta(days=1)).replace(
            hour=9, minute=0, second=0, microsecond=0
        )

    def suggest_hashtags(
        self,
        content: str,
        platform: str,
        topic: str = ''
    ) -> List[str]:
        """
        Suggest strategic hashtags for the content.

        Args:
            content: Post content
            platform: Target platform
            topic: Post topic

        Returns:
            List of recommended hashtags
        """
        config = PLATFORM_CONFIG.get(platform, {})
        hashtag_count = config.get('hashtag_count', '3-5')

        # Parse count range
        try:
            if '-' in str(hashtag_count):
                min_count, max_count = map(int, hashtag_count.split('-'))
            else:
                min_count = max_count = int(hashtag_count)
        except (ValueError, TypeError):
            min_count, max_count = 3, 5

        self.rate_limiter.wait()

        prompt = f"""Suggest hashtags for this {platform} post.

CONTENT:
{content[:500]}

TOPIC: {topic}

Target: {min_count}-{max_count} hashtags for {platform}

Requirements:
- Mix broad reach (#cybersecurity) and niche (#HITRUST)
- Relevant to the specific content
- Active hashtags with engagement
- For Twitter: Only 1-2 hashtags
- For LinkedIn: 3-5 hashtags
- For Facebook: 0-2 hashtags

Return JSON array of hashtags (without # symbol):
["hashtag1", "hashtag2", "hashtag3"]"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=200,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if match:
                hashtags = json.loads(match.group())
                # Ensure they start with #
                return [f"#{h.lstrip('#')}" for h in hashtags[:max_count]]

        except Exception as e:
            logger.error(f"Error suggesting hashtags: {e}")

        # Fallback hashtags
        return ['#cybersecurity', '#CISO', '#infosec'][:min_count]

    def create_engagement_variants(
        self,
        core_content: str,
        platform: str
    ) -> List[Dict[str, Any]]:
        """
        Generate A/B test versions of the content.

        Args:
            core_content: Original content
            platform: Target platform

        Returns:
            List of content variants
        """
        self.rate_limiter.wait()

        prompt = f"""Create 3 variants of this {platform} post for A/B testing.

ORIGINAL:
{core_content}

Create variants with different:
1. Hook style (keep same message, different opening)
2. Formatting (line breaks, structure)
3. CTA (different engagement prompt)

Return JSON:
{{
    "variants": [
        {{
            "variant_name": "descriptive name",
            "content": "full variant text",
            "changes": ["change 1", "change 2"],
            "hypothesis": "why this might perform better"
        }}
    ]
}}

Keep the core message the same. Vary the delivery."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if match:
                result = json.loads(match.group())
                variants = result.get('variants', [])
                logger.info(f"Created {len(variants)} engagement variants")
                return variants

        except Exception as e:
            logger.error(f"Error creating variants: {e}")

        return []

    def full_optimization(
        self,
        content: str,
        platform: str,
        topic: str = ''
    ) -> Dict[str, Any]:
        """
        Run full optimization pipeline on content.

        Args:
            content: Post content
            platform: Target platform
            topic: Post topic

        Returns:
            Optimized content with metadata
        """
        logger.info(f"Running full optimization for {platform}")

        # Optimize hook
        hook_result = self.optimize_hook(content, platform, topic)

        # Use best hook if available
        optimized_content = content
        if hook_result.get('alternatives'):
            recommended = hook_result.get('recommended', 0)
            if isinstance(recommended, int) and recommended < len(hook_result['alternatives']):
                new_hook = hook_result['alternatives'][recommended].get('hook', '')
                if new_hook:
                    lines = content.split('\n')
                    lines[0] = new_hook
                    optimized_content = '\n'.join(lines)

        # Add engagement mechanics
        optimized_content = self.add_engagement_mechanics(optimized_content, platform)

        # Get hashtags
        hashtags = self.suggest_hashtags(optimized_content, platform, topic)

        # Ensure hashtags are at end
        if hashtags:
            # Remove existing hashtags
            optimized_content = re.sub(r'(#\w+\s*)+$', '', optimized_content).rstrip()
            optimized_content += '\n\n' + ' '.join(hashtags)

        # Get optimal posting time
        optimal_time = self.optimize_posting_time(platform)

        return {
            'original_content': content,
            'optimized_content': optimized_content,
            'hook_options': hook_result.get('alternatives', []),
            'hashtags': hashtags,
            'optimal_posting_time': optimal_time.isoformat(),
            'platform': platform,
            'topic': topic,
            'optimized_at': format_timestamp()
        }
