"""
Autonomous Thought Leadership Engine for Alex Raif.

This package provides components for building and maintaining thought leadership
through intelligent content discovery, generation, and optimization.
"""

from .config import (
    ANTHROPIC_API_KEY,
    CONTENT_BOUNDARIES,
    STREAM_DISTRIBUTION,
    STYLE_RULES,
    FOCUS_AREAS,
    PLATFORM_CONFIG
)

from .knowledge_base import KnowledgeBase
from .source_discovery import SourceDiscovery
from .viral_analyzer import ViralAnalyzer
from .trend_detector import TrendDetector
from .research_agent import ResearchAgent
from .content_strategist import ContentStrategist
from .content_generator import ContentGenerator
from .content_router import ContentRouter
from .performance_tracker import PerformanceTracker
from .scheduler import AgentScheduler

__version__ = "1.0.0"
__author__ = "Alex Raif"

__all__ = [
    'KnowledgeBase',
    'SourceDiscovery',
    'ViralAnalyzer',
    'TrendDetector',
    'ResearchAgent',
    'ContentStrategist',
    'ContentGenerator',
    'ContentRouter',
    'PerformanceTracker',
    'AgentScheduler',
    'CONTENT_BOUNDARIES',
    'STREAM_DISTRIBUTION',
    'STYLE_RULES',
    'FOCUS_AREAS',
    'PLATFORM_CONFIG'
]
