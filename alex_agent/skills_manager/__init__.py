"""
Skills Manager - Install, manage, and analyze Claude Code skills/plugins.

This module provides tools for:
- Installing skills from GitHub repositories
- Listing and managing installed skills
- Analyzing skill safety for R&D evaluation
"""

from alex_agent.skills_manager.manager import SkillsManager
from alex_agent.skills_manager.safety_analyzer import SkillSafetyAnalyzer

__all__ = ["SkillsManager", "SkillSafetyAnalyzer"]
