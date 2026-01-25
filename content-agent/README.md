# Autonomous Thought Leadership Engine

An AI-powered content creation system designed to establish Alex Raif as a definitive thought leader in cybersecurity, AI security, and tech leadership.

## Overview

This system autonomously:
- **Researches** trending topics and breaking security news
- **Discovers** high-quality content sources and tracks their quality
- **Analyzes** viral content patterns for optimization
- **Generates** platform-specific content (LinkedIn, Twitter, Facebook)
- **Maintains** stream balance across professional, cultural, and educational content
- **Tracks** performance and learns from successful posts

### Key Features

- **Workplace Boundary Enforcement**: All content positions Alex as an independent thought leader, never as a company representative
- **Three Content Streams**: Professional (40%), Cultural (30%), Educational (30%)
- **Viral Optimization**: Studies successful posts to extract and apply winning patterns
- **Real-time Trend Detection**: Monitors breaking security news for timely responses
- **Self-Improving Sources**: Automatically discovers and ranks content sources by quality

## Architecture

```
content-agent/
├── src/
│   ├── knowledge_base.py       # ChromaDB vector storage (11 collections)
│   ├── source_discovery.py     # Autonomous source finding
│   ├── viral_analyzer.py       # Viral pattern extraction
│   ├── trend_detector.py       # Breaking news monitoring
│   ├── research_agent.py       # Content discovery
│   ├── content_strategist.py   # Strategic planning
│   ├── content_generator.py    # Platform-specific generation
│   ├── engagement_optimizer.py # Post optimization
│   ├── content_router.py       # Stream balancing
│   ├── performance_tracker.py  # Analytics
│   ├── scheduler.py            # Task automation
│   └── config.py               # Configuration
├── data/
│   ├── source_content/         # Original content by stream
│   ├── viral_examples/         # High-performing post examples
│   ├── chroma_db/              # Vector database
│   └── trends/                 # Trend data
├── outputs/
│   └── generated_posts/        # Generated content by stream
├── run_agent.py                # CLI entry point
└── requirements.txt            # Dependencies
```

## Quick Start

### 1. Installation

```bash
cd content-agent

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Download NLTK data (required for newspaper3k)
python -c "import nltk; nltk.download('punkt')"
```

### 2. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit with your API keys
nano .env
```

Required:
- `ANTHROPIC_API_KEY`: Get from [Anthropic Console](https://console.anthropic.com/)

Optional (enables web search):
- `SERPER_API_KEY`: Get from [Serper.dev](https://serper.dev/)

### 3. Initialize

```bash
python run_agent.py setup
```

### 4. Load Your Content (Optional)

Feed the system with your existing content to learn your voice:

```bash
# Load professional posts
python run_agent.py load --stream professional --dir /path/to/your/linkedin/posts

# Load cultural content
python run_agent.py load --stream cultural --dir /path/to/personal/stories

# Load educational content
python run_agent.py load --stream educational --dir /path/to/teaching/materials
```

Content can be `.txt`, `.md`, or `.json` files.

### 5. Generate Content

```bash
# Generate balanced content (auto-selects stream)
python run_agent.py generate

# Generate specific stream/topic
python run_agent.py generate --stream professional --topic "Zero Trust Architecture"

# Generate for specific platform
python run_agent.py generate --stream cultural --platform facebook
```

## CLI Commands

| Command | Description |
|---------|-------------|
| `setup` | Initialize databases and directories |
| `load --stream <stream> --dir <path>` | Load original content |
| `research` | Run full research cycle (all streams) |
| `research --stream <stream>` | Research specific stream |
| `generate` | Generate balanced content |
| `generate --stream <stream> --topic <topic>` | Generate specific content |
| `cross-platform --topic <topic>` | Generate unique native content for all platforms |
| `analyze-viral --topic <topic>` | Analyze viral posts on topic |
| `balance` | Show content stream balance |
| `stats` | Show knowledge base statistics |
| `sources` | Show discovered content sources |
| `sources --stream <stream>` | Sources for specific stream |
| `breaking-news` | Check for breaking security news |
| `trends` | Run full trend detection |
| `start` | Start autonomous agent (continuous) |

## Platform-Native Content

Each platform gets **completely different content** - not reformatted versions:

| Platform | Language | Purpose | Tone |
|----------|----------|---------|------|
| LinkedIn | English | Professional expertise, business opportunities | Authoritative, technical |
| Twitter/X | English | Hot takes, industry debates, viral reach | Punchy, opinionated |
| Facebook | **Hebrew** | Personal stories, Israeli community | Conversational, vulnerable |

### Cross-Platform Generation

```bash
# Generate unique content for all platforms from one topic
python run_agent.py cross-platform --topic "Zero Trust Implementation"
```

This creates three **completely different** posts:
- **LinkedIn**: Framework analysis with ROI metrics
- **Twitter**: Hot take thread calling out industry BS
- **Facebook**: Personal story in Hebrew about explaining it to family

## Content Streams

### Professional (40%)
Focus areas:
- AI Security & Threat Modeling
- SaaS Supply Chain Risk Management
- SOC 2 & ISO 27001 Implementation
- Incident Response Leadership
- Zero Trust Architecture
- HIPAA/HITRUST Compliance

### Cultural (30%)
Focus areas:
- Russian-Israeli Cultural Identity
- Parenting & Security Metaphors
- Golan Heights Travel & Photography
- Immigrant Experience Stories
- Daily Life Absurdities

### Educational (30%)
Focus areas:
- Career Pivot Strategies in Tech
- Teaching Complex Security to Beginners
- Imposter Syndrome in Cybersecurity
- Zero to Hero Career Roadmap
- Mentorship in Tech

## Workplace Boundary Rules

**CRITICAL**: This system enforces strict boundaries to position Alex as an independent thought leader:

**Never Mention:**
- Current employer or company name
- Company-specific projects or initiatives
- Workplace colleagues by name
- Company certifications (frame as industry knowledge)

**Always Use:**
- "As a CISO..." (individual expertise)
- "Enterprise security programs..." (generalized)
- "In my experience implementing..." (personal expertise)
- "Organizations should consider..." (industry advice)

## Autonomous Operation

Start the continuous agent:

```bash
python run_agent.py start
```

The agent will:
- Check breaking news every 15 minutes
- Research professional stream every 2 hours
- Research cultural stream every 6 hours
- Research educational stream every 12 hours
- Generate balanced content every 8 hours
- Run daily performance analysis

## How It Works

### 1. Source Discovery
The system autonomously discovers content sources through:
- Claude-generated search queries
- Serper API web searches
- RSS feed discovery
- Source quality tracking over time

Sources that consistently provide relevant content rise in ranking; poor sources are deprioritized.

### 2. Research
For each stream, the agent:
- Queries top sources and RSS feeds
- Extracts article content (Jina Reader API + newspaper3k)
- Evaluates relevance using Claude
- Stores valuable content in ChromaDB

### 3. Viral Analysis
The system studies high-performing content to extract:
- Structural patterns (hooks, storytelling arcs)
- Emotional triggers
- Effective CTAs
- Authority signals

### 4. Content Generation
When generating:
1. Selects stream based on balance targets
2. Builds context from knowledge base
3. Applies stream-specific style rules
4. Enforces workplace boundaries
5. Optimizes for engagement
6. Saves as draft for review

### 5. Performance Tracking
After posting, manually record metrics:
```python
from src.performance_tracker import PerformanceTracker
tracker = PerformanceTracker('data/agent.db')
tracker.record_post_performance(
    post_id=1,
    platform='linkedin',
    metrics={
        'likes': 150,
        'comments': 23,
        'shares': 12,
        'views': 5000
    }
)
```

The system learns which topics, hooks, and formats work best.

## Database Schema

### SQLite Tables
- `sources`: Discovered content sources with quality scores
- `source_evaluations`: Article-level source feedback
- `discoveries`: Stored discovered content
- `generated_posts`: All generated content
- `stream_balance`: Daily generation counts
- `viral_content`: Analyzed viral posts
- `performance_metrics`: Post performance data
- `success_patterns`: Extracted success patterns
- `content_calendar`: Planned content

### ChromaDB Collections
- `my_professional`: Alex's professional posts
- `my_cultural`: Alex's cultural content
- `my_educational`: Alex's teaching content
- `discovered_professional`: Research findings
- `discovered_cultural`: Cultural discoveries
- `discovered_educational`: Educational discoveries
- `writing_style`: Style guides
- `viral_hooks`: Effective opening lines
- `viral_templates`: Viral post structures
- `authority_frameworks`: Signature mental models
- `engagement_patterns`: What drives engagement

## Cost Estimates

Typical monthly usage:
- Claude API (Sonnet): ~$20-50
- Serper API: ~$5-10 (optional)

The system uses Claude Sonnet for all operations to balance cost and quality.

## Expected Results Timeline

**Month 1-2 (Foundation)**
- 15-20 posts/month
- Build content library
- Learn patterns from performance

**Month 3-4 (Growth)**
- 20-25 posts/month
- 100-200 likes average
- First speaking/consulting inquiries

**Month 5-6 (Authority)**
- 25-30 posts/month
- 200-500 likes average
- 1+ viral post (>10K impressions)
- "Alex Raif" associated with "Assume Breach"

## Signature Frameworks

The system helps develop and reinforce signature content:

- **Assume Breach Parenting**: Security mindset applied to family
- **The Semi-Trailer Principle**: Backup plans and resilience
- **Russian-Israeli CISO Lens**: Unique cultural perspective
- **Zero to Hero Roadmap**: Career transformation framework

## Troubleshooting

**"ANTHROPIC_API_KEY not configured"**
- Ensure `.env` file exists with valid key
- Try: `export ANTHROPIC_API_KEY=your_key`

**"No sources found"**
- Run research first: `python run_agent.py research`
- Check if SERPER_API_KEY is configured for web search

**"ChromaDB error"**
- Delete `data/chroma_db/` and run `setup` again
- Ensure you have write permissions

**Low relevance scores**
- Load more of your original content
- Adjust focus areas in `config.py`

## Contributing

This is a personal thought leadership system. For issues or suggestions, contact the repository owner.

## License

Private - All rights reserved.

---

Built to establish Alex Raif as the definitive independent voice in cybersecurity leadership.
