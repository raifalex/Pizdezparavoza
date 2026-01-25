"""
Source Discovery for the Autonomous Thought Leadership Engine.

Autonomously discovers and evaluates content sources using web search,
tracks source quality over time, and maintains a self-improving source database.
"""

import os
import sqlite3
import json
import re
from datetime import datetime
from typing import Optional, List, Dict, Any
from urllib.parse import urlparse, urljoin

import requests
from bs4 import BeautifulSoup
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
    FOCUS_AREAS,
    SOURCE_QUALITY_CONFIG,
    RATE_LIMITS
)
from .utils import (
    setup_logging,
    extract_domain,
    format_timestamp,
    retry_with_backoff,
    RateLimiter
)

logger = setup_logging(__name__)


class SourceDiscovery:
    """
    Autonomous source discovery and quality tracking system.

    Discovers new content sources through search, evaluates their quality,
    tracks performance over time, and maintains a growing database of
    high-quality sources for each content stream.
    """

    SEARCH_QUERY_TEMPLATES = {
        'professional': [
            "{topic} cybersecurity blog",
            "{topic} CISO perspective article",
            "{topic} enterprise security analysis",
            "{topic} information security best practices",
            "{topic} security compliance insights"
        ],
        'cultural': [
            "{topic} immigrant experience blog",
            "{topic} Israeli tech culture",
            "{topic} parenting insights article",
            "{topic} cultural perspective tech industry"
        ],
        'educational': [
            "{topic} career change success story",
            "{topic} teaching technical concepts beginners",
            "{topic} mentorship tech industry",
            "{topic} cybersecurity career guide"
        ]
    }

    def __init__(self, db_path: str):
        """
        Initialize source discovery with SQLite database.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.rate_limiter = RateLimiter(RATE_LIMITS['claude_requests_per_minute'])

        self._init_database()
        logger.info(f"Source discovery initialized with database at {db_path}")

    def _init_database(self):
        """Initialize SQLite database with required tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Sources table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sources (
                id INTEGER PRIMARY KEY,
                domain TEXT UNIQUE,
                stream TEXT,
                discovered_at TIMESTAMP,
                discovery_method TEXT,
                source_type TEXT,
                feed_url TEXT,
                quality_score REAL,
                articles_found INTEGER DEFAULT 0,
                articles_kept INTEGER DEFAULT 0,
                last_checked TIMESTAMP,
                active BOOLEAN DEFAULT 1
            )
        ''')

        # Source evaluations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS source_evaluations (
                id INTEGER PRIMARY KEY,
                source_id INTEGER,
                article_url TEXT,
                relevance_score INTEGER,
                evaluated_at TIMESTAMP,
                kept BOOLEAN,
                FOREIGN KEY (source_id) REFERENCES sources(id)
            )
        ''')

        # Discoveries table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS discoveries (
                id INTEGER PRIMARY KEY,
                url TEXT UNIQUE,
                title TEXT,
                content TEXT,
                stream TEXT,
                discovered_at TIMESTAMP,
                relevance_score INTEGER,
                topics TEXT,
                source_domain TEXT,
                used_in_posts INTEGER DEFAULT 0
            )
        ''')

        # Generated posts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS generated_posts (
                id INTEGER PRIMARY KEY,
                stream TEXT,
                platform TEXT,
                content TEXT,
                topic TEXT,
                generated_at TIMESTAMP,
                sources_used TEXT,
                status TEXT DEFAULT 'draft',
                posted_at TIMESTAMP,
                engagement INTEGER DEFAULT 0
            )
        ''')

        # Stream balance table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stream_balance (
                date DATE PRIMARY KEY,
                professional_count INTEGER DEFAULT 0,
                cultural_count INTEGER DEFAULT 0,
                educational_count INTEGER DEFAULT 0
            )
        ''')

        # Viral content table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS viral_content (
                id INTEGER PRIMARY KEY,
                url TEXT,
                platform TEXT,
                content TEXT,
                author TEXT,
                topic TEXT,
                engagement_score INTEGER,
                likes INTEGER,
                comments INTEGER,
                shares INTEGER,
                analyzed_at TIMESTAMP,
                patterns_extracted TEXT
            )
        ''')

        # Performance metrics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS performance_metrics (
                id INTEGER PRIMARY KEY,
                post_id INTEGER,
                platform TEXT,
                posted_at TIMESTAMP,
                recorded_at TIMESTAMP,
                views INTEGER,
                likes INTEGER,
                comments INTEGER,
                shares INTEGER,
                profile_visits INTEGER,
                followers_gained INTEGER,
                engagement_score REAL,
                FOREIGN KEY (post_id) REFERENCES generated_posts(id)
            )
        ''')

        # Success patterns table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS success_patterns (
                id INTEGER PRIMARY KEY,
                pattern_type TEXT,
                pattern_value TEXT,
                avg_engagement REAL,
                sample_size INTEGER,
                identified_at TIMESTAMP
            )
        ''')

        # Content calendar table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS content_calendar (
                id INTEGER PRIMARY KEY,
                scheduled_date DATE,
                stream TEXT,
                platform TEXT,
                topic TEXT,
                format TEXT,
                priority INTEGER,
                status TEXT
            )
        ''')

        # Create indices
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sources_stream ON sources(stream)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sources_quality ON sources(quality_score)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_discoveries_stream ON discoveries(stream)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_posts_generated ON generated_posts(generated_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_posts_stream ON generated_posts(stream)')

        conn.commit()
        conn.close()

    def generate_search_queries(
        self,
        stream: str,
        focus_areas: Optional[List[str]] = None
    ) -> List[str]:
        """
        Use Claude to generate targeted search queries for a stream.

        Args:
            stream: Content stream (professional, cultural, educational)
            focus_areas: Specific focus areas to search (uses defaults if None)

        Returns:
            List of search query strings
        """
        if not focus_areas:
            focus_areas = FOCUS_AREAS.get(stream, [])

        self.rate_limiter.wait()

        prompt = f"""Generate 5-7 specific web search queries to find high-quality content sources
for a {stream} content stream.

Focus areas for this stream:
{json.dumps(focus_areas, indent=2)}

Requirements:
- Queries should find blogs, news sites, and authoritative sources
- Include specific technical terms where relevant
- Mix broad industry queries with specific topic queries
- Prefer recent content (2024-2025)

Return ONLY a JSON array of query strings, no explanation.
Example: ["query 1", "query 2", "query 3"]"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            # Extract JSON array from response
            match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if match:
                queries = json.loads(match.group())
                logger.info(f"Generated {len(queries)} search queries for {stream}")
                return queries

        except Exception as e:
            logger.error(f"Error generating search queries: {e}")

        # Fallback to template-based queries
        templates = self.SEARCH_QUERY_TEMPLATES.get(stream, [])
        queries = []
        for template in templates[:5]:
            if focus_areas:
                topic = focus_areas[0] if focus_areas else stream
                queries.append(template.format(topic=topic))

        return queries

    def search_web(self, query: str) -> List[Dict[str, Any]]:
        """
        Execute a web search using Serper API.

        Args:
            query: Search query string

        Returns:
            List of search result dicts with url, title, snippet
        """
        if not SERPER_API_KEY:
            logger.warning("SERPER_API_KEY not configured. Web search unavailable.")
            return []

        try:
            response = requests.post(
                'https://google.serper.dev/search',
                headers={
                    'X-API-KEY': SERPER_API_KEY,
                    'Content-Type': 'application/json'
                },
                json={
                    'q': query,
                    'num': 10
                },
                timeout=30
            )
            response.raise_for_status()
            data = response.json()

            results = []
            for item in data.get('organic', []):
                results.append({
                    'url': item.get('link', ''),
                    'title': item.get('title', ''),
                    'snippet': item.get('snippet', ''),
                    'domain': extract_domain(item.get('link', ''))
                })

            logger.debug(f"Search returned {len(results)} results for: {query}")
            return results

        except Exception as e:
            logger.error(f"Search error for '{query}': {e}")
            return []

    def evaluate_source_quality(
        self,
        domain: str,
        sample_content: str
    ) -> Dict[str, Any]:
        """
        Use Claude to evaluate a domain as a recurring content source.

        Args:
            domain: The domain to evaluate
            sample_content: Sample content from the domain

        Returns:
            Dict with quality_score, reasoning, and recommend
        """
        self.rate_limiter.wait()

        prompt = f"""Evaluate this domain as a recurring content source for thought leadership content (0-10 scale).

Domain: {domain}

Sample content:
{sample_content[:2000]}

Evaluation criteria:
1. Content depth and expertise (is it surface-level or insightful?)
2. Update frequency (does it seem regularly updated?)
3. Relevance to cybersecurity, AI security, or tech leadership
4. Authority and credibility indicators
5. Content freshness and timeliness

Return JSON only:
{{
    "quality_score": 0-10,
    "reasoning": "brief explanation",
    "recommend": true/false,
    "content_type": "blog|news|corporate|personal|academic"
}}"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=300,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if match:
                result = json.loads(match.group())
                logger.debug(f"Source evaluation for {domain}: score={result.get('quality_score')}")
                return result

        except Exception as e:
            logger.error(f"Error evaluating source {domain}: {e}")

        return {
            "quality_score": 5.0,
            "reasoning": "Evaluation failed, using default score",
            "recommend": False,
            "content_type": "unknown"
        }

    def discover_rss_feed(self, domain: str, url: Optional[str] = None) -> Optional[str]:
        """
        Attempt to find RSS feed for a domain.

        Args:
            domain: The domain to check
            url: Optional specific URL to check

        Returns:
            RSS feed URL or None
        """
        base_url = f"https://{domain}"

        # Common RSS feed locations
        common_paths = [
            '/feed',
            '/rss',
            '/feed.xml',
            '/rss.xml',
            '/atom.xml',
            '/feeds/posts/default',
            '/blog/feed',
            '/blog/rss.xml'
        ]

        # First try common paths
        for path in common_paths:
            feed_url = urljoin(base_url, path)
            try:
                response = requests.head(feed_url, timeout=10, allow_redirects=True)
                if response.status_code == 200:
                    content_type = response.headers.get('content-type', '').lower()
                    if 'xml' in content_type or 'rss' in content_type:
                        logger.debug(f"Found RSS feed at {feed_url}")
                        return feed_url
            except Exception:
                continue

        # Try parsing homepage for RSS link
        try:
            page_url = url or base_url
            response = requests.get(page_url, timeout=15)
            soup = BeautifulSoup(response.content, 'html.parser')

            # Look for RSS link tags
            for link in soup.find_all('link', type=re.compile(r'application/(rss|atom)\+xml')):
                href = link.get('href')
                if href:
                    feed_url = urljoin(page_url, href)
                    logger.debug(f"Found RSS feed via link tag: {feed_url}")
                    return feed_url

        except Exception as e:
            logger.debug(f"Error discovering RSS for {domain}: {e}")

        return None

    def add_source(
        self,
        domain: str,
        stream: str,
        quality_score: float,
        discovery_method: str = 'search',
        source_type: str = 'blog',
        feed_url: Optional[str] = None
    ) -> Optional[int]:
        """
        Add a new source to the database.

        Args:
            domain: Domain name
            stream: Content stream
            quality_score: Initial quality score
            discovery_method: How it was discovered
            source_type: Type of source
            feed_url: RSS feed URL if available

        Returns:
            Source ID or None if failed/duplicate
        """
        if quality_score < SOURCE_QUALITY_CONFIG['min_score_to_add']:
            logger.debug(f"Source {domain} rejected: score {quality_score} < minimum")
            return None

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT OR IGNORE INTO sources
                (domain, stream, discovered_at, discovery_method, source_type,
                 feed_url, quality_score, last_checked, active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
            ''', (
                domain, stream, format_timestamp(), discovery_method,
                source_type, feed_url, quality_score, format_timestamp()
            ))

            conn.commit()

            if cursor.rowcount > 0:
                source_id = cursor.lastrowid
                logger.info(f"Added source: {domain} (stream={stream}, score={quality_score})")
                return source_id
            else:
                logger.debug(f"Source {domain} already exists")
                return None

        except Exception as e:
            logger.error(f"Error adding source {domain}: {e}")
            return None
        finally:
            conn.close()

    def update_source_performance(
        self,
        source_id: int,
        article_url: str,
        relevance_score: int,
        kept: bool
    ):
        """
        Update source quality based on article evaluation.

        Uses weighted average to adjust quality_score over time.

        Args:
            source_id: Source database ID
            article_url: URL of evaluated article
            relevance_score: Relevance score (0-10)
            kept: Whether article was kept in knowledge base
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            # Record evaluation
            cursor.execute('''
                INSERT INTO source_evaluations
                (source_id, article_url, relevance_score, evaluated_at, kept)
                VALUES (?, ?, ?, ?, ?)
            ''', (source_id, article_url, relevance_score, format_timestamp(), kept))

            # Get current quality score
            cursor.execute('SELECT quality_score FROM sources WHERE id = ?', (source_id,))
            row = cursor.fetchone()
            if row:
                current_score = row[0]
                # Weighted average: 90% historical, 10% new evaluation
                decay = SOURCE_QUALITY_CONFIG['score_decay_factor']
                new_score = (current_score * decay) + (relevance_score * (1 - decay))

                # Update source
                cursor.execute('''
                    UPDATE sources SET
                        quality_score = ?,
                        articles_found = articles_found + 1,
                        articles_kept = articles_kept + ?,
                        last_checked = ?,
                        active = ?
                    WHERE id = ?
                ''', (
                    new_score,
                    1 if kept else 0,
                    format_timestamp(),
                    new_score >= SOURCE_QUALITY_CONFIG['min_score_to_keep'],
                    source_id
                ))

            conn.commit()
            logger.debug(f"Updated source {source_id}: score -> {new_score:.2f}")

        except Exception as e:
            logger.error(f"Error updating source performance: {e}")
        finally:
            conn.close()

    def get_top_sources(
        self,
        stream: str,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Get best-performing sources for a stream.

        Args:
            stream: Content stream
            limit: Maximum sources to return

        Returns:
            List of source dicts
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        try:
            cursor.execute('''
                SELECT * FROM sources
                WHERE stream = ? AND active = 1
                ORDER BY quality_score DESC
                LIMIT ?
            ''', (stream, limit))

            sources = [dict(row) for row in cursor.fetchall()]
            return sources

        except Exception as e:
            logger.error(f"Error getting top sources: {e}")
            return []
        finally:
            conn.close()

    def get_source_by_domain(self, domain: str) -> Optional[Dict[str, Any]]:
        """
        Get source info by domain.

        Args:
            domain: Domain name

        Returns:
            Source dict or None
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        try:
            cursor.execute('SELECT * FROM sources WHERE domain = ?', (domain,))
            row = cursor.fetchone()
            return dict(row) if row else None

        except Exception as e:
            logger.error(f"Error getting source: {e}")
            return None
        finally:
            conn.close()

    def search_and_discover_sources(
        self,
        query: str,
        stream: str
    ) -> List[Dict[str, Any]]:
        """
        Execute search and discover new sources from results.

        Args:
            query: Search query
            stream: Content stream for classification

        Returns:
            List of discovered articles with source info
        """
        search_results = self.search_web(query)
        discovered = []

        for result in search_results:
            domain = result.get('domain', '')
            if not domain:
                continue

            # Check if already known source
            existing = self.get_source_by_domain(domain)
            is_new = existing is None

            if is_new:
                # Evaluate as potential new source
                sample_content = f"{result.get('title', '')} {result.get('snippet', '')}"
                evaluation = self.evaluate_source_quality(domain, sample_content)

                if evaluation.get('recommend', False):
                    # Try to find RSS feed
                    feed_url = self.discover_rss_feed(domain, result.get('url'))

                    # Add to sources
                    source_id = self.add_source(
                        domain=domain,
                        stream=stream,
                        quality_score=evaluation.get('quality_score', 5.0),
                        discovery_method='search',
                        source_type=evaluation.get('content_type', 'blog'),
                        feed_url=feed_url
                    )
                else:
                    source_id = None
            else:
                source_id = existing.get('id')

            discovered.append({
                'url': result.get('url'),
                'title': result.get('title'),
                'snippet': result.get('snippet'),
                'domain': domain,
                'is_new_source': is_new,
                'source_id': source_id
            })

        logger.info(f"Discovered {len(discovered)} articles from search")
        return discovered

    def run_source_expansion_cycle(
        self,
        stream: str,
        max_queries: int = 3
    ) -> Dict[str, Any]:
        """
        Full source discovery workflow for a stream.

        1. Generate search queries
        2. Execute searches
        3. Discover and evaluate new sources
        4. Return discovered articles and stats

        Args:
            stream: Content stream
            max_queries: Maximum queries to execute

        Returns:
            Dict with discovered articles and stats
        """
        logger.info(f"Starting source expansion cycle for {stream}")

        # Generate queries
        queries = self.generate_search_queries(stream)[:max_queries]

        all_discovered = []
        new_sources = 0
        total_results = 0

        for query in queries:
            results = self.search_and_discover_sources(query, stream)
            total_results += len(results)

            for result in results:
                if result.get('is_new_source') and result.get('source_id'):
                    new_sources += 1
                all_discovered.append(result)

        # Deduplicate by URL
        seen_urls = set()
        unique_discovered = []
        for item in all_discovered:
            url = item.get('url')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_discovered.append(item)

        stats = {
            'queries_executed': len(queries),
            'total_results': total_results,
            'unique_articles': len(unique_discovered),
            'new_sources_found': new_sources
        }

        logger.info(f"Source expansion complete: {stats}")

        return {
            'articles': unique_discovered,
            'stats': stats
        }

    def get_all_active_sources(self) -> List[Dict[str, Any]]:
        """
        Get all active sources across all streams.

        Returns:
            List of source dicts
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        try:
            cursor.execute('''
                SELECT * FROM sources
                WHERE active = 1
                ORDER BY quality_score DESC
            ''')
            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error getting sources: {e}")
            return []
        finally:
            conn.close()

    def get_sources_with_feeds(self, stream: str) -> List[Dict[str, Any]]:
        """
        Get sources that have RSS feeds for a stream.

        Args:
            stream: Content stream

        Returns:
            List of source dicts with feed_url
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        try:
            cursor.execute('''
                SELECT * FROM sources
                WHERE stream = ? AND active = 1 AND feed_url IS NOT NULL
                ORDER BY quality_score DESC
            ''', (stream,))
            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"Error getting sources with feeds: {e}")
            return []
        finally:
            conn.close()
