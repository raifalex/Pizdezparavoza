"""
Alex Agent - Research Engine
Gathers daily trending topics, news, and content ideas
"""

import os
import requests
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import feedparser
from bs4 import BeautifulSoup
import json


class ResearchEngine:
    """
    Researches trending topics and generates content ideas
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.research_sources = config.get('research', {}).get('sources', [])

    def research_daily_topics(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Conduct daily research across all configured sources
        Returns organized topics by category
        """
        all_topics = {
            "trending": [],
            "tech_news": [],
            "business": [],
            "ai_ml": [],
            "general": []
        }

        # Research from different sources
        if "hackernews" in self.research_sources:
            all_topics["tech_news"].extend(self._research_hackernews())

        if "reddit" in self.research_sources:
            all_topics["trending"].extend(self._research_reddit())

        if "techcrunch" in self.research_sources:
            all_topics["tech_news"].extend(self._research_techcrunch())

        # Add timestamp
        research_data = {
            "research_date": datetime.now().isoformat(),
            "topics": all_topics,
            "summary": self._generate_research_summary(all_topics)
        }

        return research_data

    def _research_hackernews(self) -> List[Dict[str, Any]]:
        """Get trending topics from Hacker News"""
        try:
            # Get top stories from HN
            response = requests.get(
                "https://hacker-news.firebaseio.com/v0/topstories.json",
                timeout=10
            )
            story_ids = response.json()[:10]  # Top 10 stories

            topics = []
            for story_id in story_ids:
                story_response = requests.get(
                    f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json",
                    timeout=10
                )
                story = story_response.json()

                if story:
                    topics.append({
                        "title": story.get("title", ""),
                        "url": story.get("url", ""),
                        "score": story.get("score", 0),
                        "source": "hackernews"
                    })

            return topics
        except Exception as e:
            print(f"Error researching Hacker News: {e}")
            return []

    def _research_reddit(self) -> List[Dict[str, Any]]:
        """Get trending topics from relevant subreddits"""
        subreddits = ["technology", "artificial", "programming", "Futurology"]
        topics = []

        try:
            for subreddit in subreddits:
                url = f"https://www.reddit.com/r/{subreddit}/hot.json?limit=5"
                headers = {"User-Agent": "AlexAgent/1.0"}

                response = requests.get(url, headers=headers, timeout=10)
                data = response.json()

                for post in data.get("data", {}).get("children", []):
                    post_data = post.get("data", {})
                    topics.append({
                        "title": post_data.get("title", ""),
                        "url": f"https://reddit.com{post_data.get('permalink', '')}",
                        "score": post_data.get("score", 0),
                        "source": f"reddit/{subreddit}",
                        "subreddit": subreddit
                    })

            return topics
        except Exception as e:
            print(f"Error researching Reddit: {e}")
            return []

    def _research_techcrunch(self) -> List[Dict[str, Any]]:
        """Get latest tech news from TechCrunch RSS"""
        try:
            feed = feedparser.parse("https://techcrunch.com/feed/")
            topics = []

            for entry in feed.entries[:10]:
                topics.append({
                    "title": entry.get("title", ""),
                    "url": entry.get("link", ""),
                    "summary": entry.get("summary", ""),
                    "published": entry.get("published", ""),
                    "source": "techcrunch"
                })

            return topics
        except Exception as e:
            print(f"Error researching TechCrunch: {e}")
            return []

    def _generate_research_summary(self, topics: Dict[str, List[Dict]]) -> str:
        """Generate a summary of the research findings"""
        summary_parts = []

        for category, items in topics.items():
            if items:
                summary_parts.append(f"{category.upper()}: {len(items)} topics found")

        return " | ".join(summary_parts)

    def find_content_opportunities(self, research_data: Dict,
                                   persona_interests: List[str]) -> List[Dict[str, Any]]:
        """
        Analyze research data and find the best content opportunities
        based on Alex's interests and expertise
        """
        opportunities = []

        # Flatten all topics
        all_topics = []
        for category, topics_list in research_data.get("topics", {}).items():
            for topic in topics_list:
                topic["category"] = category
                all_topics.append(topic)

        # Score topics based on relevance to Alex's interests
        for topic in all_topics:
            score = self._score_topic_relevance(topic, persona_interests)
            if score > 0.5:  # Threshold for relevance
                opportunities.append({
                    "topic": topic,
                    "relevance_score": score,
                    "recommended_platforms": self._recommend_platforms(topic),
                    "content_angle": self._suggest_content_angle(topic)
                })

        # Sort by relevance
        opportunities.sort(key=lambda x: x["relevance_score"], reverse=True)

        return opportunities[:5]  # Top 5 opportunities

    def _score_topic_relevance(self, topic: Dict, interests: List[str]) -> float:
        """Score how relevant a topic is to Alex's interests"""
        title = topic.get("title", "").lower()
        score = 0.0

        # Check if any interest keywords appear in the title
        for interest in interests:
            if interest.lower() in title:
                score += 0.3

        # Bonus for high engagement (if available)
        if topic.get("score", 0) > 100:
            score += 0.2

        return min(score, 1.0)

    def _recommend_platforms(self, topic: Dict) -> List[str]:
        """Recommend which platforms this topic is best suited for"""
        platforms = []

        # Technical topics -> LinkedIn and Twitter
        tech_keywords = ["ai", "machine learning", "programming", "technology", "software"]
        if any(keyword in topic.get("title", "").lower() for keyword in tech_keywords):
            platforms.extend(["linkedin", "twitter"])

        # Trending topics -> Twitter
        if topic.get("score", 0) > 200:
            if "twitter" not in platforms:
                platforms.append("twitter")

        # Funny/entertaining -> Facebook
        funny_keywords = ["funny", "hilarious", "joke", "meme"]
        if any(keyword in topic.get("title", "").lower() for keyword in funny_keywords):
            platforms.append("facebook")

        return platforms if platforms else ["linkedin"]

    def _suggest_content_angle(self, topic: Dict) -> str:
        """Suggest how to approach this topic"""
        angles = [
            "Share your expert perspective on this trending topic",
            "Provide a contrarian view that challenges conventional thinking",
            "Break down the implications for businesses/professionals",
            "Share a personal experience related to this topic",
            "Make predictions about where this trend is heading"
        ]

        # Simple logic - can be enhanced with AI
        return angles[0]

    def get_trending_hashtags(self, platform: str = "twitter") -> List[str]:
        """
        Get currently trending hashtags for a platform
        Note: Requires platform API access for real-time data
        """
        # Placeholder - would integrate with platform APIs
        default_hashtags = {
            "linkedin": ["#Leadership", "#Innovation", "#Technology", "#AI", "#BusinessGrowth"],
            "twitter": ["#Tech", "#AI", "#Innovation", "#FutureTech", "#Startup"],
            "facebook": []
        }

        return default_hashtags.get(platform, [])


class ContentIdeaGenerator:
    """
    Generate content ideas based on research and persona
    """

    def __init__(self, research_engine: ResearchEngine, knowledge_base):
        self.research_engine = research_engine
        self.knowledge_base = knowledge_base

    def generate_daily_content_plan(self) -> Dict[str, Any]:
        """
        Create a complete content plan for the day
        """
        # Do research
        research_data = self.research_engine.research_daily_topics()

        # Get Alex's interests
        persona = self.knowledge_base.persona
        interests = persona.get("interests", [])

        # Find opportunities
        opportunities = self.research_engine.find_content_opportunities(
            research_data, interests
        )

        # Create content plan
        content_plan = {
            "date": datetime.now().isoformat(),
            "research_summary": research_data.get("summary", ""),
            "opportunities": opportunities,
            "suggested_posts": {
                "linkedin": [],
                "twitter": [],
                "facebook": []
            }
        }

        # Map opportunities to posts
        for opp in opportunities[:3]:  # Top 3 opportunities
            for platform in opp["recommended_platforms"]:
                content_plan["suggested_posts"][platform].append({
                    "topic": opp["topic"]["title"],
                    "angle": opp["content_angle"],
                    "source_url": opp["topic"].get("url", "")
                })

        return content_plan


if __name__ == "__main__":
    # Example usage
    config = {
        "research": {
            "sources": ["hackernews", "reddit", "techcrunch"]
        }
    }

    researcher = ResearchEngine(config)
    research_data = researcher.research_daily_topics()

    print("Research Summary:")
    print(json.dumps(research_data["summary"], indent=2))
    print(f"\nTotal topics found: {sum(len(topics) for topics in research_data['topics'].values())}")
