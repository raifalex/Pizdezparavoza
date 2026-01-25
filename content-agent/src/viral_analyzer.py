"""
Viral Analyzer for the Autonomous Thought Leadership Engine.

Analyzes high-performing content to extract patterns, hooks, and templates
that can be applied to future content generation.
"""

import os
import json
import sqlite3
import re
from datetime import datetime
from typing import Optional, List, Dict, Any

import requests
import anthropic

from .config import (
    ANTHROPIC_API_KEY,
    SERPER_API_KEY,
    VIRAL_HOOKS,
    DATA_DIR,
    RATE_LIMITS
)
from .utils import (
    setup_logging,
    format_timestamp,
    calculate_engagement_score,
    RateLimiter
)

logger = setup_logging(__name__)


class ViralAnalyzer:
    """
    Analyzes viral content to identify patterns and frameworks.

    Studies high-performing posts to extract:
    - Structural patterns (hooks, storytelling arcs)
    - Emotional triggers
    - Formatting techniques
    - Call-to-action strategies
    - Authority signals
    """

    def __init__(self, knowledge_base, db_path: str):
        """
        Initialize the viral analyzer.

        Args:
            knowledge_base: KnowledgeBase instance
            db_path: Path to SQLite database
        """
        self.kb = knowledge_base
        self.db_path = db_path
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.rate_limiter = RateLimiter(RATE_LIMITS['claude_requests_per_minute'])

        logger.info("Viral analyzer initialized")

    def discover_viral_posts(
        self,
        topic: str,
        platform: str = 'linkedin',
        min_engagement: int = 1000
    ) -> List[Dict[str, Any]]:
        """
        Find viral posts on a topic using web search.

        Args:
            topic: Topic to search for
            platform: Target platform (linkedin, twitter)
            min_engagement: Minimum engagement threshold

        Returns:
            List of viral post dicts with content and metrics
        """
        if not SERPER_API_KEY:
            logger.warning("SERPER_API_KEY not configured. Viral discovery limited.")
            return []

        # Construct search query for viral content
        queries = [
            f'"{topic}" site:{platform}.com high engagement',
            f'"{topic}" {platform} viral post',
            f'"{topic}" top {platform} posts 2024 2025'
        ]

        discovered = []

        for query in queries:
            try:
                response = requests.post(
                    'https://google.serper.dev/search',
                    headers={
                        'X-API-KEY': SERPER_API_KEY,
                        'Content-Type': 'application/json'
                    },
                    json={'q': query, 'num': 10},
                    timeout=30
                )
                response.raise_for_status()
                data = response.json()

                for item in data.get('organic', []):
                    discovered.append({
                        'url': item.get('link', ''),
                        'title': item.get('title', ''),
                        'snippet': item.get('snippet', ''),
                        'platform': platform,
                        'topic': topic
                    })

            except Exception as e:
                logger.error(f"Search error: {e}")

        # Deduplicate by URL
        seen = set()
        unique = []
        for item in discovered:
            if item['url'] not in seen:
                seen.add(item['url'])
                unique.append(item)

        logger.info(f"Discovered {len(unique)} potential viral posts for '{topic}'")
        return unique

    def analyze_viral_patterns(
        self,
        posts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Use Claude to analyze what makes content viral.

        Args:
            posts: List of post dicts with content

        Returns:
            Dict of extracted patterns
        """
        if not posts:
            return {}

        self.rate_limiter.wait()

        # Prepare content for analysis
        posts_text = ""
        for i, post in enumerate(posts[:10], 1):
            posts_text += f"\n--- Post {i} ---\n"
            posts_text += f"Title: {post.get('title', 'N/A')}\n"
            posts_text += f"Content: {post.get('snippet', post.get('content', 'N/A'))}\n"

        prompt = f"""Analyze these viral posts to extract patterns:

{posts_text}

Extract and return as JSON:
{{
    "structural_patterns": [
        {{
            "name": "pattern name",
            "description": "how it works",
            "example": "example from posts"
        }}
    ],
    "emotional_triggers": ["trigger1", "trigger2"],
    "formatting_techniques": ["technique1", "technique2"],
    "hook_patterns": ["hook pattern 1", "hook pattern 2"],
    "cta_strategies": ["strategy1", "strategy2"],
    "authority_signals": ["signal1", "signal2"],
    "engagement_tactics": ["tactic1", "tactic2"],
    "common_themes": ["theme1", "theme2"]
}}

Focus on actionable patterns that can be replicated."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if match:
                patterns = json.loads(match.group())
                logger.info(f"Extracted {len(patterns.get('structural_patterns', []))} structural patterns")
                return patterns

        except Exception as e:
            logger.error(f"Error analyzing viral patterns: {e}")

        return {}

    def extract_hooks(
        self,
        viral_posts: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Identify and extract effective opening lines/hooks.

        Args:
            viral_posts: List of viral posts

        Returns:
            List of hook dicts with metadata
        """
        if not viral_posts:
            return []

        self.rate_limiter.wait()

        posts_text = "\n".join([
            f"- {p.get('title', '')} | {p.get('snippet', '')[:200]}"
            for p in viral_posts[:15]
        ])

        prompt = f"""Extract the opening hooks from these viral posts:

{posts_text}

For each identifiable hook, return JSON array:
[
    {{
        "hook": "the actual opening line",
        "type": "question|statement|statistic|story|contrarian",
        "effectiveness_reason": "why it works"
    }}
]

Focus on hooks that:
1. Create immediate curiosity
2. Promise value
3. Challenge assumptions
4. Share surprising data

Return only the JSON array."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if match:
                hooks = json.loads(match.group())

                # Store in knowledge base
                for hook in hooks:
                    self.kb.add_viral_hook(
                        hook=hook.get('hook', ''),
                        platform=viral_posts[0].get('platform', 'linkedin'),
                        topic=viral_posts[0].get('topic', 'general'),
                        engagement_score=8.0  # Default high score for viral hooks
                    )

                logger.info(f"Extracted {len(hooks)} hooks from viral posts")
                return hooks

        except Exception as e:
            logger.error(f"Error extracting hooks: {e}")

        return []

    def store_viral_example(
        self,
        url: str,
        platform: str,
        content: str,
        topic: str,
        author: str = '',
        engagement_metrics: Optional[Dict[str, int]] = None
    ) -> int:
        """
        Store a viral post example in database and knowledge base.

        Args:
            url: Post URL
            platform: Platform name
            content: Post content
            topic: Topic category
            author: Author name/handle
            engagement_metrics: Dict with likes, comments, shares

        Returns:
            Database ID of stored post
        """
        metrics = engagement_metrics or {}
        likes = metrics.get('likes', 0)
        comments = metrics.get('comments', 0)
        shares = metrics.get('shares', 0)
        engagement_score = calculate_engagement_score(likes, comments, shares)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT INTO viral_content
                (url, platform, content, author, topic, engagement_score,
                 likes, comments, shares, analyzed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                url, platform, content, author, topic, engagement_score,
                likes, comments, shares, format_timestamp()
            ))
            conn.commit()
            post_id = cursor.lastrowid

            # Also save to file for reference
            self._save_viral_example_file(post_id, {
                'url': url,
                'platform': platform,
                'content': content,
                'topic': topic,
                'author': author,
                'metrics': metrics,
                'engagement_score': engagement_score
            })

            logger.info(f"Stored viral example: {url[:50]}...")
            return post_id

        except Exception as e:
            logger.error(f"Error storing viral example: {e}")
            return 0
        finally:
            conn.close()

    def _save_viral_example_file(self, post_id: int, data: Dict[str, Any]):
        """Save viral example to file for reference."""
        try:
            filepath = os.path.join(
                DATA_DIR,
                'viral_examples',
                f"{data['platform']}_{post_id}.json"
            )
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving viral example file: {e}")

    def get_viral_template(
        self,
        topic: str,
        platform: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get best-performing template for a topic/platform combination.

        Args:
            topic: Topic to find template for
            platform: Target platform

        Returns:
            Template dict or None
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        try:
            cursor.execute('''
                SELECT * FROM viral_content
                WHERE platform = ? AND (topic = ? OR topic LIKE ?)
                ORDER BY engagement_score DESC
                LIMIT 1
            ''', (platform, topic, f"%{topic}%"))

            row = cursor.fetchone()
            if row:
                data = dict(row)

                # Parse patterns if stored
                if data.get('patterns_extracted'):
                    data['patterns'] = json.loads(data['patterns_extracted'])

                return data

        except Exception as e:
            logger.error(f"Error getting viral template: {e}")
        finally:
            conn.close()

        # Fallback to knowledge base templates
        templates = self.kb.collections.get('viral_templates')
        if templates:
            try:
                results = templates.query(query_texts=[topic], n_results=1)
                if results['documents'] and results['documents'][0]:
                    return json.loads(results['documents'][0][0])
            except Exception:
                pass

        return None

    def analyze_and_store_patterns(
        self,
        topic: str,
        platform: str = 'linkedin'
    ) -> Dict[str, Any]:
        """
        Full workflow: discover, analyze, and store viral patterns.

        Args:
            topic: Topic to analyze
            platform: Platform to search

        Returns:
            Analysis results
        """
        logger.info(f"Starting viral analysis for '{topic}' on {platform}")

        # Discover viral posts
        posts = self.discover_viral_posts(topic, platform)

        if not posts:
            logger.warning(f"No viral posts found for '{topic}'")
            return {'posts_found': 0, 'patterns': {}, 'hooks': []}

        # Analyze patterns
        patterns = self.analyze_viral_patterns(posts)

        # Extract hooks
        hooks = self.extract_hooks(posts)

        # Update database with patterns for stored posts
        if patterns:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            try:
                for post in posts[:5]:  # Store top 5
                    cursor.execute('''
                        UPDATE viral_content
                        SET patterns_extracted = ?
                        WHERE url = ?
                    ''', (json.dumps(patterns), post.get('url')))
                conn.commit()
            except Exception as e:
                logger.error(f"Error updating patterns: {e}")
            finally:
                conn.close()

        # Store template in knowledge base
        if patterns:
            template = {
                'topic': topic,
                'platform': platform,
                'patterns': patterns,
                'hooks': [h.get('hook') for h in hooks],
                'analyzed_at': format_timestamp()
            }
            self.kb.add_viral_template(template, topic, 8.0)

        results = {
            'posts_found': len(posts),
            'patterns': patterns,
            'hooks': hooks
        }

        logger.info(f"Viral analysis complete: {len(hooks)} hooks, "
                   f"{len(patterns.get('structural_patterns', []))} patterns")

        return results

    def get_hook_suggestions(
        self,
        topic: str,
        count: int = 5
    ) -> List[str]:
        """
        Get hook suggestions combining templates and knowledge base.

        Args:
            topic: Topic for hook generation
            count: Number of hooks to return

        Returns:
            List of hook strings
        """
        hooks = []

        # Get from knowledge base
        kb_hooks = self.kb.get_viral_hooks(topic=topic, top_k=count)
        hooks.extend(kb_hooks)

        # Add template-based hooks
        for template in VIRAL_HOOKS:
            try:
                hook = template.format(
                    topic=topic,
                    lesson="something unexpected",
                    Number=73,
                    audience="professionals",
                    superlative="best",
                    contrarian_take=f"{topic} isn't what you think",
                    number=100,
                    things="examples",
                    insight="surprising patterns"
                )
                hooks.append(hook)
            except Exception:
                continue

        return hooks[:count]

    def generate_viral_structure(
        self,
        topic: str,
        stream: str,
        platform: str
    ) -> Dict[str, Any]:
        """
        Generate a viral post structure for a topic.

        Args:
            topic: Topic for the post
            stream: Content stream
            platform: Target platform

        Returns:
            Structure dict with hook, body sections, CTA
        """
        self.rate_limiter.wait()

        # Get patterns from knowledge base
        template = self.get_viral_template(topic, platform)
        patterns = template.get('patterns', {}) if template else {}

        prompt = f"""Create a viral post structure for the topic: "{topic}"

Platform: {platform}
Content stream: {stream}

Available patterns from successful posts:
{json.dumps(patterns, indent=2) if patterns else "No specific patterns available"}

Return a JSON structure:
{{
    "hook": "attention-grabbing opening line",
    "hook_type": "question|statistic|contrarian|story",
    "body_sections": [
        {{
            "type": "insight|story|data|example",
            "content_guide": "what to include"
        }}
    ],
    "emotional_arc": "curiosity -> insight -> action",
    "cta": "call to action ending",
    "cta_type": "question|challenge|invitation",
    "estimated_length": "word count range",
    "hashtags": ["tag1", "tag2"]
}}"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=800,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if match:
                structure = json.loads(match.group())
                logger.debug(f"Generated viral structure for '{topic}'")
                return structure

        except Exception as e:
            logger.error(f"Error generating viral structure: {e}")

        # Fallback structure
        return {
            "hook": f"Here's what nobody tells you about {topic}",
            "hook_type": "contrarian",
            "body_sections": [
                {"type": "insight", "content_guide": "Main revelation"},
                {"type": "example", "content_guide": "Concrete example"},
                {"type": "action", "content_guide": "What to do about it"}
            ],
            "emotional_arc": "curiosity -> understanding -> empowerment",
            "cta": "What's your experience with this?",
            "cta_type": "question",
            "estimated_length": "150-250 words",
            "hashtags": []
        }
