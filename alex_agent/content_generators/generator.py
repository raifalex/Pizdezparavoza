"""
Alex Agent - Content Generator
Creates platform-specific content using Claude API
"""

import os
from typing import Dict, Any, List, Optional
from anthropic import Anthropic
from datetime import datetime
import json
import yaml
from pathlib import Path


class ContentGenerator:
    """
    Generates engaging content for different platforms
    """

    def __init__(self, knowledge_base, config_path: str = "alex_agent/config/config.yaml"):
        self.knowledge_base = knowledge_base
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        self.platform_configs = self.config['platforms']
        self.profile_config = self.config['profile']

    def generate_linkedin_post(self, topic: Optional[str] = None,
                               research_context: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate a professional, knowledgeable LinkedIn post
        that will drive engagement
        """
        # Get relevant knowledge about Alex
        persona_summary = self.knowledge_base.get_persona_summary()

        # Get relevant memories if topic is provided
        relevant_knowledge = ""
        if topic:
            knowledge_items = self.knowledge_base.retrieve_relevant_knowledge(topic, n_results=3)
            relevant_knowledge = "\n".join([item['content'] for item in knowledge_items])

        # Build the prompt
        prompt = self._build_linkedin_prompt(
            persona_summary=persona_summary,
            relevant_knowledge=relevant_knowledge,
            research_context=research_context,
            topic=topic
        )

        # Generate content using Claude
        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}]
        )

        content = response.content[0].text

        # Parse the response (expecting JSON format)
        try:
            post_data = json.loads(content)
        except json.JSONDecodeError:
            # If not JSON, treat as plain text
            post_data = {"content": content, "hashtags": []}

        return {
            "platform": "linkedin",
            "content": post_data.get("content", content),
            "hashtags": post_data.get("hashtags", []),
            "generated_at": datetime.now().isoformat(),
            "topic": topic,
            "engagement_prediction": post_data.get("engagement_score", "high")
        }

    def _build_linkedin_prompt(self, persona_summary: str, relevant_knowledge: str,
                               research_context: Optional[str], topic: Optional[str]) -> str:
        """Build the prompt for LinkedIn content generation"""
        return f"""You are creating a LinkedIn post as Alex, a professional thought leader.

ALEX'S PERSONA:
{persona_summary}

RELEVANT KNOWLEDGE FROM ALEX'S EXPERIENCE:
{relevant_knowledge if relevant_knowledge else "Use general knowledge and Alex's persona."}

{f"CURRENT RESEARCH/TRENDING TOPIC: {research_context}" if research_context else ""}

{f"SPECIFIC TOPIC TO COVER: {topic}" if topic else "Choose a relevant topic based on Alex's expertise."}

LINKEDIN POST REQUIREMENTS:
- Tone: {self.profile_config['tone']['linkedin']}
- Style: Professional, thought-provoking, and valuable
- Length: 150-300 words (sweet spot for engagement)
- Structure: Hook -> Insight -> Value -> Call-to-action
- Goal: Drive comments, likes, and shares

POST FORMULA FOR MAXIMUM ENGAGEMENT:
1. Start with a hook (surprising stat, bold statement, or question)
2. Share a unique insight or perspective (based on Alex's experience)
3. Provide actionable value or thought-provoking ideas
4. End with a question or call-to-action to drive comments
5. Include {self.platform_configs['linkedin']['hashtag_count']} relevant hashtags

RESPOND IN THIS JSON FORMAT:
{{
  "content": "The actual post content here...",
  "hashtags": ["Hashtag1", "Hashtag2", "Hashtag3"],
  "engagement_score": "high/medium/low",
  "reasoning": "Why this post will perform well"
}}

Create a post that will EXPLODE with engagement - comments, likes, and shares.
Make it authentic to Alex's voice and expertise."""

    def generate_twitter_post(self, topic: Optional[str] = None,
                             research_context: Optional[str] = None,
                             thread: bool = False) -> Dict[str, Any]:
        """
        Generate sophisticated, authoritative tweets
        """
        persona_summary = self.knowledge_base.get_persona_summary()

        relevant_knowledge = ""
        if topic:
            knowledge_items = self.knowledge_base.retrieve_relevant_knowledge(topic, n_results=2)
            relevant_knowledge = "\n".join([item['content'] for item in knowledge_items])

        prompt = self._build_twitter_prompt(
            persona_summary=persona_summary,
            relevant_knowledge=relevant_knowledge,
            research_context=research_context,
            topic=topic,
            thread=thread
        )

        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}]
        )

        content = response.content[0].text

        try:
            tweet_data = json.loads(content)
        except json.JSONDecodeError:
            tweet_data = {"tweets": [content] if not thread else [content]}

        return {
            "platform": "twitter",
            "tweets": tweet_data.get("tweets", [content]),
            "is_thread": thread,
            "generated_at": datetime.now().isoformat(),
            "topic": topic
        }

    def _build_twitter_prompt(self, persona_summary: str, relevant_knowledge: str,
                             research_context: Optional[str], topic: Optional[str],
                             thread: bool) -> str:
        """Build the prompt for Twitter content generation"""
        thread_instruction = """
CREATE A THREAD (3-5 tweets):
- Each tweet must be under 280 characters
- First tweet: Hook that makes people want to read more
- Middle tweets: Valuable insights, one per tweet
- Last tweet: Strong conclusion or call-to-action
""" if thread else "CREATE A SINGLE TWEET (under 280 characters)"

        return f"""You are creating Twitter content as Alex, a sophisticated authority in your field.

ALEX'S PERSONA:
{persona_summary}

RELEVANT KNOWLEDGE:
{relevant_knowledge if relevant_knowledge else "Use Alex's expertise."}

{f"CURRENT RESEARCH/TRENDING: {research_context}" if research_context else ""}
{f"TOPIC: {topic}" if topic else "Choose a relevant topic."}

TWITTER POST REQUIREMENTS:
- Tone: {self.profile_config['tone']['twitter']}
- Style: {self.platform_configs['twitter']['style']}
- Max length: 280 characters per tweet
- Goal: Establish authority, drive engagement (likes, retweets, replies)

{thread_instruction}

ENGAGEMENT TACTICS:
- Use power words and strong statements
- Share counterintuitive insights
- Ask thought-provoking questions
- Use strategic line breaks for readability
- Include 1-2 relevant hashtags (not more!)

RESPOND IN JSON FORMAT:
{{
  "tweets": ["Tweet 1 text here...", "Tweet 2 text here..."],
  "engagement_tactics": ["List tactics used"],
  "expected_impact": "high/medium/low"
}}

Make it punchy, insightful, and authoritative. Make Alex stand out!"""

    def generate_facebook_post(self, topic: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate funny, hilarious Facebook posts for the "rusim al rusim" group
        """
        persona_summary = self.knowledge_base.get_persona_summary()

        relevant_knowledge = ""
        if topic:
            knowledge_items = self.knowledge_base.retrieve_relevant_knowledge(topic, n_results=2)
            relevant_knowledge = "\n".join([item['content'] for item in knowledge_items])

        prompt = self._build_facebook_prompt(
            persona_summary=persona_summary,
            relevant_knowledge=relevant_knowledge,
            topic=topic
        )

        response = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}]
        )

        content = response.content[0].text

        try:
            post_data = json.loads(content)
        except json.JSONDecodeError:
            post_data = {"content": content}

        return {
            "platform": "facebook",
            "content": post_data.get("content", content),
            "group": self.platform_configs['facebook']['group'],
            "generated_at": datetime.now().isoformat(),
            "topic": topic
        }

    def _build_facebook_prompt(self, persona_summary: str, relevant_knowledge: str,
                               topic: Optional[str]) -> str:
        """Build the prompt for Facebook content generation"""
        return f"""You are creating a Facebook post as Alex for the "rusim al rusim" group.

ALEX'S PERSONA:
{persona_summary}

RELEVANT KNOWLEDGE:
{relevant_knowledge if relevant_knowledge else "Use Alex's personality."}

{f"TOPIC/THEME: {topic}" if topic else "Choose something relatable and funny."}

FACEBOOK POST REQUIREMENTS:
- Tone: {self.profile_config['tone']['facebook']}
- Style: Hilarious, entertaining, relatable
- Group: "rusim al rusim" (Russian speakers)
- Length: 100-300 words
- Include emojis: {self.platform_configs['facebook']['include_emojis']}
- Goal: Make people laugh, get lots of reactions and comments

POST FORMULA:
1. Start with something relatable or absurd
2. Build up the humor
3. Deliver the punchline or funny observation
4. End with something that invites comments/reactions

HUMOR STYLES TO USE:
- Observational humor about daily life
- Self-deprecating jokes
- Absurd situations
- Wordplay and puns
- Cultural references (appropriate for the group)

RESPOND IN JSON FORMAT:
{{
  "content": "The hilarious post content here...",
  "humor_type": "observational/absurd/etc",
  "expected_reactions": "high/medium/low"
}}

Make it HILARIOUS! The goal is to make people laugh out loud!"""

    def generate_content_batch(self, requests: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Generate multiple pieces of content at once

        Args:
            requests: List of dicts with platform, topic, and other params

        Returns:
            List of generated content items
        """
        results = []

        for req in requests:
            platform = req.get('platform')
            topic = req.get('topic')
            research_context = req.get('research_context')

            try:
                if platform == 'linkedin':
                    content = self.generate_linkedin_post(topic, research_context)
                elif platform == 'twitter':
                    content = self.generate_twitter_post(
                        topic, research_context,
                        thread=req.get('thread', False)
                    )
                elif platform == 'facebook':
                    content = self.generate_facebook_post(topic)
                else:
                    content = {"error": f"Unknown platform: {platform}"}

                results.append(content)
            except Exception as e:
                results.append({
                    "platform": platform,
                    "error": str(e),
                    "generated_at": datetime.now().isoformat()
                })

        return results


if __name__ == "__main__":
    # Example usage
    from alex_agent.knowledge_base.persona import AlexPersona

    # Initialize
    persona = AlexPersona()
    generator = ContentGenerator(persona)

    # Generate LinkedIn post
    post = generator.generate_linkedin_post(
        topic="The future of AI in business",
        research_context="Recent breakthrough in GPT-4 capabilities"
    )

    print("Generated LinkedIn Post:")
    print(json.dumps(post, indent=2))
