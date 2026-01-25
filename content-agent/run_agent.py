#!/usr/bin/env python3
"""
Autonomous Thought Leadership Engine - CLI Entry Point

Main command-line interface for Alex Raif's content generation system.
Supports research, content generation, trend detection, and analytics.
"""

import argparse
import os
import sys
import logging

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.config import (
    DATA_DIR,
    OUTPUT_DIR,
    LOG_DIR,
    LOG_LEVEL,
    LOG_FORMAT,
    ANTHROPIC_API_KEY
)
from src.utils import ensure_directories

# Setup logging
logging.basicConfig(
    level=LOG_LEVEL,
    format=LOG_FORMAT,
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, 'agent.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def check_api_key():
    """Verify API key is configured."""
    if not ANTHROPIC_API_KEY:
        print("ERROR: ANTHROPIC_API_KEY not configured.")
        print("Please set it in content-agent/src/.env or as environment variable.")
        sys.exit(1)


def setup_database():
    """Initialize all databases and directory structure."""
    from src.knowledge_base import KnowledgeBase
    from src.source_discovery import SourceDiscovery

    logger.info("Setting up agent infrastructure...")

    # Create directories
    ensure_directories()

    # Initialize knowledge base
    kb = KnowledgeBase(os.path.join(DATA_DIR, 'chroma_db'))
    logger.info("Knowledge base initialized")

    # Initialize source discovery (creates SQLite tables)
    sd = SourceDiscovery(os.path.join(DATA_DIR, 'agent.db'))
    logger.info("Source discovery database initialized")

    logger.info("Setup complete!")
    print("\nSetup complete! Directory structure and databases initialized.")
    print(f"\nData directory: {DATA_DIR}")
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Log directory: {LOG_DIR}")


def load_content(stream: str, directory: str):
    """Load original content into knowledge base."""
    from src.knowledge_base import KnowledgeBase

    kb = KnowledgeBase(os.path.join(DATA_DIR, 'chroma_db'))

    logger.info(f"Loading {stream} content from {directory}")
    result = kb.load_original_content(stream, directory)

    stats = kb.get_stats()
    print(f"\nLoaded {result['loaded']} documents, skipped {result['skipped']}")
    print(f"\nKnowledge base stats:")
    for name, count in stats.items():
        print(f"  {name}: {count} documents")


def run_research(stream: str = None):
    """Execute one research cycle."""
    from src.knowledge_base import KnowledgeBase
    from src.source_discovery import SourceDiscovery
    from src.research_agent import ResearchAgent

    kb = KnowledgeBase(os.path.join(DATA_DIR, 'chroma_db'))
    sd = SourceDiscovery(os.path.join(DATA_DIR, 'agent.db'))
    ra = ResearchAgent(kb, sd)

    if stream:
        logger.info(f"Running research cycle for {stream}")
        results = ra.research_stream(stream)
    else:
        logger.info("Running full research cycle (all streams)")
        results = ra.run_full_research_cycle()

    print(f"\nResearch complete!")
    if stream:
        print(f"  Articles processed: {results.get('articles_processed', 0)}")
        print(f"  Articles kept: {results.get('articles_kept', 0)}")
        print(f"  New sources: {results.get('new_sources_found', 0)}")
    else:
        print(f"  Total processed: {results.get('total_processed', 0)}")
        print(f"  Total kept: {results.get('total_kept', 0)}")
        print(f"  New sources: {results.get('total_new_sources', 0)}")


def generate_content(stream: str = None, topic: str = None, platform: str = 'linkedin'):
    """Generate one post."""
    from src.knowledge_base import KnowledgeBase
    from src.source_discovery import SourceDiscovery
    from src.content_router import ContentRouter
    from src.content_generator import ContentGenerator

    kb = KnowledgeBase(os.path.join(DATA_DIR, 'chroma_db'))
    sd = SourceDiscovery(os.path.join(DATA_DIR, 'agent.db'))
    router = ContentRouter(os.path.join(DATA_DIR, 'agent.db'))
    generator = ContentGenerator(kb, router)

    if stream and topic:
        content = generator.generate_post(topic, stream, platform)
        result = generator.save_draft(
            content=content,
            stream=stream,
            platform=platform,
            topic=topic,
            db_path=os.path.join(DATA_DIR, 'agent.db')
        )
    else:
        result = generator.generate_balanced_post(
            db_path=os.path.join(DATA_DIR, 'agent.db')
        )
        content = result.get('content', '')

    print(f"\n{'='*60}")
    print(f"Generated {result.get('stream', stream)} post for {result.get('platform', platform)}")
    print(f"Topic: {result.get('topic', topic)}")
    print(f"{'='*60}")
    print(f"\n{content}\n")
    print(f"{'='*60}")
    print(f"Saved to: {result.get('filepath', 'N/A')}")


def generate_cross_platform(topic: str, stream: str = 'professional'):
    """Generate completely different native content for each platform."""
    from src.knowledge_base import KnowledgeBase
    from src.content_router import ContentRouter
    from src.content_generator import ContentGenerator

    kb = KnowledgeBase(os.path.join(DATA_DIR, 'chroma_db'))
    router = ContentRouter(os.path.join(DATA_DIR, 'agent.db'))
    generator = ContentGenerator(kb, router)

    print(f"\nGenerating PLATFORM-NATIVE content for: {topic}")
    print("Each platform gets completely different content (not reformatted versions)")
    print("=" * 70)

    result = generator.generate_cross_platform_set(
        topic=topic,
        stream=stream,
        platforms=['linkedin', 'twitter', 'facebook']
    )

    # Show differentiation plan
    plan = result.get('differentiation_plan', {})
    if plan:
        print("\nDIFFERENTIATION STRATEGY:")
        print("-" * 40)
        if plan.get('linkedin_angle'):
            print(f"LinkedIn: {plan['linkedin_angle']}")
        if plan.get('twitter_angle'):
            print(f"Twitter:  {plan['twitter_angle']}")
        if plan.get('facebook_angle'):
            print(f"Facebook: {plan['facebook_angle']}")

    # Show each platform's content
    for platform, data in result.get('platforms', {}).items():
        print(f"\n{'=' * 70}")
        icon = {'linkedin': '💼', 'twitter': '🐦', 'facebook': '👥'}.get(platform, '📝')
        print(f"{icon} {platform.upper()} - {data.get('platform_config', {}).get('purpose', '')}")
        print(f"Angle: {data.get('angle', 'N/A')}")
        print("-" * 70)
        print(data.get('content', '[No content generated]'))

    # Save each as draft
    for platform, data in result.get('platforms', {}).items():
        draft = generator.save_draft(
            content=data.get('content', ''),
            stream=stream,
            platform=platform,
            topic=topic,
            metadata={'cross_platform_set': True, 'angle': data.get('angle')},
            db_path=os.path.join(DATA_DIR, 'agent.db')
        )
        print(f"\n{platform.capitalize()} saved to: {draft.get('filepath', 'N/A')}")


def analyze_viral(topic: str, platform: str = 'linkedin'):
    """Find and analyze viral posts."""
    from src.knowledge_base import KnowledgeBase
    from src.viral_analyzer import ViralAnalyzer

    kb = KnowledgeBase(os.path.join(DATA_DIR, 'chroma_db'))
    analyzer = ViralAnalyzer(kb, os.path.join(DATA_DIR, 'agent.db'))

    logger.info(f"Analyzing viral {platform} posts about {topic}")
    results = analyzer.analyze_and_store_patterns(topic, platform)

    print(f"\nViral Analysis Results for '{topic}'")
    print(f"{'='*50}")
    print(f"Posts found: {results.get('posts_found', 0)}")

    patterns = results.get('patterns', {})
    if patterns:
        print(f"\nStructural patterns: {len(patterns.get('structural_patterns', []))}")
        print(f"Hook patterns: {len(patterns.get('hook_patterns', []))}")
        print(f"Emotional triggers: {patterns.get('emotional_triggers', [])}")

    hooks = results.get('hooks', [])
    if hooks:
        print(f"\nExtracted hooks ({len(hooks)}):")
        for h in hooks[:3]:
            print(f"  - {h.get('hook', 'N/A')[:60]}...")


def show_balance():
    """Display current stream balance."""
    from src.content_router import ContentRouter

    router = ContentRouter(os.path.join(DATA_DIR, 'agent.db'))
    balance = router.get_stream_balance(days=7)

    print("\nContent Stream Balance (Last 7 Days)")
    print("=" * 50)

    total = balance.get('total', 0)
    targets = balance.get('target', {})

    for stream in ['professional', 'cultural', 'educational']:
        count = balance.get(stream, 0)
        actual_pct = (count / total * 100) if total > 0 else 0
        target_pct = targets.get(stream, 0) * 100

        status = ""
        if total > 5:  # Only show status after enough data
            if actual_pct < target_pct - 5:
                status = " [BELOW TARGET]"
            elif actual_pct > target_pct + 5:
                status = " [ABOVE TARGET]"

        print(f"{stream.capitalize():15} {count:3} posts ({actual_pct:5.1f}%) - Target: {target_pct:.0f}%{status}")

    print(f"\nTotal posts: {total}")


def show_sources(stream: str = None):
    """Display source statistics."""
    from src.source_discovery import SourceDiscovery

    sd = SourceDiscovery(os.path.join(DATA_DIR, 'agent.db'))

    if stream:
        sources = sd.get_top_sources(stream, limit=20)
        print(f"\nTop Sources for {stream.capitalize()}")
    else:
        sources = sd.get_all_active_sources()
        print("\nAll Active Sources")

    print("=" * 80)

    if not sources:
        print("No sources found. Run 'research' to discover sources.")
        return

    for src in sources:
        articles = src.get('articles_found', 0)
        kept = src.get('articles_kept', 0)
        keep_rate = (kept / articles * 100) if articles > 0 else 0

        print(f"{src.get('domain', 'N/A'):40} | "
              f"Quality: {src.get('quality_score', 0):.1f} | "
              f"Articles: {kept}/{articles} ({keep_rate:.0f}%)")


def check_breaking_news():
    """Check for breaking security news."""
    from src.source_discovery import SourceDiscovery
    from src.trend_detector import TrendDetector

    sd = SourceDiscovery(os.path.join(DATA_DIR, 'agent.db'))
    detector = TrendDetector(sd)

    logger.info("Checking for breaking security news...")
    news = detector.detect_breaking_security_news()

    if news:
        print(f"\nFound {len(news)} breaking news items:\n")
        for item in news[:5]:
            urgency = item.get('urgency', 'N/A')
            title = item.get('title', 'N/A')
            angle = item.get('alex_angle', 'N/A')

            print(f"[Urgency: {urgency}/10] {title[:60]}...")
            if angle != 'N/A':
                print(f"  Suggested angle: {angle[:80]}...")
            print()
    else:
        print("\nNo breaking news detected in the last 24 hours.")


def run_trends():
    """Run full trend detection."""
    from src.source_discovery import SourceDiscovery
    from src.trend_detector import TrendDetector

    sd = SourceDiscovery(os.path.join(DATA_DIR, 'agent.db'))
    detector = TrendDetector(sd)

    logger.info("Running full trend detection...")
    results = detector.run_full_trend_detection()

    print("\nTrend Detection Results")
    print("=" * 50)
    print(f"Breaking news items: {len(results.get('breaking_news', []))}")
    print(f"RSS articles: {len(results.get('rss_articles', []))}")
    print(f"LinkedIn trending: {len(results.get('linkedin_trending', []))}")
    print(f"Influencer activity: {len(results.get('influencer_activity', []))}")
    print(f"Content opportunities: {len(results.get('content_opportunities', []))}")
    print(f"Urgent responses needed: {len(results.get('urgent_responses', []))}")

    if results.get('urgent_responses'):
        print("\nUrgent Response Angles:")
        for resp in results['urgent_responses'][:3]:
            print(f"  - {resp.get('headline', 'N/A')}")


def start_agent():
    """Start the full autonomous agent."""
    from src.knowledge_base import KnowledgeBase
    from src.source_discovery import SourceDiscovery
    from src.viral_analyzer import ViralAnalyzer
    from src.trend_detector import TrendDetector
    from src.research_agent import ResearchAgent
    from src.content_strategist import ContentStrategist
    from src.content_router import ContentRouter
    from src.content_generator import ContentGenerator
    from src.performance_tracker import PerformanceTracker
    from src.scheduler import AgentScheduler

    logger.info("Initializing autonomous agent...")

    # Initialize all components
    db_path = os.path.join(DATA_DIR, 'agent.db')

    kb = KnowledgeBase(os.path.join(DATA_DIR, 'chroma_db'))
    sd = SourceDiscovery(db_path)
    analyzer = ViralAnalyzer(kb, db_path)
    detector = TrendDetector(sd)
    ra = ResearchAgent(kb, sd)
    strategist = ContentStrategist(kb, analyzer, detector)
    router = ContentRouter(db_path)
    generator = ContentGenerator(kb, router)
    tracker = PerformanceTracker(db_path)

    scheduler = AgentScheduler(
        research_agent=ra,
        content_generator=generator,
        trend_detector=detector,
        content_router=router,
        performance_tracker=tracker
    )

    print("\nAutonomous Thought Leadership Engine")
    print("=" * 50)
    print("Starting scheduler...")
    print("Press Ctrl+C to stop\n")

    scheduler.run()


def show_stats():
    """Show knowledge base statistics."""
    from src.knowledge_base import KnowledgeBase

    kb = KnowledgeBase(os.path.join(DATA_DIR, 'chroma_db'))
    stats = kb.get_stats()

    print("\nKnowledge Base Statistics")
    print("=" * 50)

    total = 0
    for name, count in sorted(stats.items()):
        print(f"{name:30} {count:6} documents")
        total += count

    print("-" * 50)
    print(f"{'Total':30} {total:6} documents")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Autonomous Thought Leadership Engine for Alex Raif',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s setup                    Initialize databases and directories
  %(prog)s research                 Run full research cycle
  %(prog)s research --stream professional  Research specific stream
  %(prog)s generate                 Generate balanced content
  %(prog)s generate --stream professional --topic "Zero Trust"
  %(prog)s cross-platform --topic "AI Security Threats"  Generate native content for all platforms
  %(prog)s balance                  Show content stream balance
  %(prog)s sources                  Show discovered sources
  %(prog)s breaking-news            Check for breaking security news
  %(prog)s start                    Start autonomous agent
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Setup
    subparsers.add_parser('setup', help='Initialize databases and directories')

    # Load content
    load_parser = subparsers.add_parser('load', help='Load original content')
    load_parser.add_argument('--stream', required=True,
                            choices=['professional', 'cultural', 'educational'])
    load_parser.add_argument('--dir', required=True, help='Directory containing content')

    # Research
    research_parser = subparsers.add_parser('research', help='Run research cycle')
    research_parser.add_argument('--stream',
                                choices=['professional', 'cultural', 'educational'],
                                help='Specific stream (default: all)')

    # Generate
    generate_parser = subparsers.add_parser('generate', help='Generate content')
    generate_parser.add_argument('--stream',
                                choices=['professional', 'cultural', 'educational'])
    generate_parser.add_argument('--topic', help='Specific topic')
    generate_parser.add_argument('--platform', default='linkedin',
                                choices=['linkedin', 'twitter', 'facebook'])

    # Cross-platform generation
    xplat_parser = subparsers.add_parser('cross-platform',
                                         help='Generate unique native content for all platforms')
    xplat_parser.add_argument('--topic', required=True,
                              help='Topic to adapt for each platform')
    xplat_parser.add_argument('--stream', default='professional',
                              choices=['professional', 'cultural', 'educational'])

    # Viral analysis
    analyze_parser = subparsers.add_parser('analyze-viral', help='Analyze viral posts')
    analyze_parser.add_argument('--topic', required=True)
    analyze_parser.add_argument('--platform', default='linkedin')

    # Info commands
    subparsers.add_parser('balance', help='Show stream balance')
    subparsers.add_parser('stats', help='Show knowledge base stats')

    sources_parser = subparsers.add_parser('sources', help='Show source statistics')
    sources_parser.add_argument('--stream',
                               choices=['professional', 'cultural', 'educational'])

    # Trend commands
    subparsers.add_parser('breaking-news', help='Check for breaking security news')
    subparsers.add_parser('trends', help='Run full trend detection')

    # Start agent
    subparsers.add_parser('start', help='Start autonomous agent')

    args = parser.parse_args()

    # Ensure directories exist
    ensure_directories()

    # Check API key for commands that need it
    if args.command and args.command not in ['setup', 'balance', 'stats', 'sources']:
        check_api_key()

    # Execute command
    if args.command == 'setup':
        setup_database()
    elif args.command == 'load':
        load_content(args.stream, args.dir)
    elif args.command == 'research':
        run_research(args.stream)
    elif args.command == 'generate':
        generate_content(args.stream, args.topic, args.platform)
    elif args.command == 'cross-platform':
        generate_cross_platform(args.topic, args.stream)
    elif args.command == 'analyze-viral':
        analyze_viral(args.topic, args.platform)
    elif args.command == 'balance':
        show_balance()
    elif args.command == 'stats':
        show_stats()
    elif args.command == 'sources':
        show_sources(args.stream)
    elif args.command == 'breaking-news':
        check_breaking_news()
    elif args.command == 'trends':
        run_trends()
    elif args.command == 'start':
        start_agent()
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
