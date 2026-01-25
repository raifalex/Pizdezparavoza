"""
Central configuration for the Autonomous Thought Leadership Engine.

Contains all settings, boundaries, and parameters for content generation,
research, and optimization.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# API Keys
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')
SERPER_API_KEY = os.getenv('SERPER_API_KEY', None)  # Optional
PINECONE_API_KEY = os.getenv('PINECONE_API_KEY')

# Pinecone Configuration
PINECONE_INDEX_NAME = 'alex-thought-leader'
PINECONE_ENVIRONMENT = 'us-east-1'  # Serverless region
PINECONE_DIMENSION = 1536  # OpenAI ada-002 compatible, works with most embeddings

# Paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'outputs')
LOG_DIR = os.path.join(DATA_DIR, 'logs')

# Professional Boundaries - CRITICAL
CONTENT_BOUNDARIES = {
    'never_mention': [
        'Current employer name or company brand',
        'Company-specific projects, products, or initiatives',
        'Internal company processes or org structure',
        'Company certifications or achievements (frame as industry knowledge)',
        'Workplace colleagues by name',
        'Company financial, business, or customer information',
        'Proprietary methodologies tied to employer'
    ],
    'acceptable': [
        'CISO role and responsibilities (generic)',
        'Enterprise security challenges (industry-wide)',
        'Compliance frameworks (ISO 27001, SOC 2, HIPAA, HITRUST) as personal expertise',
        'Technology stacks (AWS, Kubernetes, etc.) as professional tools',
        'Incident response experiences (fully anonymized)',
        'Security architecture patterns (generalized)',
        'Industry trends and analysis'
    ],
    'framing_examples': {
        'bad': [
            '"We just achieved HITRUST certification..."',
            '"At [company], our approach to..."',
            '"My team deployed..."',
            '"Our product now supports..."'
        ],
        'good': [
            '"HITRUST certification from a CISO perspective: what actually matters..."',
            '"In enterprise environments, effective approaches to..."',
            '"Implementing zero trust in production systems..."',
            '"When evaluating security tools, enterprises should..."'
        ]
    }
}

# Stream Focus Areas
FOCUS_AREAS = {
    'professional': [
        "AI Security & Threat Modeling",
        "SaaS Supply Chain Risk Management",
        "SOC 2 & ISO 27001 Practical Implementation",
        "Incident Response Leadership",
        "Zero Trust Architecture",
        "HIPAA/HITRUST Compliance (as subject matter expertise)",
        "Enterprise CISO Strategy",
        "Vendor Risk Management",
        "Cloud Security Best Practices",
        "Security Culture Building"
    ],
    'cultural': [
        "Russian-Israeli Cultural Identity",
        "Parenting & Security Metaphors",
        "Golan Heights Travel & Photography",
        "Immigrant Experience Stories",
        "Daily Life Absurdities as Life Lessons",
        "Cross-cultural Tech Perspectives",
        "Family-Centric Security Thinking"
    ],
    'educational': [
        "Career Pivot Strategies in Tech",
        "Teaching Complex Security to Beginners",
        "Imposter Syndrome in Cybersecurity",
        "Financial Literacy for Children",
        "Backup Plan Philosophy & Resilience",
        "Zero to Hero Career Roadmap",
        "Breaking into Cybersecurity",
        "Mentorship in Tech"
    ]
}

# Content Stream Distribution Targets
STREAM_DISTRIBUTION = {
    'professional': 0.40,  # 40% of posts
    'cultural': 0.30,      # 30% of posts
    'educational': 0.30    # 30% of posts
}

# Writing Style Rules Per Stream
STYLE_RULES = {
    'professional': {
        'tone': 'Direct, no BS, technical but accessible',
        'structure': 'Lead with insight, back with evidence',
        'length': {'linkedin': '150-300 words', 'twitter': '150-280 chars'},
        'citations': 'Always cite sources for technical claims',
        'avoid': ['emojis', 'corporate jargon', 'AI phrases like "delve into"'],
        'signature': 'Assume Breach mindset - analyze as if already compromised',
        'voice': 'First-person for experience, third-person for analysis',
        'boundary': 'NEVER reference employer - independent expert only'
    },
    'cultural': {
        'tone': 'Humorous, self-aware, storytelling',
        'structure': 'Anecdote -> Observation -> Universal truth',
        'length': {'linkedin': '200-400 words', 'facebook': '200-500 words'},
        'allow': ['Occasional Russian/Hebrew phrases for flavor'],
        'signature': 'Find the absurd, make it meaningful',
        'voice': 'First-person, conversational'
    },
    'educational': {
        'tone': 'Encouraging, practical, mentor-like',
        'structure': 'Problem -> Solution -> Actionable steps',
        'length': {'linkedin': '200-350 words', 'twitter': '200-280 chars'},
        'avoid': ['Condescension', 'oversimplification'],
        'signature': "You can do this, here's how",
        'voice': 'Second-person (talking to the student)'
    }
}

# Thought Leadership Goals
AUTHORITY_TARGETS = {
    'monthly_viral_posts': 1,  # Posts with >10K impressions
    'engagement_growth_rate': 0.15,  # 15% month-over-month
    'influencer_mentions': 3,  # Times mentioned by top influencers
    'speaking_invitations': 1,  # Inbound opportunities per quarter
}

# Platform-Specific Optimization
PLATFORM_CONFIG = {
    'linkedin': {
        'optimal_length': '1000-1500 chars',
        'optimal_times': ['Tue 8am', 'Wed 12pm', 'Thu 5pm'],
        'hashtag_count': '3-5',
        'formats': ['long-form', 'carousel', 'document', 'poll'],
        'engagement_mechanics': ['question_end', 'tag_companies', 'line_breaks'],
        'language': 'English',
        'purpose': 'Establish CISO expertise, build professional network, attract business opportunities',
        'audience': 'CISOs, security professionals, enterprise decision-makers, recruiters',
        'tone': 'Professional expert, authoritative but accessible',
        'structure': 'Hook -> Analysis -> Framework -> CTA',
        'content_mix': '60% educational, 30% thought leadership, 10% engagement',
        'posting_frequency': '3-5 times per week',
        'examples': [
            'I analyzed 100 security incidents. Here\'s what enterprises get wrong...',
            'The 5-layer Assume Breach framework I use with Fortune 500 clients...',
            'Everyone talks about zero trust. Here\'s what actually works in production...'
        ],
        'never': [
            'Casual memes or jokes',
            'Personal family stories (unless tied to professional lesson)',
            'Short, tweet-like posts',
            'Overly promotional content',
            'Multiple posts per day'
        ]
    },
    'twitter': {
        'optimal_length': '200-280 chars (single) or 8-12 tweet thread',
        'optimal_times': ['Wed 9am', 'Thu 1pm', 'Fri 6pm'],
        'hashtag_count': '1-2',
        'formats': ['thread', 'single', 'quote_tweet'],
        'engagement_mechanics': ['polls', 'numbered_lists', 'debate_prompt'],
        'language': 'English',
        'purpose': 'Fast reactions, hot takes, engage in industry conversations, viral reach',
        'audience': 'Security practitioners, tech early adopters, industry influencers, journalists',
        'tone': 'Punchy, opinionated, quotable',
        'structure': 'Hot take -> Supporting points -> Conclusion',
        'content_mix': '40% hot takes/commentary, 30% threads, 20% retweets with commentary, 10% tips',
        'posting_frequency': '1-3 times daily during news cycles',
        'examples': [
            'That AI vulnerability everyone\'s panicking about? Here\'s what actually matters: [thread]',
            'Unpopular opinion: Pentesting is mostly security theater. Here\'s why...',
            'Breaking: [Company] breach. As a CISO, here\'s my immediate analysis...'
        ],
        'never': [
            'Long paragraphs (use threads instead)',
            'Corporate-speak or jargon-heavy content',
            'Overly diplomatic takes (Twitter rewards bold opinions)',
            'Multiple hashtags (looks desperate)'
        ]
    },
    'facebook': {
        'optimal_length': '200-500 words',
        'optimal_times': ['Wed 2pm', 'Fri 1pm', 'Sat 12pm'],
        'hashtag_count': '0-2',
        'formats': ['story', 'photo_caption', 'discussion'],
        'engagement_mechanics': ['invite_stories', 'create_debate'],
        'language': 'Hebrew',
        'language_note': 'Write in perfect, natural Hebrew (עברית). Use Israeli colloquialisms and cultural references.',
        'purpose': 'Humanization, cultural content, build community through stories',
        'audience': 'Friends, family, Israeli community, local connections',
        'tone': 'Conversational, vulnerable, storytelling',
        'structure': 'Personal anecdote -> Observation -> Universal lesson',
        'content_mix': '50% cultural/personal, 30% family/parenting, 20% security through life lessons',
        'posting_frequency': '2-4 times per week',
        'examples': [
            'My daughter asked why we need backup water on our Golan Heights trip...',
            'Russian-Israeli immigrant truth: I still think in rubles when stressed...',
            'Teaching security concepts to 4th graders changed how I explain things to executives...'
        ],
        'never': [
            'Heavy technical content',
            'Corporate professional posts (save for LinkedIn)',
            'Dry analysis without personal story',
            'Political rants or divisive content'
        ]
    }
}

# Platform Differentiation Rules - CRITICAL
PLATFORM_DIFFERENTIATION = {
    'core_principle': 'Each platform gets COMPLETELY DIFFERENT content, not reformatted versions',
    'rules': [
        'DO repurpose topics across platforms with native adaptations',
        'DO maintain consistent expertise areas',
        'DO adjust formality level per platform',
        'DON\'T copy-paste the same post',
        'DON\'T use identical hooks across platforms',
        'DON\'T ignore platform-specific features'
    ],
    'example_topic': 'New critical AI vulnerability disclosed',
    'example_adaptations': {
        'linkedin': 'Long-form framework post with technical breakdown, mitigation steps, and engagement question',
        'twitter': 'Hot take thread: "Everyone\'s panicking. Here\'s what CISOs need to know: [thread]"',
        'facebook': 'Personal story: "My daughter asked why I was working Saturday morning..."'
    }
}

# Viral Content Patterns
VIRAL_HOOKS = [
    "Everyone's wrong about {topic}",
    "I learned this the hard way: {lesson}",
    "{Number}% of {audience} make this mistake",
    "This is the {superlative} advice I can give about {topic}",
    "Unpopular opinion: {contrarian_take}",
    "Here's what nobody tells you about {topic}",
    "I analyzed {number} {things} and found {insight}"
]

# Authority-Building Content Types
AUTHORITY_CONTENT_TYPES = {
    'professional': [
        'original_framework',
        'data_analysis',
        'contrarian_take',
        'case_study',
        'prediction',
        'hot_take'
    ],
    'cultural': [
        'immigrant_perspective',
        'family_metaphor',
        'origin_story',
        'cultural_observation'
    ],
    'educational': [
        'playbook',
        'myth_busting',
        'behind_scenes',
        'resource_list'
    ]
}

# Research Configuration
RESEARCH_CONFIG = {
    'professional': {
        'frequency_hours': 2,
        'max_articles_per_cycle': 15,
        'min_relevance_score': 7
    },
    'cultural': {
        'frequency_hours': 6,
        'max_articles_per_cycle': 10,
        'min_relevance_score': 7
    },
    'educational': {
        'frequency_hours': 12,
        'max_articles_per_cycle': 10,
        'min_relevance_score': 7
    }
}

# Source Quality Thresholds
SOURCE_QUALITY_CONFIG = {
    'min_score_to_add': 6,
    'min_score_to_keep': 4,
    'score_decay_factor': 0.9,
    'max_sources_per_stream': 100
}

# API Rate Limiting
RATE_LIMITS = {
    'claude_requests_per_minute': 50,
    'serper_requests_per_hour': 100,
    'jina_requests_per_minute': 20
}

# Influencers to Monitor
INFLUENCERS_TO_TRACK = [
    'Brian Krebs',
    'Bruce Schneier',
    'Katie Moussouris',
    'Troy Hunt',
    'Mikko Hypponen',
    'Tavis Ormandy',
    'Nicole Perlroth',
    'Jeremiah Grossman'
]

# Alex Raif Persona
PERSONA = {
    'name': 'Alex Raif',
    'role': 'CISO',
    'location': 'Netanya, Israel',
    'background': 'Russian-Israeli immigrant',
    'philosophy': 'Assume Breach',
    'unique_aspects': [
        'Father building 24-week cybersecurity career course',
        'Semi-trailer license as backup plan',
        'Russian-Israeli dual perspective'
    ],
    'signature_frameworks': [
        'Assume Breach Parenting',
        'The Semi-Trailer Principle',
        'Russian-Israeli CISO Lens',
        'Zero to Hero Roadmap'
    ]
}

# Logging
LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'


def get_stream_focus(stream: str) -> str:
    """Get the focus areas for a stream as a formatted string."""
    areas = FOCUS_AREAS.get(stream, [])
    return ", ".join(areas)


def get_stream_style(stream: str) -> dict:
    """Get the style rules for a stream."""
    return STYLE_RULES.get(stream, {})


def get_boundary_rules() -> str:
    """Get workplace boundary rules as a formatted string for prompts."""
    rules = []
    rules.append("NEVER MENTION:")
    for item in CONTENT_BOUNDARIES['never_mention']:
        rules.append(f"  - {item}")
    rules.append("\nACCEPTABLE:")
    for item in CONTENT_BOUNDARIES['acceptable']:
        rules.append(f"  - {item}")
    return "\n".join(rules)
