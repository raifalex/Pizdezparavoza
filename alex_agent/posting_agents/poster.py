"""
Alex Agent - Posting Agents
Handles posting content to different platforms
"""

import os
from typing import Dict, Any, List, Optional
import tweepy
import requests
from datetime import datetime
import json


class PlatformPoster:
    """
    Base class for platform-specific posters
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.post_history = []

    def log_post(self, platform: str, content: str, response: Any, success: bool):
        """Log posting activity"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "platform": platform,
            "content_preview": content[:100] + "..." if len(content) > 100 else content,
            "success": success,
            "response": str(response)
        }
        self.post_history.append(log_entry)

        # Save to file
        log_file = f"logs/posts_{datetime.now().strftime('%Y%m%d')}.json"
        os.makedirs("logs", exist_ok=True)

        try:
            with open(log_file, 'a') as f:
                f.write(json.dumps(log_entry) + "\n")
        except Exception as e:
            print(f"Error logging post: {e}")


class TwitterPoster(PlatformPoster):
    """
    Posts content to Twitter/X
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)

        # Initialize Twitter API v2 client
        self.client = tweepy.Client(
            bearer_token=os.getenv("TWITTER_BEARER_TOKEN"),
            consumer_key=os.getenv("TWITTER_API_KEY"),
            consumer_secret=os.getenv("TWITTER_API_SECRET"),
            access_token=os.getenv("TWITTER_ACCESS_TOKEN"),
            access_token_secret=os.getenv("TWITTER_ACCESS_TOKEN_SECRET")
        )

    def post_tweet(self, content: str) -> Dict[str, Any]:
        """Post a single tweet"""
        try:
            response = self.client.create_tweet(text=content)

            self.log_post("twitter", content, response.data, True)

            return {
                "success": True,
                "tweet_id": response.data['id'],
                "platform": "twitter",
                "posted_at": datetime.now().isoformat()
            }
        except Exception as e:
            self.log_post("twitter", content, str(e), False)
            return {
                "success": False,
                "error": str(e),
                "platform": "twitter"
            }

    def post_thread(self, tweets: List[str]) -> Dict[str, Any]:
        """Post a Twitter thread"""
        try:
            tweet_ids = []
            previous_tweet_id = None

            for tweet_content in tweets:
                if previous_tweet_id:
                    # Reply to previous tweet to create thread
                    response = self.client.create_tweet(
                        text=tweet_content,
                        in_reply_to_tweet_id=previous_tweet_id
                    )
                else:
                    # First tweet
                    response = self.client.create_tweet(text=tweet_content)

                previous_tweet_id = response.data['id']
                tweet_ids.append(previous_tweet_id)

            self.log_post("twitter_thread", " | ".join(tweets), tweet_ids, True)

            return {
                "success": True,
                "tweet_ids": tweet_ids,
                "thread_length": len(tweets),
                "platform": "twitter",
                "posted_at": datetime.now().isoformat()
            }
        except Exception as e:
            self.log_post("twitter_thread", " | ".join(tweets), str(e), False)
            return {
                "success": False,
                "error": str(e),
                "platform": "twitter"
            }


class LinkedInPoster(PlatformPoster):
    """
    Posts content to LinkedIn
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.access_token = os.getenv("LINKEDIN_ACCESS_TOKEN")

    def post_to_linkedin(self, content: str, hashtags: List[str] = None) -> Dict[str, Any]:
        """Post to LinkedIn feed"""
        try:
            # Add hashtags to content
            if hashtags:
                content += "\n\n" + " ".join([f"#{tag}" for tag in hashtags])

            # Get user ID first
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json"
            }

            # Get user profile
            profile_response = requests.get(
                "https://api.linkedin.com/v2/me",
                headers=headers
            )

            if profile_response.status_code != 200:
                raise Exception(f"Failed to get LinkedIn profile: {profile_response.text}")

            user_id = profile_response.json()["id"]

            # Create post
            post_data = {
                "author": f"urn:li:person:{user_id}",
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {
                            "text": content
                        },
                        "shareMediaCategory": "NONE"
                    }
                },
                "visibility": {
                    "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
                }
            }

            response = requests.post(
                "https://api.linkedin.com/v2/ugcPosts",
                headers=headers,
                json=post_data
            )

            if response.status_code in [200, 201]:
                self.log_post("linkedin", content, response.json(), True)
                return {
                    "success": True,
                    "post_id": response.json().get("id"),
                    "platform": "linkedin",
                    "posted_at": datetime.now().isoformat()
                }
            else:
                raise Exception(f"LinkedIn API error: {response.text}")

        except Exception as e:
            self.log_post("linkedin", content, str(e), False)
            return {
                "success": False,
                "error": str(e),
                "platform": "linkedin"
            }


class FacebookPoster(PlatformPoster):
    """
    Posts content to Facebook (page or group)
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.access_token = os.getenv("FACEBOOK_ACCESS_TOKEN")
        self.group_id = os.getenv("FACEBOOK_GROUP_ID")

    def post_to_group(self, content: str) -> Dict[str, Any]:
        """Post to Facebook group"""
        try:
            url = f"https://graph.facebook.com/v18.0/{self.group_id}/feed"

            data = {
                "message": content,
                "access_token": self.access_token
            }

            response = requests.post(url, data=data)

            if response.status_code == 200:
                response_data = response.json()
                self.log_post("facebook_group", content, response_data, True)

                return {
                    "success": True,
                    "post_id": response_data.get("id"),
                    "platform": "facebook",
                    "posted_at": datetime.now().isoformat()
                }
            else:
                raise Exception(f"Facebook API error: {response.text}")

        except Exception as e:
            self.log_post("facebook_group", content, str(e), False)
            return {
                "success": False,
                "error": str(e),
                "platform": "facebook"
            }


class PostingCoordinator:
    """
    Coordinates posting across all platforms
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.twitter_poster = TwitterPoster(config)
        self.linkedin_poster = LinkedInPoster(config)
        self.facebook_poster = FacebookPoster(config)

    def post_content(self, content_item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Post a single content item to the appropriate platform
        """
        platform = content_item.get("platform")

        try:
            if platform == "twitter":
                if content_item.get("is_thread"):
                    return self.twitter_poster.post_thread(content_item["tweets"])
                else:
                    return self.twitter_poster.post_tweet(content_item["tweets"][0])

            elif platform == "linkedin":
                return self.linkedin_poster.post_to_linkedin(
                    content_item["content"],
                    content_item.get("hashtags", [])
                )

            elif platform == "facebook":
                return self.facebook_poster.post_to_group(content_item["content"])

            else:
                return {
                    "success": False,
                    "error": f"Unknown platform: {platform}"
                }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "platform": platform
            }

    def post_daily_content(self, content_items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Post all daily content items
        """
        results = {
            "posted_at": datetime.now().isoformat(),
            "total_items": len(content_items),
            "successes": 0,
            "failures": 0,
            "details": []
        }

        for item in content_items:
            result = self.post_content(item)
            results["details"].append(result)

            if result.get("success"):
                results["successes"] += 1
            else:
                results["failures"] += 1

        return results


if __name__ == "__main__":
    # Example usage
    import yaml

    with open("alex_agent/config/config.yaml", 'r') as f:
        config = yaml.safe_load(f)

    coordinator = PostingCoordinator(config)

    # Example: Post to Twitter
    test_content = {
        "platform": "twitter",
        "tweets": ["This is a test tweet from Alex Agent! 🚀 #AI #Innovation"],
        "is_thread": False
    }

    # result = coordinator.post_content(test_content)
    # print(json.dumps(result, indent=2))
    print("Posting coordinator initialized. Ready to post!")
