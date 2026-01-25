"""
Research Agent for the Autonomous Thought Leadership Engine.

Executes targeted research using discovered sources, evaluates content
relevance, and maintains the knowledge base with fresh material.
"""

import os
import json
import re
from datetime import datetime
from typing import Optional, List, Dict, Any

import requests
import anthropic

# Optional dependencies
try:
    import feedparser
    HAS_FEEDPARSER = True
except ImportError:
    HAS_FEEDPARSER = False

try:
    from newspaper import Article
    HAS_NEWSPAPER = True
except ImportError:
    HAS_NEWSPAPER = False

from .config import (
    ANTHROPIC_API_KEY,
    RESEARCH_CONFIG,
    DATA_DIR,
    RATE_LIMITS,
    get_stream_focus,
    get_stream_style
)
from .utils import (
    setup_logging,
    format_timestamp,
    extract_domain,
    clean_text,
    RateLimiter
)

logger = setup_logging(__name__)


class ResearchAgent:
    """
    Content research agent that discovers and evaluates articles.

    Uses discovered sources and web searches to find relevant content,
    evaluates quality and relevance, and stores valuable content in
    the knowledge base.
    """

    def __init__(self, knowledge_base, source_discovery):
        """
        Initialize the research agent.

        Args:
            knowledge_base: KnowledgeBase instance
            source_discovery: SourceDiscovery instance
        """
        self.kb = knowledge_base
        self.sd = source_discovery
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.rate_limiter = RateLimiter(RATE_LIMITS['claude_requests_per_minute'])

        logger.info("Research agent initialized")

    def extract_content(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Extract article content using Jina Reader API or newspaper3k.

        Args:
            url: Article URL

        Returns:
            Dict with title, content, publish_date, authors or None
        """
        # Try Jina Reader API first (better quality)
        try:
            jina_url = f"https://r.jina.ai/{url}"
            response = requests.get(
                jina_url,
                headers={'Accept': 'text/plain'},
                timeout=30
            )

            if response.status_code == 200:
                content = response.text
                # Parse title from first line if present
                lines = content.split('\n')
                title = lines[0].strip('#').strip() if lines else ''
                body = '\n'.join(lines[1:]) if len(lines) > 1 else content

                return {
                    'title': title,
                    'content': clean_text(body),
                    'publish_date': None,
                    'authors': [],
                    'extraction_method': 'jina'
                }

        except Exception as e:
            logger.debug(f"Jina extraction failed for {url}: {e}")

        # Fallback to newspaper3k if available
        if HAS_NEWSPAPER:
            try:
                article = Article(url)
                article.download()
                article.parse()

                return {
                    'title': article.title or '',
                    'content': clean_text(article.text) if article.text else '',
                    'publish_date': article.publish_date.isoformat() if article.publish_date else None,
                    'authors': article.authors or [],
                    'extraction_method': 'newspaper3k'
                }

            except Exception as e:
                logger.warning(f"Content extraction failed for {url}: {e}")

        logger.warning(f"All extraction methods failed for {url}")
        return None

    def evaluate_relevance(
        self,
        content: str,
        url: str,
        stream: str
    ) -> Dict[str, Any]:
        """
        Use Claude to score content relevance for a stream.

        Args:
            content: Article content
            url: Source URL
            stream: Target content stream

        Returns:
            Evaluation dict with score, keep decision, and metadata
        """
        self.rate_limiter.wait()

        stream_focus = get_stream_focus(stream)
        style = get_stream_style(stream)

        # Truncate content for API call
        content_sample = content[:2500] if len(content) > 2500 else content

        prompt = f"""You are filtering content for Alex Raif's {stream} knowledge base.

Stream focus areas: {stream_focus}
Content style: {json.dumps(style, indent=2)}

CRITICAL: Alex is building independent thought leadership. Content should help
establish him as a subject matter expert, not represent any organization.

Content to evaluate:
URL: {url}
Content: {content_sample}

Score 0-10 for relevance and usefulness for creating thought leadership content.

Consider:
1. Does this provide insights Alex can use in posts?
2. Is this current/timely?
3. Does it align with Alex's expertise areas?
4. Can Alex add unique value by commenting on this?
5. Is this from a credible source?

Respond with JSON only:
{{
    "score": 0-10,
    "keep": true/false (keep if score >= 7),
    "reason": "brief explanation",
    "topics": ["tag1", "tag2", "tag3"],
    "use_case": "how this could inform future posts",
    "key_insights": ["insight1", "insight2"],
    "content_type": "news|analysis|opinion|research|tutorial"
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
                evaluation = json.loads(match.group())
                evaluation['url'] = url
                evaluation['stream'] = stream
                logger.debug(f"Evaluated {url}: score={evaluation.get('score')}")
                return evaluation

        except Exception as e:
            logger.error(f"Error evaluating content: {e}")

        # Default evaluation on failure
        return {
            'score': 5,
            'keep': False,
            'reason': 'Evaluation failed',
            'topics': [],
            'use_case': '',
            'key_insights': [],
            'content_type': 'unknown',
            'url': url,
            'stream': stream
        }

    def process_article(
        self,
        url: str,
        stream: str,
        source_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Full article processing: extract, evaluate, store if relevant.

        Args:
            url: Article URL
            stream: Target stream
            source_id: Database source ID for feedback

        Returns:
            Processing result dict
        """
        # Extract content
        extracted = self.extract_content(url)
        if not extracted or not extracted.get('content'):
            return {
                'url': url,
                'success': False,
                'reason': 'Content extraction failed'
            }

        # Evaluate relevance
        evaluation = self.evaluate_relevance(
            extracted['content'],
            url,
            stream
        )

        # Update source performance if we have source_id
        if source_id:
            self.sd.update_source_performance(
                source_id=source_id,
                article_url=url,
                relevance_score=evaluation.get('score', 5),
                kept=evaluation.get('keep', False)
            )

        # Store in knowledge base if relevant
        if evaluation.get('keep', False):
            metadata = {
                'source_url': url,
                'source_domain': extract_domain(url),
                'topic': ', '.join(evaluation.get('topics', [])),
                'relevance_score': evaluation.get('score', 7),
                'content_type': evaluation.get('content_type', 'article'),
                'key_insights': json.dumps(evaluation.get('key_insights', [])),
                'date': format_timestamp()
            }

            doc_id = self.kb.add_discovery(
                content=extracted['content'],
                stream=stream,
                metadata=metadata
            )

            return {
                'url': url,
                'success': True,
                'kept': True,
                'score': evaluation.get('score'),
                'doc_id': doc_id,
                'topics': evaluation.get('topics', []),
                'use_case': evaluation.get('use_case', '')
            }

        return {
            'url': url,
            'success': True,
            'kept': False,
            'score': evaluation.get('score'),
            'reason': evaluation.get('reason', 'Below relevance threshold')
        }

    def fetch_rss_articles(
        self,
        feed_url: str,
        max_articles: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Fetch recent articles from an RSS feed.

        Args:
            feed_url: RSS feed URL
            max_articles: Maximum articles to return

        Returns:
            List of article dicts with url, title, summary
        """
        if not HAS_FEEDPARSER:
            logger.warning("feedparser not available, skipping RSS feed")
            return []

        try:
            feed = feedparser.parse(feed_url)
            articles = []

            for entry in feed.entries[:max_articles]:
                articles.append({
                    'url': entry.get('link', ''),
                    'title': entry.get('title', ''),
                    'summary': entry.get('summary', '')[:500],
                    'published': entry.get('published', '')
                })

            return articles

        except Exception as e:
            logger.error(f"Error fetching RSS feed {feed_url}: {e}")
            return []

    def research_stream(
        self,
        stream: str,
        max_articles: int = None
    ) -> Dict[str, Any]:
        """
        Execute one complete research cycle for a stream.

        Args:
            stream: Content stream to research
            max_articles: Max articles to process (uses config default)

        Returns:
            Research cycle stats
        """
        config = RESEARCH_CONFIG.get(stream, {})
        max_articles = max_articles or config.get('max_articles_per_cycle', 10)

        logger.info(f"Starting research cycle for {stream}")

        stats = {
            'stream': stream,
            'articles_processed': 0,
            'articles_kept': 0,
            'new_sources_found': 0,
            'sources_checked': 0,
            'started_at': format_timestamp()
        }

        articles_to_process = []

        # 1. Run source expansion to get new articles
        expansion_result = self.sd.run_source_expansion_cycle(stream, max_queries=2)
        stats['new_sources_found'] = expansion_result['stats'].get('new_sources_found', 0)

        for article in expansion_result.get('articles', []):
            if article.get('url'):
                articles_to_process.append({
                    'url': article['url'],
                    'source_id': article.get('source_id')
                })

        # 2. Get articles from RSS feeds of top sources
        sources_with_feeds = self.sd.get_sources_with_feeds(stream)
        stats['sources_checked'] = len(sources_with_feeds)

        for source in sources_with_feeds[:10]:
            feed_url = source.get('feed_url')
            if feed_url:
                rss_articles = self.fetch_rss_articles(feed_url, max_articles=3)
                for article in rss_articles:
                    if article.get('url'):
                        articles_to_process.append({
                            'url': article['url'],
                            'source_id': source.get('id')
                        })

        # Deduplicate by URL
        seen_urls = set()
        unique_articles = []
        for article in articles_to_process:
            url = article['url']
            if url not in seen_urls:
                seen_urls.add(url)
                unique_articles.append(article)

        # 3. Process articles (up to max)
        for article in unique_articles[:max_articles]:
            result = self.process_article(
                url=article['url'],
                stream=stream,
                source_id=article.get('source_id')
            )

            stats['articles_processed'] += 1
            if result.get('kept'):
                stats['articles_kept'] += 1

        # 4. Save trends summary
        self._save_trends_summary(stream, stats, unique_articles[:max_articles])

        stats['completed_at'] = format_timestamp()
        logger.info(f"Research cycle complete for {stream}: "
                   f"{stats['articles_kept']}/{stats['articles_processed']} articles kept")

        return stats

    def _save_trends_summary(
        self,
        stream: str,
        stats: Dict[str, Any],
        articles: List[Dict[str, Any]]
    ):
        """Save trends summary to file for reference."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = os.path.join(
                DATA_DIR,
                'trends',
                f"{stream}_{timestamp}.json"
            )

            summary = {
                'stream': stream,
                'stats': stats,
                'articles': [
                    {'url': a.get('url'), 'source_id': a.get('source_id')}
                    for a in articles
                ],
                'generated_at': format_timestamp()
            }

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2)

            logger.debug(f"Saved trends summary to {filepath}")

        except Exception as e:
            logger.error(f"Error saving trends summary: {e}")

    def run_full_research_cycle(self) -> Dict[str, Any]:
        """
        Research all streams according to configuration.

        Returns:
            Combined stats for all streams
        """
        logger.info("Starting full research cycle (all streams)")

        all_stats = {
            'streams': {},
            'total_processed': 0,
            'total_kept': 0,
            'total_new_sources': 0,
            'started_at': format_timestamp()
        }

        for stream in ['professional', 'cultural', 'educational']:
            config = RESEARCH_CONFIG.get(stream, {})
            max_articles = config.get('max_articles_per_cycle', 10)

            stream_stats = self.research_stream(stream, max_articles)
            all_stats['streams'][stream] = stream_stats

            all_stats['total_processed'] += stream_stats.get('articles_processed', 0)
            all_stats['total_kept'] += stream_stats.get('articles_kept', 0)
            all_stats['total_new_sources'] += stream_stats.get('new_sources_found', 0)

        all_stats['completed_at'] = format_timestamp()

        logger.info(f"Full research cycle complete: "
                   f"{all_stats['total_kept']}/{all_stats['total_processed']} articles kept, "
                   f"{all_stats['total_new_sources']} new sources")

        return all_stats

    def quick_research(
        self,
        topic: str,
        stream: str,
        max_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Quick targeted research on a specific topic.

        Args:
            topic: Topic to research
            stream: Content stream
            max_results: Maximum results to return

        Returns:
            List of relevant content dicts
        """
        logger.info(f"Quick research: '{topic}' for {stream}")

        # Search for the specific topic
        query = f"{topic} {stream} insights analysis"
        results = self.sd.search_web(query)

        relevant = []
        for result in results[:max_results]:
            url = result.get('url')
            if not url:
                continue

            # Extract and evaluate
            extracted = self.extract_content(url)
            if not extracted or not extracted.get('content'):
                continue

            evaluation = self.evaluate_relevance(
                extracted['content'],
                url,
                stream
            )

            if evaluation.get('score', 0) >= 6:
                relevant.append({
                    'url': url,
                    'title': extracted.get('title', result.get('title', '')),
                    'content_preview': extracted['content'][:500],
                    'score': evaluation.get('score'),
                    'topics': evaluation.get('topics', []),
                    'key_insights': evaluation.get('key_insights', [])
                })

        logger.info(f"Quick research found {len(relevant)} relevant results")
        return relevant
