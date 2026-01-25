"""
Utility functions for the Autonomous Thought Leadership Engine.

Contains helpers for text processing, API calls, logging, and common operations.
"""

import os
import re
import json
import logging
import hashlib
import time
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from urllib.parse import urlparse

import requests

from .config import LOG_LEVEL, LOG_FORMAT, LOG_DIR, RATE_LIMITS


def setup_logging(name: str) -> logging.Logger:
    """
    Set up logging for a module.

    Args:
        name: The name of the logger (typically __name__)

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(LOG_LEVEL)

    # File handler
    os.makedirs(LOG_DIR, exist_ok=True)
    file_handler = logging.FileHandler(
        os.path.join(LOG_DIR, 'agent.log')
    )
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logger.addHandler(file_handler)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logger.addHandler(console_handler)

    return logger


def chunk_text(
    text: str,
    chunk_size: int = 750,
    overlap: int = 100
) -> List[str]:
    """
    Split text into overlapping chunks for embedding.

    Args:
        text: The text to chunk
        chunk_size: Target size for each chunk (500-1000 chars recommended)
        overlap: Number of characters to overlap between chunks

    Returns:
        List of text chunks
    """
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size

        # Try to break at a sentence or paragraph boundary
        if end < len(text):
            # Look for sentence end
            for boundary in ['. ', '.\n', '! ', '!\n', '? ', '?\n', '\n\n']:
                boundary_pos = text.rfind(boundary, start + chunk_size // 2, end)
                if boundary_pos != -1:
                    end = boundary_pos + len(boundary)
                    break

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        start = end - overlap

    return chunks


def extract_domain(url: str) -> str:
    """
    Extract the domain from a URL.

    Args:
        url: The URL to parse

    Returns:
        The domain (e.g., 'example.com')
    """
    try:
        parsed = urlparse(url)
        domain = parsed.netloc
        # Remove www. prefix
        if domain.startswith('www.'):
            domain = domain[4:]
        return domain
    except Exception:
        return ""


def generate_content_id(content: str, stream: str) -> str:
    """
    Generate a unique ID for content.

    Args:
        content: The content text
        stream: The content stream

    Returns:
        A unique hash-based ID
    """
    data = f"{content[:200]}:{stream}:{datetime.now().isoformat()}"
    return hashlib.sha256(data.encode()).hexdigest()[:16]


def clean_text(text: str) -> str:
    """
    Clean and normalize text content.

    Args:
        text: The text to clean

    Returns:
        Cleaned text
    """
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove special characters that might cause issues
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)
    # Normalize quotes
    text = text.replace('"', '"').replace('"', '"')
    text = text.replace(''', "'").replace(''', "'")
    return text.strip()


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length, breaking at word boundaries.

    Args:
        text: The text to truncate
        max_length: Maximum length (including suffix)
        suffix: String to append if truncated

    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text

    truncate_at = max_length - len(suffix)
    # Find last space before truncation point
    last_space = text.rfind(' ', 0, truncate_at)
    if last_space > truncate_at // 2:
        truncate_at = last_space

    return text[:truncate_at] + suffix


def format_timestamp(dt: Optional[datetime] = None) -> str:
    """
    Format a datetime as ISO string.

    Args:
        dt: The datetime to format (default: now)

    Returns:
        ISO formatted timestamp string
    """
    if dt is None:
        dt = datetime.now()
    return dt.isoformat()


def parse_timestamp(timestamp_str: str) -> Optional[datetime]:
    """
    Parse an ISO timestamp string.

    Args:
        timestamp_str: The timestamp string to parse

    Returns:
        datetime object or None if parsing fails
    """
    try:
        return datetime.fromisoformat(timestamp_str)
    except (ValueError, TypeError):
        return None


def safe_json_loads(json_str: str, default: Any = None) -> Any:
    """
    Safely parse JSON with a default value on failure.

    Args:
        json_str: The JSON string to parse
        default: Default value if parsing fails

    Returns:
        Parsed JSON or default value
    """
    try:
        return json.loads(json_str)
    except (json.JSONDecodeError, TypeError):
        return default


def retry_with_backoff(
    func,
    max_retries: int = 4,
    initial_delay: float = 2.0,
    backoff_factor: float = 2.0,
    exceptions: tuple = (requests.RequestException,)
):
    """
    Retry a function with exponential backoff.

    Args:
        func: The function to call (no arguments)
        max_retries: Maximum number of retries
        initial_delay: Initial delay in seconds
        backoff_factor: Multiplier for each retry
        exceptions: Tuple of exceptions to catch

    Returns:
        Result of the function call

    Raises:
        The last exception if all retries fail
    """
    delay = initial_delay
    last_exception = None

    for attempt in range(max_retries + 1):
        try:
            return func()
        except exceptions as e:
            last_exception = e
            if attempt < max_retries:
                time.sleep(delay)
                delay *= backoff_factor

    raise last_exception


class RateLimiter:
    """Simple rate limiter for API calls."""

    def __init__(self, calls_per_minute: int):
        """
        Initialize the rate limiter.

        Args:
            calls_per_minute: Maximum calls allowed per minute
        """
        self.calls_per_minute = calls_per_minute
        self.min_interval = 60.0 / calls_per_minute
        self.last_call = 0.0

    def wait(self):
        """Wait if necessary to respect rate limits."""
        now = time.time()
        elapsed = now - self.last_call
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_call = time.time()


def calculate_engagement_score(
    likes: int = 0,
    comments: int = 0,
    shares: int = 0
) -> float:
    """
    Calculate a weighted engagement score.

    Weights: likes=1, comments=3, shares=5

    Args:
        likes: Number of likes
        comments: Number of comments
        shares: Number of shares

    Returns:
        Weighted engagement score
    """
    return float(likes * 1 + comments * 3 + shares * 5)


def get_date_range(days: int = 7) -> tuple:
    """
    Get a date range from today going back N days.

    Args:
        days: Number of days to go back

    Returns:
        Tuple of (start_date, end_date) as ISO strings
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    return (start_date.isoformat(), end_date.isoformat())


def ensure_directories():
    """Ensure all required directories exist."""
    from .config import DATA_DIR, OUTPUT_DIR, LOG_DIR

    directories = [
        DATA_DIR,
        OUTPUT_DIR,
        LOG_DIR,
        os.path.join(DATA_DIR, 'source_content', 'professional'),
        os.path.join(DATA_DIR, 'source_content', 'cultural'),
        os.path.join(DATA_DIR, 'source_content', 'educational'),
        os.path.join(DATA_DIR, 'source_content', 'style_guides'),
        os.path.join(DATA_DIR, 'viral_examples'),
        os.path.join(DATA_DIR, 'chroma_db'),
        os.path.join(DATA_DIR, 'trends'),
        os.path.join(OUTPUT_DIR, 'generated_posts', 'professional'),
        os.path.join(OUTPUT_DIR, 'generated_posts', 'cultural'),
        os.path.join(OUTPUT_DIR, 'generated_posts', 'educational'),
        os.path.join(OUTPUT_DIR, 'analytics'),
    ]

    for directory in directories:
        os.makedirs(directory, exist_ok=True)


def sanitize_filename(name: str) -> str:
    """
    Sanitize a string for use as a filename.

    Args:
        name: The string to sanitize

    Returns:
        Safe filename string
    """
    # Remove or replace invalid characters
    name = re.sub(r'[<>:"/\\|?*]', '_', name)
    # Remove control characters
    name = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', name)
    # Limit length
    return name[:100].strip()


def extract_topics_from_text(text: str) -> List[str]:
    """
    Extract potential topics/keywords from text.

    Simple extraction based on common patterns.
    For better results, use Claude for topic extraction.

    Args:
        text: The text to analyze

    Returns:
        List of potential topic strings
    """
    # Common security/tech keywords to look for
    keywords = [
        'zero trust', 'ransomware', 'phishing', 'breach', 'vulnerability',
        'compliance', 'HIPAA', 'HITRUST', 'SOC 2', 'ISO 27001',
        'incident response', 'threat', 'attack', 'malware', 'security',
        'AI', 'machine learning', 'cloud', 'kubernetes', 'AWS',
        'CISO', 'cybersecurity', 'data protection', 'privacy'
    ]

    found = []
    text_lower = text.lower()

    for keyword in keywords:
        if keyword.lower() in text_lower:
            found.append(keyword)

    return found[:5]  # Return top 5 matches


def format_for_platform(content: str, platform: str) -> str:
    """
    Format content for a specific platform.

    Args:
        content: The content to format
        platform: Target platform (linkedin, twitter, facebook)

    Returns:
        Formatted content
    """
    if platform == 'twitter':
        # Ensure under 280 chars for single tweets
        if len(content) > 280:
            content = truncate_text(content, 277, "...")

    elif platform == 'linkedin':
        # Add line breaks for readability
        # LinkedIn displays better with shorter paragraphs
        lines = content.split('\n')
        formatted_lines = []
        for line in lines:
            if len(line) > 200 and '. ' in line:
                # Break long paragraphs
                sentences = line.split('. ')
                for i, sent in enumerate(sentences):
                    if i > 0 and i % 2 == 0:
                        formatted_lines.append('')
                    formatted_lines.append(sent + '.' if not sent.endswith('.') else sent)
            else:
                formatted_lines.append(line)
        content = '\n'.join(formatted_lines)

    return content
