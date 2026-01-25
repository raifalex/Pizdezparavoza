"""
Trend Detector for the Autonomous Thought Leadership Engine.

Monitors for breaking news, trending topics, and content opportunities
requiring immediate response for thought leadership positioning.
"""

import json
import re
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

import requests
import anthropic

# Optional dependency
try:
    import feedparser
    HAS_FEEDPARSER = True
except ImportError:
    HAS_FEEDPARSER = False

from .config import (
    ANTHROPIC_API_KEY,
    SERPER_API_KEY,
    INFLUENCERS_TO_TRACK,
    PERSONA,
    RATE_LIMITS
)
from .utils import setup_logging, format_timestamp, RateLimiter

logger = setup_logging(__name__)


class TrendDetector:
    """
    Real-time trend monitoring for breaking news and content opportunities.

    Monitors:
    - Breaking security news
    - LinkedIn/Twitter trending topics
    - Influencer posts
    - Content gaps for Alex to fill
    """

    SECURITY_NEWS_QUERIES = [
        "security breach today",
        "CVE critical vulnerability",
        "data leak announced",
        "CISO news today",
        "ransomware attack breaking",
        "AI security threat",
        "zero day vulnerability"
    ]

    SECURITY_RSS_FEEDS = [
        "https://krebsonsecurity.com/feed/",
        "https://www.schneier.com/feed/atom/",
        "https://threatpost.com/feed/",
        "https://www.darkreading.com/rss.xml",
        "https://feeds.feedburner.com/TheHackersNews",
        "https://www.bleepingcomputer.com/feed/"
    ]

    def __init__(self, source_discovery):
        """
        Initialize the trend detector.

        Args:
            source_discovery: SourceDiscovery instance for searches
        """
        self.source_discovery = source_discovery
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.rate_limiter = RateLimiter(RATE_LIMITS['claude_requests_per_minute'])

        logger.info("Trend detector initialized")

    def detect_breaking_security_news(
        self,
        hours_back: int = 24
    ) -> List[Dict[str, Any]]:
        """
        Search for breaking security news from the last N hours.

        Args:
            hours_back: How many hours back to search

        Returns:
            List of breaking news items with urgency scores
        """
        breaking_news = []

        # Search for recent news
        today = datetime.now().strftime("%Y-%m-%d")

        for query in self.SECURITY_NEWS_QUERIES[:4]:
            search_query = f"{query} {today}"
            results = self.source_discovery.search_web(search_query)

            for result in results:
                # Check if it's recent
                snippet = result.get('snippet', '').lower()
                title = result.get('title', '').lower()

                # Simple recency indicators
                recency_indicators = ['today', 'just', 'breaking', 'hours ago',
                                     'now', 'announced', 'discovered']
                is_recent = any(ind in snippet or ind in title
                               for ind in recency_indicators)

                if is_recent:
                    breaking_news.append({
                        'title': result.get('title', ''),
                        'url': result.get('url', ''),
                        'snippet': result.get('snippet', ''),
                        'domain': result.get('domain', ''),
                        'query_source': query
                    })

        # Deduplicate
        seen = set()
        unique_news = []
        for item in breaking_news:
            key = item['title'][:50]
            if key not in seen:
                seen.add(key)
                unique_news.append(item)

        # Score urgency and get angles
        scored_news = self._score_and_suggest_angles(unique_news)

        logger.info(f"Found {len(scored_news)} breaking security news items")
        return scored_news

    def _score_and_suggest_angles(
        self,
        news_items: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Score urgency and suggest response angles for news items.

        Args:
            news_items: List of news items

        Returns:
            Items with urgency scores and suggested angles
        """
        if not news_items:
            return []

        self.rate_limiter.wait()

        news_text = "\n".join([
            f"- {item['title']}: {item['snippet'][:150]}"
            for item in news_items[:10]
        ])

        prompt = f"""Analyze these breaking security news items and score their urgency for a CISO thought leader to respond to.

News items:
{news_text}

For each item, return JSON array:
[
    {{
        "title": "item title (first few words)",
        "urgency": 1-10,
        "impact_scope": "individual|organization|industry|global",
        "alex_angle": "unique angle for Alex Raif (Assume Breach philosophy, CISO perspective)",
        "response_type": "hot_take|analysis|framework|warning|advice",
        "time_sensitivity": "hours|days|week"
    }}
]

Consider:
- How widespread is the impact?
- Is this something CISOs urgently need to know?
- Can Alex provide a unique, valuable perspective?
- Is timing critical for thought leadership positioning?

CRITICAL: Frame all angles as independent expert analysis, never as company representative.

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
                scores = json.loads(match.group())

                # Merge scores with original items
                for item in news_items:
                    for score in scores:
                        if item['title'].startswith(score.get('title', '')[:20]):
                            item.update(score)
                            break

                # Sort by urgency
                news_items.sort(key=lambda x: x.get('urgency', 0), reverse=True)
                return news_items

        except Exception as e:
            logger.error(f"Error scoring news: {e}")

        return news_items

    def check_rss_feeds(
        self,
        max_age_hours: int = 12
    ) -> List[Dict[str, Any]]:
        """
        Check security RSS feeds for recent articles.

        Args:
            max_age_hours: Maximum age of articles to include

        Returns:
            List of recent articles from feeds
        """
        if not HAS_FEEDPARSER:
            logger.warning("feedparser not available, skipping RSS feeds")
            return []

        articles = []
        cutoff = datetime.now() - timedelta(hours=max_age_hours)

        for feed_url in self.SECURITY_RSS_FEEDS:
            try:
                feed = feedparser.parse(feed_url)

                for entry in feed.entries[:5]:
                    # Parse publication date
                    pub_date = None
                    if hasattr(entry, 'published_parsed') and entry.published_parsed:
                        pub_date = datetime(*entry.published_parsed[:6])
                    elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                        pub_date = datetime(*entry.updated_parsed[:6])

                    # Check if recent
                    if pub_date and pub_date > cutoff:
                        articles.append({
                            'title': entry.get('title', ''),
                            'url': entry.get('link', ''),
                            'summary': entry.get('summary', '')[:300],
                            'published': pub_date.isoformat() if pub_date else None,
                            'source': feed.feed.get('title', feed_url)
                        })

            except Exception as e:
                logger.debug(f"Error parsing feed {feed_url}: {e}")

        logger.info(f"Found {len(articles)} recent articles from RSS feeds")
        return articles

    def detect_linkedin_trending(
        self,
        hashtags: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Identify trending topics on LinkedIn.

        Args:
            hashtags: Hashtags to search (default: security-related)

        Returns:
            List of trending topics with engagement data
        """
        if not hashtags:
            hashtags = ['#cybersecurity', '#CISO', '#infosec', '#AIethics', '#datasecurity']

        trending = []

        for hashtag in hashtags:
            query = f"site:linkedin.com {hashtag} trending"
            results = self.source_discovery.search_web(query)

            for result in results[:3]:
                trending.append({
                    'topic': hashtag,
                    'title': result.get('title', ''),
                    'url': result.get('url', ''),
                    'snippet': result.get('snippet', '')
                })

        logger.info(f"Found {len(trending)} LinkedIn trending items")
        return trending

    def identify_content_gaps(
        self,
        trending_topics: List[Dict[str, Any]],
        my_recent_posts: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Find trending topics where Alex hasn't posted yet.

        Args:
            trending_topics: List of trending topic dicts
            my_recent_posts: List of recent post topics/titles

        Returns:
            Prioritized list of content opportunities
        """
        if not trending_topics:
            return []

        self.rate_limiter.wait()

        trending_text = "\n".join([
            f"- {t.get('topic', '')}: {t.get('title', '')}"
            for t in trending_topics
        ])

        recent_text = "\n".join([f"- {p}" for p in my_recent_posts[:10]])

        prompt = f"""Identify content gaps where Alex Raif should post.

Trending topics:
{trending_text}

Alex's recent posts:
{recent_text if recent_text else "No recent posts"}

Alex's expertise areas:
- AI Security & Threat Modeling
- CISO Strategy & Leadership
- Assume Breach Philosophy
- Zero Trust Architecture
- Compliance (HIPAA/HITRUST, SOC 2, ISO 27001)

Return JSON array of opportunities:
[
    {{
        "topic": "the trending topic",
        "gap_reason": "why Alex should address this",
        "suggested_angle": "Alex's unique take",
        "priority": 1-10,
        "post_type": "hot_take|analysis|framework|story"
    }}
]

Prioritize topics where:
1. Alex has unique expertise
2. Topic is timely but under-addressed by experts
3. Assume Breach perspective adds value
4. Topic aligns with Alex's brand

CRITICAL: All angles must be framed as independent expertise, not company-specific."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=800,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if match:
                gaps = json.loads(match.group())
                gaps.sort(key=lambda x: x.get('priority', 0), reverse=True)
                logger.info(f"Identified {len(gaps)} content gap opportunities")
                return gaps

        except Exception as e:
            logger.error(f"Error identifying content gaps: {e}")

        return []

    def suggest_timely_response(
        self,
        breaking_news: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate a content angle for breaking news.

        Args:
            breaking_news: News item dict

        Returns:
            Content angle dict with talking points
        """
        self.rate_limiter.wait()

        prompt = f"""Breaking news for Alex Raif to respond to:

Title: {breaking_news.get('title', '')}
Summary: {breaking_news.get('snippet', breaking_news.get('summary', ''))}

Alex Raif context:
- CISO based in Israel
- "Assume Breach" philosophy advocate
- Teaches 24-week cybersecurity course
- Russian-Israeli immigrant perspective
- Direct, no-BS communication style

Generate a unique angle for Alex to respond with. Avoid obvious takes.

Consider:
- Contrarian but defensible position
- Practical CISO perspective others miss
- How this connects to "Assume Breach" philosophy
- The "so what" for enterprises
- What action should CISOs take?

CRITICAL: Frame as independent expert analysis. Never mention any specific employer.

Return JSON:
{{
    "headline": "Alex's hot take in one sentence",
    "angle": "2-3 sentence angle explanation",
    "supporting_points": ["point 1", "point 2", "point 3"],
    "assume_breach_connection": "how Assume Breach applies",
    "call_to_action": "what readers should do",
    "post_type": "linkedin|twitter_thread|both"
}}"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=600,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if match:
                angle = json.loads(match.group())
                angle['source_news'] = breaking_news
                logger.info(f"Generated response angle: {angle.get('headline', '')[:50]}")
                return angle

        except Exception as e:
            logger.error(f"Error generating response angle: {e}")

        return {
            'headline': f"My take on: {breaking_news.get('title', 'this news')}",
            'angle': "Apply Assume Breach thinking to this situation.",
            'supporting_points': [],
            'assume_breach_connection': "Always assume the worst has happened.",
            'call_to_action': "Review your incident response plan.",
            'post_type': 'linkedin',
            'source_news': breaking_news
        }

    def monitor_influencer_posts(
        self,
        influencers: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Track what top security influencers are posting about.

        Args:
            influencers: List of influencer names (default: configured list)

        Returns:
            List of recent influencer posts/topics
        """
        if not influencers:
            influencers = INFLUENCERS_TO_TRACK

        influencer_posts = []

        for name in influencers[:5]:
            query = f'"{name}" site:twitter.com OR site:linkedin.com security'
            results = self.source_discovery.search_web(query)

            for result in results[:2]:
                influencer_posts.append({
                    'influencer': name,
                    'title': result.get('title', ''),
                    'url': result.get('url', ''),
                    'snippet': result.get('snippet', '')
                })

        logger.info(f"Found {len(influencer_posts)} influencer activities")
        return influencer_posts

    def run_full_trend_detection(self) -> Dict[str, Any]:
        """
        Run complete trend detection cycle.

        Returns:
            Dict with all detected trends and recommendations
        """
        logger.info("Starting full trend detection cycle")

        results = {
            'breaking_news': [],
            'rss_articles': [],
            'linkedin_trending': [],
            'influencer_activity': [],
            'content_opportunities': [],
            'urgent_responses': []
        }

        # Detect breaking news
        results['breaking_news'] = self.detect_breaking_security_news()

        # Check RSS feeds
        results['rss_articles'] = self.check_rss_feeds()

        # LinkedIn trending
        results['linkedin_trending'] = self.detect_linkedin_trending()

        # Monitor influencers
        results['influencer_activity'] = self.monitor_influencer_posts()

        # Identify content gaps
        all_trending = results['breaking_news'] + results['linkedin_trending']
        results['content_opportunities'] = self.identify_content_gaps(
            all_trending,
            []  # Would need recent posts from content router
        )

        # Generate angles for top urgent news
        for news in results['breaking_news'][:3]:
            if news.get('urgency', 0) >= 7:
                angle = self.suggest_timely_response(news)
                results['urgent_responses'].append(angle)

        logger.info(f"Trend detection complete: {len(results['breaking_news'])} news items, "
                   f"{len(results['urgent_responses'])} urgent responses")

        return results
