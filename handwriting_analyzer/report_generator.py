"""
Psychological Report Generator

Generates comprehensive, readable reports from handwriting analysis results.
Supports multiple output formats:
- Terminal (rich console output)
- Plain text
- JSON
- HTML
"""

import json
from datetime import datetime
from dataclasses import asdict
from typing import Optional

from handwriting_analyzer.feature_extractor import HandwritingFeatures
from handwriting_analyzer.trait_mapper import PsychologicalProfile


class ReportGenerator:
    """Generates formatted psychological reports from analysis results."""

    def generate_text_report(
        self,
        features: HandwritingFeatures,
        profile: PsychologicalProfile,
        image_path: str = "",
    ) -> str:
        """Generate a comprehensive plain text report."""
        lines = []
        sep = "=" * 70

        lines.append(sep)
        lines.append("  GRAPHOLOGICAL HANDWRITING PSYCHOLOGY ANALYSIS REPORT")
        lines.append(sep)
        lines.append(f"  Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        if image_path:
            lines.append(f"  Sample: {image_path}")
        lines.append(sep)
        lines.append("")

        # --- Raw Features Section ---
        lines.append("1. HANDWRITING FEATURES DETECTED")
        lines.append("-" * 40)
        lines.append("")

        lines.append(f"  Slant:        {features.slant_category.replace('_', ' ').title()}")
        lines.append(f"                Angle: {features.slant_angle:.1f} deg | Consistency: {features.slant_consistency:.1f}")
        lines.append(f"  Pressure:     {features.pressure_category.title()}")
        lines.append(f"                Mean: {features.pressure_mean:.1f} | Std: {features.pressure_std:.1f}")
        lines.append(f"  Size:         {features.size_category.title()}")
        lines.append(f"                Avg height: {features.letter_height_mean:.1f}px")
        lines.append(f"  Spacing:      {features.spacing_category.title()}")
        lines.append(f"                Word gap: {features.word_spacing_mean:.1f}px | Line gap: {features.line_spacing_mean:.1f}px")
        lines.append(f"  Baseline:     {features.baseline_category.title()}")
        lines.append(f"                Angle: {features.baseline_angle:.2f} deg")
        lines.append(f"  Zones:        {features.zone_category.replace('_', ' ').title()}")
        lines.append(f"                Upper: {features.upper_zone_ratio:.0%} | Middle: {features.middle_zone_ratio:.0%} | Lower: {features.lower_zone_ratio:.0%}")
        lines.append(f"  Margins:      {features.margin_category.title()}")
        lines.append(f"                L: {features.left_margin:.0%} | R: {features.right_margin:.0%} | T: {features.top_margin:.0%} | B: {features.bottom_margin:.0%}")
        lines.append(f"  Connectivity: {features.connectivity_category.title()}")
        lines.append(f"                Connected ratio: {features.connectivity_ratio:.0%}")
        lines.append(f"  Regularity:   {features.regularity_score:.0%}")
        lines.append("")

        # --- Big Five Section ---
        lines.append("2. BIG FIVE PERSONALITY PROFILE (OCEAN)")
        lines.append("-" * 40)
        lines.append("")

        bf = profile.big_five
        for trait_name, score in bf.as_dict().items():
            bar = _score_bar(score)
            label = _big_five_label(trait_name, score)
            lines.append(f"  {trait_name:<28} {bar} {score:.0%}  {label}")

        lines.append("")

        # --- Graphology Traits Section ---
        lines.append("3. DETAILED PSYCHOLOGICAL TRAITS")
        lines.append("-" * 40)
        lines.append("")

        traits = profile.traits

        lines.append("  EMOTIONAL DIMENSION")
        lines.append(f"    Expressiveness:     {_score_bar(traits.emotional_expressiveness)} {traits.emotional_expressiveness:.0%}")
        lines.append(f"    Stability:          {_score_bar(traits.emotional_stability)} {traits.emotional_stability:.0%}")
        lines.append(f"    Intensity:          {_score_bar(traits.emotional_intensity)} {traits.emotional_intensity:.0%}")
        lines.append("")

        lines.append("  SOCIAL DIMENSION")
        lines.append(f"    Orientation:        {traits.social_orientation.title()}")
        lines.append(f"    Need for Space:     {_score_bar(traits.social_need_for_space)} {traits.social_need_for_space:.0%}")
        lines.append(f"    Communication:      {traits.social_communication.title()}")
        lines.append("")

        lines.append("  INTELLECTUAL DIMENSION")
        lines.append(f"    Thinking Style:     {traits.thinking_style.title()}")
        lines.append(f"    Creativity:         {_score_bar(traits.creativity)} {traits.creativity:.0%}")
        lines.append(f"    Attention to Detail: {_score_bar(traits.attention_to_detail)} {traits.attention_to_detail:.0%}")
        lines.append("")

        lines.append("  DRIVE & ENERGY")
        lines.append(f"    Energy Level:       {_score_bar(traits.energy_level)} {traits.energy_level:.0%}")
        lines.append(f"    Determination:      {_score_bar(traits.determination)} {traits.determination:.0%}")
        lines.append(f"    Ambition:           {_score_bar(traits.ambition)} {traits.ambition:.0%}")
        lines.append("")

        lines.append("  SELF-IMAGE")
        lines.append(f"    Self-Confidence:    {_score_bar(traits.self_confidence)} {traits.self_confidence:.0%}")
        lines.append(f"    Self-Discipline:    {_score_bar(traits.self_discipline)} {traits.self_discipline:.0%}")
        lines.append("")

        lines.append("  MOOD & OUTLOOK")
        lines.append(f"    Optimism:           {_score_bar(traits.optimism)} {traits.optimism:.0%}")
        lines.append(f"    Current Mood:       {traits.current_mood.title()}")
        lines.append("")

        lines.append("  ADAPTABILITY")
        lines.append(f"    Adaptability:       {_score_bar(traits.adaptability)} {traits.adaptability:.0%}")
        lines.append(f"    Conventionality:    {_score_bar(traits.conventionality)} {traits.conventionality:.0%}")
        lines.append("")

        # --- Key Observations ---
        lines.append("4. KEY OBSERVATIONS")
        lines.append("-" * 40)
        lines.append("")
        for i, obs in enumerate(profile.key_observations, 1):
            lines.append(f"  {i}. {obs}")
            lines.append("")

        # --- Personality Summary ---
        lines.append("5. PERSONALITY SUMMARY")
        lines.append("-" * 40)
        lines.append("")
        summary = self._generate_summary(features, profile)
        for line in _wrap_text(summary, 66):
            lines.append(f"  {line}")
        lines.append("")

        # --- Disclaimers ---
        lines.append(sep)
        lines.append("  DISCLAIMER")
        lines.append(sep)
        for warning in profile.warnings:
            for line in _wrap_text(warning, 66):
                lines.append(f"  {line}")
        lines.append("")
        lines.append(sep)

        return "\n".join(lines)

    def generate_json_report(
        self,
        features: HandwritingFeatures,
        profile: PsychologicalProfile,
        image_path: str = "",
    ) -> str:
        """Generate a JSON-formatted report."""
        report = {
            "report_type": "graphological_handwriting_analysis",
            "timestamp": datetime.now().isoformat(),
            "image_path": image_path,
            "features": {
                "slant": {
                    "category": features.slant_category,
                    "angle": features.slant_angle,
                    "consistency": features.slant_consistency,
                },
                "pressure": {
                    "category": features.pressure_category,
                    "mean": features.pressure_mean,
                    "std": features.pressure_std,
                },
                "size": {
                    "category": features.size_category,
                    "mean_height": features.letter_height_mean,
                    "std_height": features.letter_height_std,
                },
                "spacing": {
                    "category": features.spacing_category,
                    "word_spacing": features.word_spacing_mean,
                    "letter_spacing": features.letter_spacing_mean,
                    "line_spacing": features.line_spacing_mean,
                    "word_spacing_ratio": features.word_spacing_ratio,
                    "line_spacing_ratio": features.line_spacing_ratio,
                },
                "baseline": {
                    "category": features.baseline_category,
                    "angle": features.baseline_angle,
                    "consistency": features.baseline_consistency,
                },
                "zones": {
                    "category": features.zone_category,
                    "upper_ratio": features.upper_zone_ratio,
                    "middle_ratio": features.middle_zone_ratio,
                    "lower_ratio": features.lower_zone_ratio,
                },
                "margins": {
                    "category": features.margin_category,
                    "left": features.left_margin,
                    "right": features.right_margin,
                    "top": features.top_margin,
                    "bottom": features.bottom_margin,
                },
                "connectivity": {
                    "category": features.connectivity_category,
                    "ratio": features.connectivity_ratio,
                },
                "regularity_score": features.regularity_score,
            },
            "big_five": profile.big_five.as_dict(),
            "psychological_traits": profile.traits.as_dict(),
            "key_observations": profile.key_observations,
            "warnings": profile.warnings,
        }
        return json.dumps(report, indent=2, ensure_ascii=False)

    def generate_html_report(
        self,
        features: HandwritingFeatures,
        profile: PsychologicalProfile,
        image_path: str = "",
    ) -> str:
        """Generate an HTML-formatted report."""
        bf = profile.big_five
        traits = profile.traits
        summary = self._generate_summary(features, profile)

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Handwriting Psychology Analysis Report</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f5f5; color: #333; line-height: 1.6; }}
        .container {{ max-width: 900px; margin: 40px auto; background: white; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.1); overflow: hidden; }}
        .header {{ background: linear-gradient(135deg, #2c3e50, #3498db); color: white; padding: 40px; text-align: center; }}
        .header h1 {{ font-size: 1.8em; margin-bottom: 10px; }}
        .header .meta {{ opacity: 0.8; font-size: 0.9em; }}
        .section {{ padding: 30px 40px; border-bottom: 1px solid #eee; }}
        .section:last-child {{ border-bottom: none; }}
        .section h2 {{ color: #2c3e50; margin-bottom: 20px; font-size: 1.3em; border-left: 4px solid #3498db; padding-left: 12px; }}
        .feature-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 15px; }}
        .feature-item {{ background: #f8f9fa; padding: 12px 16px; border-radius: 8px; }}
        .feature-label {{ font-weight: 600; color: #555; font-size: 0.85em; text-transform: uppercase; }}
        .feature-value {{ font-size: 1.1em; color: #2c3e50; margin-top: 4px; }}
        .bar-container {{ background: #e9ecef; border-radius: 10px; height: 24px; margin: 8px 0; overflow: hidden; position: relative; }}
        .bar {{ height: 100%; border-radius: 10px; transition: width 0.3s; }}
        .bar-label {{ position: absolute; right: 8px; top: 2px; font-size: 0.8em; font-weight: 600; }}
        .bar-o {{ background: linear-gradient(90deg, #9b59b6, #8e44ad); }}
        .bar-c {{ background: linear-gradient(90deg, #27ae60, #2ecc71); }}
        .bar-e {{ background: linear-gradient(90deg, #e67e22, #f39c12); }}
        .bar-a {{ background: linear-gradient(90deg, #3498db, #2980b9); }}
        .bar-n {{ background: linear-gradient(90deg, #e74c3c, #c0392b); }}
        .bar-default {{ background: linear-gradient(90deg, #95a5a6, #7f8c8d); }}
        .trait-group {{ margin-bottom: 25px; }}
        .trait-group h3 {{ color: #7f8c8d; font-size: 0.9em; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 10px; }}
        .observation {{ background: #fff3cd; border-left: 4px solid #ffc107; padding: 12px 16px; margin-bottom: 10px; border-radius: 0 8px 8px 0; font-size: 0.95em; }}
        .summary {{ background: #d4edda; border-left: 4px solid #28a745; padding: 16px 20px; border-radius: 0 8px 8px 0; font-size: 1em; }}
        .disclaimer {{ background: #f8d7da; border-left: 4px solid #dc3545; padding: 16px 20px; border-radius: 0 8px 8px 0; font-size: 0.85em; color: #721c24; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Graphological Handwriting Psychology Analysis</h1>
            <div class="meta">
                Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                {f' | Sample: {image_path}' if image_path else ''}
            </div>
        </div>

        <div class="section">
            <h2>Handwriting Features Detected</h2>
            <div class="feature-grid">
                <div class="feature-item">
                    <div class="feature-label">Slant</div>
                    <div class="feature-value">{features.slant_category.replace('_', ' ').title()} ({features.slant_angle:.1f}&deg;)</div>
                </div>
                <div class="feature-item">
                    <div class="feature-label">Pressure</div>
                    <div class="feature-value">{features.pressure_category.title()} (intensity: {features.pressure_mean:.0f}/255)</div>
                </div>
                <div class="feature-item">
                    <div class="feature-label">Size</div>
                    <div class="feature-value">{features.size_category.title()} (avg: {features.letter_height_mean:.0f}px)</div>
                </div>
                <div class="feature-item">
                    <div class="feature-label">Spacing</div>
                    <div class="feature-value">{features.spacing_category.title()}</div>
                </div>
                <div class="feature-item">
                    <div class="feature-label">Baseline</div>
                    <div class="feature-value">{features.baseline_category.title()} ({features.baseline_angle:.1f}&deg;)</div>
                </div>
                <div class="feature-item">
                    <div class="feature-label">Zones</div>
                    <div class="feature-value">{features.zone_category.replace('_', ' ').title()}</div>
                </div>
                <div class="feature-item">
                    <div class="feature-label">Margins</div>
                    <div class="feature-value">{features.margin_category.title()}</div>
                </div>
                <div class="feature-item">
                    <div class="feature-label">Connectivity</div>
                    <div class="feature-value">{features.connectivity_category.title()} ({features.connectivity_ratio:.0%})</div>
                </div>
            </div>
        </div>

        <div class="section">
            <h2>Big Five Personality Profile (OCEAN)</h2>
            {_html_bar("Openness to Experience", bf.openness, "bar-o")}
            {_html_bar("Conscientiousness", bf.conscientiousness, "bar-c")}
            {_html_bar("Extraversion", bf.extraversion, "bar-e")}
            {_html_bar("Agreeableness", bf.agreeableness, "bar-a")}
            {_html_bar("Neuroticism", bf.neuroticism, "bar-n")}
        </div>

        <div class="section">
            <h2>Detailed Psychological Traits</h2>

            <div class="trait-group">
                <h3>Emotional</h3>
                {_html_bar("Expressiveness", traits.emotional_expressiveness, "bar-default")}
                {_html_bar("Stability", traits.emotional_stability, "bar-default")}
                {_html_bar("Intensity", traits.emotional_intensity, "bar-default")}
            </div>

            <div class="trait-group">
                <h3>Social</h3>
                <div class="feature-item" style="margin-bottom:8px;">
                    <span class="feature-label">Orientation:</span> {traits.social_orientation.title()} |
                    <span class="feature-label">Communication:</span> {traits.social_communication.title()}
                </div>
                {_html_bar("Need for Personal Space", traits.social_need_for_space, "bar-default")}
            </div>

            <div class="trait-group">
                <h3>Intellectual</h3>
                <div class="feature-item" style="margin-bottom:8px;">
                    <span class="feature-label">Thinking Style:</span> {traits.thinking_style.title()}
                </div>
                {_html_bar("Creativity", traits.creativity, "bar-default")}
                {_html_bar("Attention to Detail", traits.attention_to_detail, "bar-default")}
            </div>

            <div class="trait-group">
                <h3>Drive & Energy</h3>
                {_html_bar("Energy Level", traits.energy_level, "bar-default")}
                {_html_bar("Determination", traits.determination, "bar-default")}
                {_html_bar("Ambition", traits.ambition, "bar-default")}
            </div>

            <div class="trait-group">
                <h3>Self-Image</h3>
                {_html_bar("Self-Confidence", traits.self_confidence, "bar-default")}
                {_html_bar("Self-Discipline", traits.self_discipline, "bar-default")}
            </div>

            <div class="trait-group">
                <h3>Mood & Outlook</h3>
                {_html_bar("Optimism", traits.optimism, "bar-default")}
                <div class="feature-item">
                    <span class="feature-label">Current Mood:</span> {traits.current_mood.title()}
                </div>
            </div>
        </div>

        <div class="section">
            <h2>Key Observations</h2>
            {''.join(f'<div class="observation">{obs}</div>' for obs in profile.key_observations)}
        </div>

        <div class="section">
            <h2>Personality Summary</h2>
            <div class="summary">{summary}</div>
        </div>

        <div class="section">
            <h2>Disclaimer</h2>
            {''.join(f'<div class="disclaimer">{w}</div>' for w in profile.warnings)}
        </div>
    </div>
</body>
</html>"""
        return html

    def _generate_summary(self, features: HandwritingFeatures, profile: PsychologicalProfile) -> str:
        """Generate a narrative personality summary."""
        bf = profile.big_five
        traits = profile.traits
        parts = []

        # Opening based on dominant Big Five trait
        scores = bf.as_dict()
        dominant = max(scores, key=scores.get)
        dominant_score = scores[dominant]

        if dominant == "Openness to Experience" and dominant_score > 0.6:
            parts.append(
                "This handwriting reveals a curious, imaginative personality with a strong "
                "appetite for new ideas and experiences."
            )
        elif dominant == "Conscientiousness" and dominant_score > 0.6:
            parts.append(
                "This handwriting indicates a disciplined, organized individual who values "
                "structure and reliability."
            )
        elif dominant == "Extraversion" and dominant_score > 0.6:
            parts.append(
                "This handwriting belongs to a socially energetic, outgoing personality who "
                "thrives on interaction and external stimulation."
            )
        elif dominant == "Agreeableness" and dominant_score > 0.6:
            parts.append(
                "This handwriting suggests a cooperative, empathetic person who prioritizes "
                "harmony and positive relationships."
            )
        elif dominant == "Neuroticism" and dominant_score > 0.6:
            parts.append(
                "This handwriting reveals an emotionally sensitive personality who experiences "
                "feelings with considerable depth and intensity."
            )
        else:
            parts.append(
                "This handwriting presents a balanced personality profile without extreme "
                "tendencies in any single dimension."
            )

        # Social style
        if traits.social_orientation == "extroverted":
            parts.append(
                "Socially, this person gravitates toward others and draws energy from "
                "interpersonal connections."
            )
        elif traits.social_orientation == "introverted":
            parts.append(
                "Socially, this person values solitude and inner reflection, preferring "
                "meaningful one-on-one interactions over group settings."
            )

        # Thinking style
        if traits.thinking_style == "analytical":
            parts.append(
                "Their thinking style is systematic and logical, preferring to work through "
                "problems step by step."
            )
        elif traits.thinking_style == "intuitive":
            parts.append(
                "Their thinking style is intuitive and creative, often arriving at insights "
                "through leaps of understanding rather than linear analysis."
            )

        # Energy and drive
        if traits.energy_level > 0.65:
            parts.append(
                "There is considerable energy and drive evident in the writing, suggesting "
                "someone who tackles life with vigor."
            )
        elif traits.energy_level < 0.35:
            parts.append(
                "The energy level reflected in the writing is measured and restrained, "
                "suggesting a person who conserves resources carefully."
            )

        # Mood
        if traits.current_mood in ("optimistic", "enthusiastic"):
            parts.append(
                f"The current emotional tone is {traits.current_mood}, with the writing "
                "showing forward momentum and positive engagement."
            )
        elif traits.current_mood in ("pessimistic", "depressed"):
            parts.append(
                "The current emotional tone suggests some heaviness or discouragement, "
                "though this may be situational rather than a permanent state."
            )

        return " ".join(parts)


def _score_bar(score: float, width: int = 20) -> str:
    """Generate a text-based progress bar."""
    filled = int(score * width)
    empty = width - filled
    return f"[{'#' * filled}{'.' * empty}]"


def _big_five_label(trait: str, score: float) -> str:
    """Generate a descriptive label for a Big Five score."""
    labels = {
        "Openness to Experience": {
            "high": "Curious, Creative",
            "mid": "Moderate Openness",
            "low": "Practical, Conventional",
        },
        "Conscientiousness": {
            "high": "Organized, Disciplined",
            "mid": "Moderate Organization",
            "low": "Flexible, Spontaneous",
        },
        "Extraversion": {
            "high": "Outgoing, Energetic",
            "mid": "Balanced Social Energy",
            "low": "Reserved, Reflective",
        },
        "Agreeableness": {
            "high": "Cooperative, Empathetic",
            "mid": "Balanced Agreeableness",
            "low": "Competitive, Direct",
        },
        "Neuroticism": {
            "high": "Emotionally Reactive",
            "mid": "Moderate Sensitivity",
            "low": "Calm, Resilient",
        },
    }

    trait_labels = labels.get(trait, {"high": "High", "mid": "Moderate", "low": "Low"})

    if score >= 0.65:
        return trait_labels["high"]
    elif score <= 0.35:
        return trait_labels["low"]
    else:
        return trait_labels["mid"]


def _html_bar(label: str, score: float, bar_class: str) -> str:
    """Generate an HTML bar visualization."""
    pct = int(score * 100)
    return f"""
    <div style="margin-bottom: 12px;">
        <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
            <span style="font-weight: 600; font-size: 0.9em;">{label}</span>
            <span style="font-weight: 600; font-size: 0.9em;">{pct}%</span>
        </div>
        <div class="bar-container">
            <div class="bar {bar_class}" style="width: {pct}%;"></div>
        </div>
    </div>"""


def _wrap_text(text: str, width: int) -> list:
    """Wrap text to a given width."""
    words = text.split()
    lines = []
    current_line = []
    current_length = 0

    for word in words:
        if current_length + len(word) + 1 > width and current_line:
            lines.append(" ".join(current_line))
            current_line = [word]
            current_length = len(word)
        else:
            current_line.append(word)
            current_length += len(word) + 1

    if current_line:
        lines.append(" ".join(current_line))

    return lines
