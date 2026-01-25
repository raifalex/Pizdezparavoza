"""
Content Generator for the Autonomous Thought Leadership Engine.

Generates platform-specific content with strict workplace boundary enforcement
to ensure Alex Raif is positioned as an independent thought leader.
"""

import os
import json
import re
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Any

import anthropic

from .config import (
    ANTHROPIC_API_KEY,
    CONTENT_BOUNDARIES,
    STYLE_RULES,
    PLATFORM_CONFIG,
    PERSONA,
    OUTPUT_DIR,
    RATE_LIMITS,
    get_stream_focus,
    get_stream_style,
    get_boundary_rules
)
from .utils import (
    setup_logging,
    format_timestamp,
    generate_content_id,
    format_for_platform,
    RateLimiter
)

logger = setup_logging(__name__)


# Critical workplace boundary prompt section
WORKPLACE_BOUNDARY_PROMPT = """
CRITICAL PROFESSIONAL BOUNDARIES - MUST FOLLOW:

1. NEVER mention Alex's current employer, company name, or brand
2. NEVER reference company-specific projects, products, or initiatives
3. NEVER mention workplace colleagues by name
4. NEVER say "we" or "our company" or "my team" in company context
5. Frame ALL professional content as independent expert analysis

CORRECT FRAMING EXAMPLES:
- "As a CISO working with enterprise clients..."
- "Enterprise security programs that work..."
- "HIPAA compliance from a practitioner perspective..."
- "In my experience implementing zero trust..."
- "Enterprises should consider..."

FORBIDDEN FRAMING (NEVER USE):
- "At [company], we just..."
- "Our team achieved..."
- "My colleague said..."
- "We launched..."
- "Our product..."
- Company-specific achievements or certifications

Alex is building his PERSONAL brand as an independent thought leader and subject matter expert.
All content represents Alex's individual expertise, NOT any organization.
"""


class ContentGenerator:
    """
    Stream-aware content generation with workplace boundary enforcement.

    Generates content for LinkedIn, Twitter, and Facebook while ensuring
    Alex is positioned as an independent expert, never as a company representative.
    """

    def __init__(self, knowledge_base, content_router):
        """
        Initialize the content generator.

        Args:
            knowledge_base: KnowledgeBase instance
            content_router: ContentRouter instance
        """
        self.kb = knowledge_base
        self.router = content_router
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.rate_limiter = RateLimiter(RATE_LIMITS['claude_requests_per_minute'])

        logger.info("Content generator initialized with workplace boundaries")

    def build_context(
        self,
        topic: str,
        stream: str
    ) -> str:
        """
        Assemble context for content generation.

        Args:
            topic: Content topic
            stream: Content stream

        Returns:
            Formatted context string
        """
        context_parts = []

        # Get style guide
        style = get_stream_style(stream)
        context_parts.append(f"STYLE GUIDE FOR {stream.upper()}:")
        context_parts.append(json.dumps(style, indent=2))

        # Get similar original content
        similar_posts = self.kb.query_similar(
            query=topic,
            stream=stream,
            source_type='original',
            top_k=3
        )
        if similar_posts:
            context_parts.append("\nSIMILAR POSTS BY ALEX (for voice/style reference):")
            for post in similar_posts:
                context_parts.append(f"- {post['content'][:300]}...")

        # Get relevant discoveries
        discoveries = self.kb.query_similar(
            query=topic,
            stream=stream,
            source_type='discovered',
            top_k=3
        )
        if discoveries:
            context_parts.append("\nRELEVANT RECENT DISCOVERIES (for content inspiration):")
            for disc in discoveries:
                context_parts.append(f"- {disc['content'][:200]}...")

        # Stream-specific additions
        if stream == 'professional':
            context_parts.append("\nPROFESSIONAL STREAM REQUIREMENTS:")
            context_parts.append("- Apply 'Assume Breach' perspective")
            context_parts.append("- Lead with insight, back with evidence")
            context_parts.append("- Technical but accessible language")
            context_parts.append("- NEVER reference employer or company")

        elif stream == 'cultural':
            context_parts.append("\nCULTURAL STREAM REQUIREMENTS:")
            context_parts.append("- Find the absurd, make it meaningful")
            context_parts.append("- Use Russian-Israeli immigrant perspective")
            context_parts.append("- Anecdote -> Observation -> Universal truth")
            context_parts.append("- Humor with depth")

        elif stream == 'educational':
            context_parts.append("\nEDUCATIONAL STREAM REQUIREMENTS:")
            context_parts.append("- Encourage, don't condescend")
            context_parts.append("- Zero to Hero perspective")
            context_parts.append("- Problem -> Solution -> Actionable steps")
            context_parts.append("- You can do this, here's how")

        return "\n".join(context_parts)

    def generate_post(
        self,
        topic: str,
        stream: str,
        platform: str = 'linkedin'
    ) -> str:
        """
        Generate content for a specific topic, stream, and platform.

        Args:
            topic: Content topic
            stream: Content stream
            platform: Target platform

        Returns:
            Generated post content
        """
        self.rate_limiter.wait()

        context = self.build_context(topic, stream)
        platform_config = PLATFORM_CONFIG.get(platform, {})

        prompt = f"""You are generating a {platform} post for Alex Raif's {stream} content stream.

{WORKPLACE_BOUNDARY_PROMPT}

ALEX RAIF PROFILE:
- CISO based in Netanya, Israel
- Russian-Israeli immigrant
- "Assume Breach" philosophy advocate
- Building 24-week cybersecurity career course
- Has semi-trailer license as backup plan
- Direct, no-BS communication style
- No emojis in professional content

CONTEXT:
{context}

TOPIC: {topic}

PLATFORM SPECIFICATIONS ({platform}):
- Optimal length: {platform_config.get('optimal_length', '150-300 words')}
- Formats: {platform_config.get('formats', ['post'])}
- Hashtag count: {platform_config.get('hashtag_count', '3-5')}

GENERATION REQUIREMENTS:
1. Open with a strong hook (question, bold statement, or insight)
2. Provide genuine value (not just opinion)
3. Use Alex's authentic voice
4. End with engagement prompt or call to action
5. NO corporate jargon or buzzwords
6. NO emojis unless specifically cultural stream
7. INDEPENDENT EXPERT framing only

Generate the post now. Return ONLY the post text with hashtags at the end.
Do not include any preamble, explanation, or meta-commentary."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )

            content = response.content[0].text.strip()

            # Validate workplace boundaries
            content = self._validate_boundaries(content)

            # Format for platform
            content = format_for_platform(content, platform)

            logger.info(f"Generated {platform} post for '{topic}' ({stream})")
            return content

        except Exception as e:
            logger.error(f"Error generating post: {e}")
            return f"[Generation failed for topic: {topic}]"

    def _validate_boundaries(self, content: str) -> str:
        """
        Validate and clean content to ensure workplace boundaries are respected.

        Args:
            content: Generated content

        Returns:
            Cleaned content
        """
        # Check for problematic phrases
        problematic_patterns = [
            (r'\bour company\b', 'enterprises'),
            (r'\bmy company\b', 'enterprises'),
            (r'\bmy team\b', 'security teams'),
            (r'\bour team\b', 'security teams'),
            (r'\bwe launched\b', 'I recommend'),
            (r'\bwe deployed\b', 'deploying'),
            (r'\bwe implemented\b', 'implementing'),
            (r'\bour product\b', 'security tools'),
            (r'\bat work\b', 'in enterprise environments'),
        ]

        cleaned = content
        for pattern, replacement in problematic_patterns:
            cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)

        if cleaned != content:
            logger.warning("Workplace boundary violations detected and corrected")

        return cleaned

    def generate_viral_optimized_post(
        self,
        topic: str,
        stream: str,
        platform: str,
        viral_structure: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate a post explicitly optimized for viral potential.

        Args:
            topic: Content topic
            stream: Content stream
            platform: Target platform
            viral_structure: Optional pre-planned viral structure

        Returns:
            Dict with post variants and metadata
        """
        self.rate_limiter.wait()

        context = self.build_context(topic, stream)

        structure_guidance = ""
        if viral_structure:
            structure_guidance = f"""
VIRAL STRUCTURE TO FOLLOW:
Hook options: {json.dumps(viral_structure.get('hook_options', []), indent=2)}
Story element: {json.dumps(viral_structure.get('story_element', {}), indent=2)}
Framework: {json.dumps(viral_structure.get('framework', {}), indent=2)}
CTA: {json.dumps(viral_structure.get('cta', {}), indent=2)}
"""

        prompt = f"""Generate a VIRAL-OPTIMIZED post for Alex Raif.

{WORKPLACE_BOUNDARY_PROMPT}

TOPIC: {topic}
STREAM: {stream}
PLATFORM: {platform}

CONTEXT:
{context}

{structure_guidance}

VIRAL OPTIMIZATION REQUIREMENTS:
1. HOOK: Must stop scrolling (first line is everything)
   - Use contrarian statement, shocking stat, or bold claim
2. STORY: Include personal anecdote or case study
3. VALUE: Original framework or actionable insights
4. CTA: End with question that prompts comments

Generate 3 VARIANTS with different hooks. Each should be complete, standalone posts.

Return JSON:
{{
    "variants": [
        {{
            "hook_type": "contrarian|statistic|question|story",
            "content": "full post text with hashtags",
            "predicted_engagement": 1-10,
            "reasoning": "why this might go viral"
        }}
    ],
    "recommended_variant": 0-2
}}

Remember: Independent expert voice ONLY. No employer references."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text.strip()
            match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if match:
                result = json.loads(match.group())

                # Validate all variants
                for variant in result.get('variants', []):
                    if 'content' in variant:
                        variant['content'] = self._validate_boundaries(variant['content'])

                result['topic'] = topic
                result['stream'] = stream
                result['platform'] = platform
                result['generated_at'] = format_timestamp()

                logger.info(f"Generated {len(result.get('variants', []))} viral variants for '{topic}'")
                return result

        except Exception as e:
            logger.error(f"Error generating viral post: {e}")

        # Fallback
        fallback_content = self.generate_post(topic, stream, platform)
        return {
            'variants': [{'content': fallback_content, 'hook_type': 'standard', 'predicted_engagement': 5}],
            'recommended_variant': 0,
            'topic': topic,
            'stream': stream,
            'platform': platform,
            'generated_at': format_timestamp(),
            'error': 'Viral generation failed, using standard'
        }

    def generate_thought_leadership_post(
        self,
        framework_name: str,
        content_type: str = 'original_framework'
    ) -> str:
        """
        Generate posts that establish authority through frameworks.

        Args:
            framework_name: Name of framework to present
            content_type: Type of authority content

        Returns:
            Generated authority post
        """
        self.rate_limiter.wait()

        # Try to get framework from knowledge base
        framework = self.kb.get_authority_framework(framework_name)

        prompt = f"""Generate an AUTHORITY-ESTABLISHING post for Alex Raif.

{WORKPLACE_BOUNDARY_PROMPT}

CONTENT TYPE: {content_type}
FRAMEWORK: {framework_name}

{"FRAMEWORK DETAILS:" + json.dumps(framework, indent=2) if framework else "Create this framework from scratch based on Alex's expertise."}

ALEX'S EXPERTISE AREAS:
- AI Security & Threat Modeling
- "Assume Breach" philosophy
- Zero Trust Architecture
- CISO leadership and strategy
- Enterprise compliance (HIPAA/HITRUST, SOC 2, ISO 27001)
- Career transitions into cybersecurity

AUTHORITY CONTENT REQUIREMENTS:
1. Present original insight that establishes expertise
2. Use specific examples (anonymized/generalized)
3. Create a memorable, referenceable framework
4. Provide actionable takeaways
5. Position Alex as THE expert on this topic

Content type specific guidance:
- original_framework: Introduce a new mental model
- data_analysis: Present analysis with specific numbers
- contrarian_take: Challenge common wisdom with evidence
- case_study: Tell a story with lessons learned

Generate the LinkedIn post (optimal length 150-300 words).
Return ONLY the post text with hashtags."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )

            content = response.content[0].text.strip()
            content = self._validate_boundaries(content)

            logger.info(f"Generated thought leadership post: {framework_name}")
            return content

        except Exception as e:
            logger.error(f"Error generating thought leadership post: {e}")
            return f"[Generation failed for framework: {framework_name}]"

    def save_draft(
        self,
        content: str,
        stream: str,
        platform: str,
        topic: str,
        metadata: Optional[Dict[str, Any]] = None,
        db_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Save generated content as a draft.

        Args:
            content: Post content
            stream: Content stream
            platform: Target platform
            topic: Post topic
            metadata: Additional metadata
            db_path: Optional database path

        Returns:
            Draft info with filepath
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        post_id = generate_content_id(content, stream)[:8]

        # Create filename
        filename = f"{timestamp}_{platform}_{post_id}.json"
        filepath = os.path.join(
            OUTPUT_DIR,
            'generated_posts',
            stream,
            filename
        )

        # Build draft data
        draft = {
            'content': content,
            'stream': stream,
            'platform': platform,
            'topic': topic,
            'generated_at': format_timestamp(),
            'status': 'draft',
            'metadata': metadata or {},
            'sources_used': metadata.get('sources_used', []) if metadata else []
        }

        # Save to file
        try:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(draft, f, indent=2)

            logger.info(f"Saved draft to {filepath}")

        except Exception as e:
            logger.error(f"Error saving draft: {e}")

        # Save to database if path provided
        if db_path:
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()

                cursor.execute('''
                    INSERT INTO generated_posts
                    (stream, platform, content, topic, generated_at, sources_used, status)
                    VALUES (?, ?, ?, ?, ?, ?, 'draft')
                ''', (
                    stream, platform, content, topic,
                    format_timestamp(),
                    json.dumps(draft.get('sources_used', []))
                ))

                conn.commit()
                draft['db_id'] = cursor.lastrowid
                conn.close()

            except Exception as e:
                logger.error(f"Error saving to database: {e}")

        draft['filepath'] = filepath
        return draft

    def generate_balanced_post(
        self,
        db_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate a post using stream balancing.

        Full workflow:
        1. Select stream via router
        2. Suggest topic
        3. Generate post
        4. Save draft
        5. Record generation

        Args:
            db_path: Database path for router and storage

        Returns:
            Generated post info
        """
        # Select stream based on balance
        stream = self.router.select_next_stream()

        # Suggest topic
        topic = self.router.suggest_topic(stream)

        # Generate post
        content = self.generate_post(topic, stream, 'linkedin')

        # Save draft
        draft = self.save_draft(
            content=content,
            stream=stream,
            platform='linkedin',
            topic=topic,
            db_path=db_path
        )

        # Record generation
        self.router.record_generation(stream, 'linkedin', content)

        return {
            'stream': stream,
            'topic': topic,
            'content': content,
            'filepath': draft.get('filepath'),
            'generated_at': format_timestamp()
        }

    def generate_multi_platform_content(
        self,
        topic: str,
        stream: str
    ) -> Dict[str, str]:
        """
        Generate optimized content for all platforms from one topic.

        Args:
            topic: Content topic
            stream: Content stream

        Returns:
            Dict mapping platforms to content
        """
        content = {}

        for platform in ['linkedin', 'twitter', 'facebook']:
            content[platform] = self.generate_post(topic, stream, platform)

        logger.info(f"Generated multi-platform content for '{topic}'")
        return content
