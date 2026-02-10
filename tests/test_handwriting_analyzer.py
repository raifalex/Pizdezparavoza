"""
Tests for the Graphological Handwriting Psychology Analyzer.

Creates synthetic handwriting-like images and validates the full pipeline.
"""

import os
import sys
import json
import tempfile
import numpy as np
import cv2

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from handwriting_analyzer.image_processor import ImageProcessor
from handwriting_analyzer.feature_extractor import FeatureExtractor
from handwriting_analyzer.trait_mapper import TraitMapper
from handwriting_analyzer.report_generator import ReportGenerator
from handwriting_analyzer.analyzer import HandwritingAnalyzer


def create_test_handwriting_image(
    text_lines=None,
    slant=0,
    size=1.0,
    pressure=2,
    spacing=1.0,
    baseline_slope=0,
    width=800,
    height=400,
):
    """Create a synthetic handwriting-like image for testing.

    Args:
        text_lines: List of text strings to render.
        slant: Italic angle in degrees (positive = right slant).
        size: Font scale multiplier.
        pressure: Stroke thickness (1-4).
        spacing: Word spacing multiplier.
        baseline_slope: Baseline angle in degrees.
        width, height: Image dimensions.

    Returns:
        Path to the created temporary image file.
    """
    if text_lines is None:
        text_lines = [
            "The quick brown fox jumps",
            "over the lazy dog happily",
            "while the sun shines bright",
        ]

    img = np.ones((height, width, 3), dtype=np.uint8) * 255  # White background

    font = cv2.FONT_HERSHEY_SCRIPT_SIMPLEX
    font_scale = 0.7 * size
    color = (0, 0, 0)
    thickness = pressure

    y_offset = 80
    line_gap = int(60 * size)

    for i, line in enumerate(text_lines):
        y = y_offset + i * line_gap + int(i * line_gap * baseline_slope / 10)
        x = 60

        # Apply slant by using a shear transformation on individual words
        words = line.split()
        for j, word in enumerate(words):
            cv2.putText(img, word, (x, y), font, font_scale, color, thickness)
            text_size = cv2.getTextSize(word, font, font_scale, thickness)[0]
            x += text_size[0] + int(20 * spacing)

    # Apply global slant if specified
    if slant != 0:
        rows, cols = img.shape[:2]
        shear_factor = np.tan(np.radians(slant)) * 0.3
        M = np.float32([[1, shear_factor, 0], [0, 1, 0]])
        img = cv2.warpAffine(img, M, (cols, rows), borderValue=(255, 255, 255))

    # Save to temp file
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    cv2.imwrite(tmp.name, img)
    return tmp.name


def test_image_processor():
    """Test the image processing pipeline."""
    print("Testing ImageProcessor...")
    img_path = create_test_handwriting_image()
    try:
        processor = ImageProcessor()
        result = processor.process(img_path)

        assert result.original is not None, "Original image should not be None"
        assert result.grayscale is not None, "Grayscale should not be None"
        assert result.binary is not None, "Binary image should not be None"
        assert result.height > 0, "Height should be positive"
        assert result.width > 0, "Width should be positive"
        assert len(result.contours) > 0, "Should find contours"
        assert len(result.bounding_boxes) > 0, "Should find bounding boxes"

        print(f"  Contours found: {len(result.contours)}")
        print(f"  Bounding boxes: {len(result.bounding_boxes)}")
        print(f"  Line segments: {len(result.line_segments)}")
        print(f"  Image size: {result.width}x{result.height}")
        print("  PASSED")
    finally:
        os.unlink(img_path)


def test_feature_extractor():
    """Test feature extraction from processed images."""
    print("\nTesting FeatureExtractor...")
    img_path = create_test_handwriting_image()
    try:
        processor = ImageProcessor()
        processed = processor.process(img_path)

        extractor = FeatureExtractor()
        features = extractor.extract(processed)

        assert features.slant_category in (
            "left", "slightly_left", "upright", "slightly_right", "right", "variable"
        ), f"Invalid slant category: {features.slant_category}"

        assert features.pressure_category in (
            "light", "medium", "heavy", "variable"
        ), f"Invalid pressure category: {features.pressure_category}"

        assert features.size_category in (
            "small", "medium", "large", "variable"
        ), f"Invalid size category: {features.size_category}"

        assert 0 <= features.regularity_score <= 1, "Regularity should be 0-1"

        print(f"  Slant: {features.slant_category} ({features.slant_angle:.1f} deg)")
        print(f"  Pressure: {features.pressure_category} (mean={features.pressure_mean:.1f})")
        print(f"  Size: {features.size_category} (height={features.letter_height_mean:.1f}px)")
        print(f"  Spacing: {features.spacing_category}")
        print(f"  Baseline: {features.baseline_category} ({features.baseline_angle:.2f} deg)")
        print(f"  Zones: {features.zone_category}")
        print(f"  Margins: {features.margin_category}")
        print(f"  Connectivity: {features.connectivity_category}")
        print(f"  Regularity: {features.regularity_score:.0%}")
        print("  PASSED")
    finally:
        os.unlink(img_path)


def test_trait_mapper():
    """Test psychological trait mapping."""
    print("\nTesting TraitMapper...")
    img_path = create_test_handwriting_image(slant=15, pressure=3, size=1.2)
    try:
        processor = ImageProcessor()
        processed = processor.process(img_path)

        extractor = FeatureExtractor()
        features = extractor.extract(processed)

        mapper = TraitMapper()
        profile = mapper.map(features)

        bf = profile.big_five
        assert 0 <= bf.openness <= 1, "Openness should be 0-1"
        assert 0 <= bf.conscientiousness <= 1, "Conscientiousness should be 0-1"
        assert 0 <= bf.extraversion <= 1, "Extraversion should be 0-1"
        assert 0 <= bf.agreeableness <= 1, "Agreeableness should be 0-1"
        assert 0 <= bf.neuroticism <= 1, "Neuroticism should be 0-1"

        assert len(profile.key_observations) > 0, "Should have observations"
        assert len(profile.warnings) > 0, "Should have disclaimers"

        print("  Big Five Profile:")
        for trait, score in bf.as_dict().items():
            print(f"    {trait}: {score:.0%}")

        traits = profile.traits
        print(f"\n  Social Orientation: {traits.social_orientation}")
        print(f"  Thinking Style: {traits.thinking_style}")
        print(f"  Current Mood: {traits.current_mood}")
        print(f"  Key Observations: {len(profile.key_observations)}")
        print("  PASSED")
    finally:
        os.unlink(img_path)


def test_report_generator():
    """Test report generation in all formats."""
    print("\nTesting ReportGenerator...")
    img_path = create_test_handwriting_image()
    try:
        analyzer = HandwritingAnalyzer()
        result = analyzer.analyze(img_path)

        # Text report
        assert len(result.text_report) > 100, "Text report should be substantial"
        assert "BIG FIVE" in result.text_report, "Should contain Big Five section"
        assert "DISCLAIMER" in result.text_report, "Should contain disclaimer"

        # JSON report
        json_data = json.loads(result.json_report)
        assert "big_five" in json_data, "JSON should contain big_five"
        assert "features" in json_data, "JSON should contain features"
        assert "psychological_traits" in json_data, "JSON should contain traits"

        # HTML report
        assert "<html" in result.html_report, "Should be valid HTML"
        assert "Big Five" in result.html_report, "HTML should contain Big Five"

        print(f"  Text report length: {len(result.text_report)} chars")
        print(f"  JSON report length: {len(result.json_report)} chars")
        print(f"  HTML report length: {len(result.html_report)} chars")
        print("  PASSED")
    finally:
        os.unlink(img_path)


def test_full_pipeline():
    """Test the complete analysis pipeline end-to-end."""
    print("\nTesting Full Pipeline (HandwritingAnalyzer)...")
    img_path = create_test_handwriting_image(
        text_lines=[
            "Psychology reveals itself",
            "through the patterns we make",
            "in our everyday writing",
            "without conscious awareness",
        ],
        slant=10,
        size=1.1,
        pressure=2,
        spacing=1.2,
    )
    try:
        analyzer = HandwritingAnalyzer()
        result = analyzer.analyze(img_path)

        assert result.image_path == img_path
        assert result.features is not None
        assert result.profile is not None
        assert result.text_report is not None
        assert result.json_report is not None
        assert result.html_report is not None
        assert result.timestamp != ""

        # Test saving
        with tempfile.TemporaryDirectory() as tmpdir:
            saved = analyzer.save_result(result, tmpdir)
            assert os.path.exists(saved["text"])
            assert os.path.exists(saved["json"])
            assert os.path.exists(saved["html"])
            print(f"  Reports saved successfully to {tmpdir}")

        # Test feature summary
        summary = analyzer.get_feature_summary(result.features)
        assert "slant" in summary
        assert "pressure" in summary
        assert "regularity" in summary
        print(f"  Feature summary: {summary}")

        print("  PASSED")
    finally:
        os.unlink(img_path)


def test_compare_samples():
    """Test the multi-sample comparison feature."""
    print("\nTesting Sample Comparison...")
    paths = []
    try:
        # Create two different handwriting styles
        paths.append(create_test_handwriting_image(
            slant=15, pressure=3, size=1.3, spacing=0.8
        ))
        paths.append(create_test_handwriting_image(
            slant=-5, pressure=1, size=0.8, spacing=1.5
        ))

        analyzer = HandwritingAnalyzer()
        results = analyzer.analyze_multiple(paths)
        assert len(results) == 2, "Should have 2 results"

        comparison = analyzer.compare_samples(results)
        assert comparison["sample_count"] == 2
        assert "consistent_features" in comparison
        assert "variable_features" in comparison
        assert "average_big_five" in comparison

        print(f"  Consistent features: {len(comparison['consistent_features'])}")
        print(f"  Variable features: {len(comparison['variable_features'])}")
        for trait, data in comparison["average_big_five"].items():
            stable = "stable" if data["stable"] else "variable"
            print(f"    {trait}: {data['mean']:.0%} ({stable})")
        print("  PASSED")
    finally:
        for p in paths:
            os.unlink(p)


def test_edge_cases():
    """Test edge cases and error handling."""
    print("\nTesting Edge Cases...")
    analyzer = HandwritingAnalyzer()

    # Non-existent file
    try:
        analyzer.analyze("nonexistent_file.png")
        assert False, "Should raise FileNotFoundError"
    except FileNotFoundError:
        print("  FileNotFoundError for missing file: PASSED")

    # Very small image
    small_img = np.ones((20, 20, 3), dtype=np.uint8) * 255
    cv2.putText(small_img, "a", (2, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 0, 0), 1)
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    cv2.imwrite(tmp.name, small_img)
    try:
        result = analyzer.analyze(tmp.name)
        assert result is not None, "Should handle small images"
        print("  Small image handling: PASSED")
    finally:
        os.unlink(tmp.name)

    # Nearly blank image
    blank_img = np.ones((400, 800, 3), dtype=np.uint8) * 255
    # Just a tiny dot
    cv2.circle(blank_img, (400, 200), 2, (0, 0, 0), -1)
    tmp2 = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    cv2.imwrite(tmp2.name, blank_img)
    try:
        result = analyzer.analyze(tmp2.name)
        assert result is not None, "Should handle near-blank images"
        print("  Near-blank image handling: PASSED")
    finally:
        os.unlink(tmp2.name)


if __name__ == "__main__":
    print("=" * 60)
    print("  Handwriting Psychology Analyzer - Test Suite")
    print("=" * 60)
    print()

    tests = [
        test_image_processor,
        test_feature_extractor,
        test_trait_mapper,
        test_report_generator,
        test_full_pipeline,
        test_compare_samples,
        test_edge_cases,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            failed += 1
            print(f"  FAILED: {e}")
            import traceback
            traceback.print_exc()

    print()
    print("=" * 60)
    print(f"  Results: {passed} passed, {failed} failed, {passed + failed} total")
    print("=" * 60)
