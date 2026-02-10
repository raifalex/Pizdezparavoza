"""
Graphological Handwriting Psychology Analyzer

Analyzes handwriting images to extract graphological features and map them
to psychological personality traits using the Big Five (OCEAN) model and
traditional graphology principles.

Features analyzed:
    - Slant angle (emotional expression)
    - Writing pressure (emotional intensity)
    - Letter size (self-perception)
    - Spacing (social boundaries)
    - Baseline alignment (mood/outlook)
    - Zone proportions (psychological drives)
    - Margins (relationship with environment)
    - Connectivity (thinking style)

Based on research from:
    - Gavrilescu & Vizireanu (2018) - Neural network Big Five prediction
    - Samsuryadi et al. (2023) - ML classification framework
    - Traditional graphology methodology (Pulver zones, etc.)
"""

from handwriting_analyzer.analyzer import HandwritingAnalyzer

__version__ = "1.0.0"
__all__ = ["HandwritingAnalyzer"]
