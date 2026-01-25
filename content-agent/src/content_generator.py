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
    PLATFORM_DIFFERENTIATION,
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
        Generate PLATFORM-NATIVE content for a specific topic, stream, and platform.

        CRITICAL: Each platform gets completely different content - not reformatted versions.
        - LinkedIn: Professional framework posts with technical depth
        - Twitter: Punchy hot takes and threaded breakdowns
        - Facebook: Personal stories with universal lessons

        Args:
            topic: Content topic
            stream: Content stream
            platform: Target platform

        Returns:
            Generated platform-native post content
        """
        self.rate_limiter.wait()

        context = self.build_context(topic, stream)
        platform_config = PLATFORM_CONFIG.get(platform, {})

        # Build platform-specific requirements
        platform_purpose = platform_config.get('purpose', 'Engage audience')
        platform_audience = platform_config.get('audience', 'General')
        platform_tone = platform_config.get('tone', 'Professional')
        platform_structure = platform_config.get('structure', 'Hook -> Content -> CTA')
        platform_examples = platform_config.get('examples', [])
        platform_never = platform_config.get('never', [])
        platform_language = platform_config.get('language', 'English')
        platform_language_note = platform_config.get('language_note', '')

        # Build example posts section
        examples_section = ""
        if platform_examples:
            examples_section = "\nEXAMPLES OF IDEAL POSTS FOR THIS PLATFORM:\n"
            for ex in platform_examples:
                examples_section += f"- \"{ex}\"\n"

        # Build "never do" section
        never_section = ""
        if platform_never:
            never_section = "\nNEVER DO ON THIS PLATFORM:\n"
            for nv in platform_never:
                never_section += f"- {nv}\n"

        # Build language section
        language_section = f"\nLANGUAGE: {platform_language}"
        if platform_language_note:
            language_section += f"\n{platform_language_note}"
        if platform_language == 'Hebrew':
            language_section += "\nCRITICAL: Write the ENTIRE post in Hebrew (עברית). Use natural Israeli Hebrew, not formal/biblical."

        prompt = f"""You are generating a {platform.upper()}-NATIVE post for Alex Raif's {stream} content stream.

CRITICAL: This must be NATIVE content for {platform.upper()} - NOT a reformatted version of content that could work on other platforms.

{WORKPLACE_BOUNDARY_PROMPT}

ALEX RAIF PROFILE:
- CISO based in Netanya, Israel
- Russian-Israeli immigrant
- "Assume Breach" philosophy advocate
- Building 24-week cybersecurity career course
- Has semi-trailer license as backup plan
- Direct, no-BS communication style
- No emojis in professional content

PLATFORM: {platform.upper()}
PURPOSE: {platform_purpose}
AUDIENCE: {platform_audience}
TONE: {platform_tone}
STRUCTURE: {platform_structure}

PLATFORM SPECIFICATIONS:
- Optimal length: {platform_config.get('optimal_length', '150-300 words')}
- Formats: {platform_config.get('formats', ['post'])}
- Hashtag count: {platform_config.get('hashtag_count', '3-5')}
- Content mix: {platform_config.get('content_mix', 'Varies')}
{language_section}
{examples_section}
{never_section}

CONTEXT:
{context}

TOPIC: {topic}

PLATFORM-NATIVE GENERATION REQUIREMENTS:
1. This content MUST feel native to {platform.upper()} - it should not work well if copy-pasted to other platforms
2. Match the tone, structure, and format expectations of {platform.upper()} users
3. Use Alex's authentic voice adapted for this platform's audience
4. {platform_structure}
5. NO corporate jargon or buzzwords
6. INDEPENDENT EXPERT framing only

Generate the {platform.upper()}-native post now. Return ONLY the post text with hashtags at the end.
Do not include any preamble, explanation, or meta-commentary."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )

            content = response.content[0].text.strip()

            # Validate workplace boundaries
            content = self._validate_boundaries(content)

            # Format for platform
            content = format_for_platform(content, platform)

            logger.info(f"Generated {platform}-NATIVE post for '{topic}' ({stream})")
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

    def generate_cross_platform_set(
        self,
        topic: str,
        stream: str,
        platforms: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Generate COMPLETELY DIFFERENT native content for each platform from one topic.

        CRITICAL: This does NOT create reformatted versions. Each platform gets unique
        content that leverages platform-specific features and audience expectations.

        Example for topic "New critical AI vulnerability disclosed":
        - LinkedIn: Long-form framework post with technical breakdown, mitigation steps
        - Twitter: Hot take thread "Everyone's panicking. Here's what CISOs need to know:"
        - Facebook: Personal story "My daughter asked why I was working Saturday morning..."

        Args:
            topic: Core topic to adapt
            stream: Content stream
            platforms: List of platforms (defaults to all three)

        Returns:
            Dict with platform-native content and differentiation metadata
        """
        if platforms is None:
            platforms = ['linkedin', 'twitter', 'facebook']

        self.rate_limiter.wait()

        # First, get platform differentiation guidance from AI
        differentiation_prompt = f"""You are planning COMPLETELY DIFFERENT content for the same topic across multiple platforms.

TOPIC: {topic}
STREAM: {stream}

CRITICAL RULE: {PLATFORM_DIFFERENTIATION['core_principle']}

PLATFORM ROLES:
- LINKEDIN: {PLATFORM_CONFIG['linkedin']['purpose']}
  Audience: {PLATFORM_CONFIG['linkedin']['audience']}
  Tone: {PLATFORM_CONFIG['linkedin']['tone']}

- TWITTER: {PLATFORM_CONFIG['twitter']['purpose']}
  Audience: {PLATFORM_CONFIG['twitter']['audience']}
  Tone: {PLATFORM_CONFIG['twitter']['tone']}

- FACEBOOK: {PLATFORM_CONFIG['facebook']['purpose']}
  Audience: {PLATFORM_CONFIG['facebook']['audience']}
  Tone: {PLATFORM_CONFIG['facebook']['tone']}

For each platform, plan a COMPLETELY DIFFERENT angle/approach to this topic.
The content must NOT be reformatted versions of each other.

Return JSON:
{{
    "linkedin_angle": "brief description of unique angle for LinkedIn",
    "twitter_angle": "brief description of unique angle for Twitter",
    "facebook_angle": "brief description of unique angle for Facebook",
    "differentiation_check": "explanation of how these are truly different, not reformatted"
}}"""

        try:
            # Get differentiation plan
            plan_response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=500,
                messages=[{"role": "user", "content": differentiation_prompt}]
            )

            plan_text = plan_response.content[0].text.strip()
            match = re.search(r'\{.*\}', plan_text, re.DOTALL)
            differentiation_plan = json.loads(match.group()) if match else {}

        except Exception as e:
            logger.warning(f"Could not generate differentiation plan: {e}")
            differentiation_plan = {}

        # Generate content for each platform with specific angle guidance
        result = {
            'topic': topic,
            'stream': stream,
            'generated_at': format_timestamp(),
            'differentiation_plan': differentiation_plan,
            'platforms': {}
        }

        for platform in platforms:
            angle_key = f"{platform}_angle"
            platform_angle = differentiation_plan.get(angle_key, '')

            # Generate with angle guidance
            content = self._generate_with_angle(topic, stream, platform, platform_angle)
            result['platforms'][platform] = {
                'content': content,
                'angle': platform_angle,
                'platform_config': {
                    'purpose': PLATFORM_CONFIG.get(platform, {}).get('purpose', ''),
                    'tone': PLATFORM_CONFIG.get(platform, {}).get('tone', ''),
                    'optimal_length': PLATFORM_CONFIG.get(platform, {}).get('optimal_length', '')
                }
            }

        logger.info(f"Generated cross-platform set for '{topic}' with unique angles for each platform")
        return result

    def _generate_with_angle(
        self,
        topic: str,
        stream: str,
        platform: str,
        angle: str
    ) -> str:
        """
        Generate platform-native content with a specific angle/approach.

        Args:
            topic: Content topic
            stream: Content stream
            platform: Target platform
            angle: Specific angle to take for this platform

        Returns:
            Generated content
        """
        platform_config = PLATFORM_CONFIG.get(platform, {})
        context = self.build_context(topic, stream)

        # Build platform-specific requirements
        examples_section = ""
        if platform_config.get('examples'):
            examples_section = "\nEXAMPLES OF IDEAL POSTS:\n"
            for ex in platform_config['examples']:
                examples_section += f"- \"{ex}\"\n"

        never_section = ""
        if platform_config.get('never'):
            never_section = "\nNEVER DO:\n"
            for nv in platform_config['never']:
                never_section += f"- {nv}\n"

        angle_guidance = ""
        if angle:
            angle_guidance = f"\nSPECIFIC ANGLE FOR THIS POST:\n{angle}\n"

        # Language requirements
        platform_language = platform_config.get('language', 'English')
        language_instruction = f"\nLANGUAGE: Write in {platform_language}."
        if platform_language == 'Hebrew':
            language_instruction = "\nLANGUAGE: Write the ENTIRE post in perfect Hebrew (עברית). Use natural Israeli Hebrew with colloquialisms. NOT English."

        prompt = f"""Generate a {platform.upper()}-NATIVE post for Alex Raif.

{WORKPLACE_BOUNDARY_PROMPT}

ALEX RAIF PROFILE:
- CISO based in Netanya, Israel
- Russian-Israeli immigrant
- "Assume Breach" philosophy advocate
- Direct, no-BS communication style

PLATFORM: {platform.upper()}
PURPOSE: {platform_config.get('purpose', 'Engage audience')}
AUDIENCE: {platform_config.get('audience', 'General')}
TONE: {platform_config.get('tone', 'Professional')}
STRUCTURE: {platform_config.get('structure', 'Hook -> Content -> CTA')}
OPTIMAL LENGTH: {platform_config.get('optimal_length', 'Varies')}
HASHTAGS: {platform_config.get('hashtag_count', '3-5')}
{language_instruction}
{examples_section}
{never_section}
{angle_guidance}

TOPIC: {topic}
STREAM: {stream}

CONTEXT:
{context}

CRITICAL: Generate content that is NATIVE to {platform.upper()}.
This should NOT work well if copy-pasted to other platforms.

Return ONLY the post text with hashtags. No preamble or meta-commentary."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )

            content = response.content[0].text.strip()
            content = self._validate_boundaries(content)
            content = format_for_platform(content, platform)

            return content

        except Exception as e:
            logger.error(f"Error generating {platform} content with angle: {e}")
            return self.generate_post(topic, stream, platform)

    def generate_multi_platform_content(
        self,
        topic: str,
        stream: str
    ) -> Dict[str, str]:
        """
        DEPRECATED: Use generate_cross_platform_set instead.

        Generate content for all platforms from one topic.
        This is a simplified wrapper around generate_cross_platform_set.

        Args:
            topic: Content topic
            stream: Content stream

        Returns:
            Dict mapping platforms to content
        """
        logger.warning("generate_multi_platform_content is deprecated. Use generate_cross_platform_set instead.")

        result = self.generate_cross_platform_set(topic, stream)

        # Extract just the content for backward compatibility
        content = {}
        for platform, data in result.get('platforms', {}).items():
            content[platform] = data.get('content', '')

        return content
