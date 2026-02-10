"""
Graphological Handwriting Psychology Analyzer

Main orchestrator that combines:
1. Image processing (OpenCV pipeline)
2. Feature extraction (graphological measurements)
3. Trait mapping (Big Five + traditional graphology)
4. Report generation (text, JSON, HTML)

Usage:
    analyzer = HandwritingAnalyzer()
    result = analyzer.analyze("handwriting_sample.png")
    print(result.text_report)
"""

import os
import json
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional

from handwriting_analyzer.image_processor import ImageProcessor, ProcessedImage
from handwriting_analyzer.feature_extractor import FeatureExtractor, HandwritingFeatures
from handwriting_analyzer.trait_mapper import TraitMapper, PsychologicalProfile
from handwriting_analyzer.report_generator import ReportGenerator


@dataclass
class AnalysisResult:
    """Complete analysis result container."""
    image_path: str
    features: HandwritingFeatures
    profile: PsychologicalProfile
    text_report: str
    json_report: str
    html_report: str
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


class HandwritingAnalyzer:
    """Main graphological handwriting psychology analyzer.

    Processes handwriting images through a complete pipeline:
    image -> preprocessing -> feature extraction -> trait mapping -> report

    Example:
        analyzer = HandwritingAnalyzer()
        result = analyzer.analyze("sample.png")
        print(result.text_report)
        result.save("output/")
    """

    def __init__(self, target_width: int = 1200):
        self.image_processor = ImageProcessor(target_width=target_width)
        self.feature_extractor = FeatureExtractor()
        self.trait_mapper = TraitMapper()
        self.report_generator = ReportGenerator()

    def analyze(self, image_path: str) -> AnalysisResult:
        """Run complete handwriting analysis on an image.

        Args:
            image_path: Path to the handwriting sample image.
                Supported formats: PNG, JPG, JPEG, BMP, TIFF.

        Returns:
            AnalysisResult with features, psychological profile, and reports.

        Raises:
            FileNotFoundError: If image_path does not exist.
            ValueError: If image cannot be read or processed.
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")

        # Step 1: Image processing
        processed = self.image_processor.process(image_path)

        # Step 2: Feature extraction
        features = self.feature_extractor.extract(processed)

        # Step 3: Psychological trait mapping
        profile = self.trait_mapper.map(features)

        # Step 4: Report generation
        text_report = self.report_generator.generate_text_report(
            features, profile, image_path
        )
        json_report = self.report_generator.generate_json_report(
            features, profile, image_path
        )
        html_report = self.report_generator.generate_html_report(
            features, profile, image_path
        )

        return AnalysisResult(
            image_path=image_path,
            features=features,
            profile=profile,
            text_report=text_report,
            json_report=json_report,
            html_report=html_report,
        )

    def analyze_multiple(self, image_paths: list) -> list:
        """Analyze multiple handwriting samples.

        Useful for comparing handwriting across different samples from
        the same or different writers.

        Args:
            image_paths: List of paths to handwriting images.

        Returns:
            List of AnalysisResult objects.
        """
        results = []
        for path in image_paths:
            try:
                result = self.analyze(path)
                results.append(result)
            except (FileNotFoundError, ValueError) as e:
                print(f"Skipping {path}: {e}")
        return results

    def save_result(self, result: AnalysisResult, output_dir: str):
        """Save analysis results to files.

        Creates:
            - <basename>_report.txt (text report)
            - <basename>_report.json (JSON data)
            - <basename>_report.html (HTML report)

        Args:
            result: AnalysisResult from analyze().
            output_dir: Directory to save reports.
        """
        os.makedirs(output_dir, exist_ok=True)
        basename = os.path.splitext(os.path.basename(result.image_path))[0]

        text_path = os.path.join(output_dir, f"{basename}_report.txt")
        json_path = os.path.join(output_dir, f"{basename}_report.json")
        html_path = os.path.join(output_dir, f"{basename}_report.html")

        with open(text_path, "w", encoding="utf-8") as f:
            f.write(result.text_report)

        with open(json_path, "w", encoding="utf-8") as f:
            f.write(result.json_report)

        with open(html_path, "w", encoding="utf-8") as f:
            f.write(result.html_report)

        return {
            "text": text_path,
            "json": json_path,
            "html": html_path,
        }

    def get_feature_summary(self, features: HandwritingFeatures) -> dict:
        """Get a concise summary of extracted features."""
        return {
            "slant": features.slant_category,
            "pressure": features.pressure_category,
            "size": features.size_category,
            "spacing": features.spacing_category,
            "baseline": features.baseline_category,
            "zones": features.zone_category,
            "margins": features.margin_category,
            "connectivity": features.connectivity_category,
            "regularity": f"{features.regularity_score:.0%}",
        }

    def compare_samples(self, results: list) -> dict:
        """Compare multiple handwriting analysis results.

        Identifies consistent traits and variations across samples.

        Args:
            results: List of AnalysisResult objects from the same writer.

        Returns:
            Dictionary with consistency analysis.
        """
        if len(results) < 2:
            return {"error": "Need at least 2 samples to compare"}

        comparison = {
            "sample_count": len(results),
            "consistent_features": [],
            "variable_features": [],
            "average_big_five": {},
            "trait_stability": {},
        }

        # Check feature consistency
        feature_names = ["slant_category", "pressure_category", "size_category",
                        "spacing_category", "baseline_category", "zone_category"]

        for feature in feature_names:
            values = [getattr(r.features, feature) for r in results]
            if len(set(values)) == 1:
                comparison["consistent_features"].append({
                    "feature": feature.replace("_category", ""),
                    "value": values[0],
                })
            else:
                comparison["variable_features"].append({
                    "feature": feature.replace("_category", ""),
                    "values": list(set(values)),
                })

        # Average Big Five scores
        bf_keys = ["openness", "conscientiousness", "extraversion",
                   "agreeableness", "neuroticism"]
        for key in bf_keys:
            scores = [getattr(r.profile.big_five, key) for r in results]
            import numpy as np
            comparison["average_big_five"][key] = {
                "mean": float(np.mean(scores)),
                "std": float(np.std(scores)),
                "stable": float(np.std(scores)) < 0.1,
            }

        return comparison
