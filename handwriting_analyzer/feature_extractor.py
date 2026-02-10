"""
Graphological Feature Extractor

Extracts measurable handwriting features from processed images:
- Slant angle (degrees from vertical)
- Writing pressure (stroke intensity distribution)
- Letter size (middle zone height statistics)
- Word and line spacing
- Baseline angle (deviation from horizontal)
- Zone proportions (upper/middle/lower)
- Margin analysis (page utilization)
- Connectivity (letter linking patterns)

Based on graphology methodology and computer vision research.
"""

import cv2
import numpy as np
from dataclasses import dataclass
from typing import Optional
from handwriting_analyzer.image_processor import ProcessedImage, ImageProcessor


@dataclass
class HandwritingFeatures:
    """All extracted graphological features from a handwriting sample."""

    # Slant
    slant_angle: float = 0.0          # Degrees from vertical (-90 to 90)
    slant_consistency: float = 0.0    # Std deviation of individual slants
    slant_category: str = "upright"   # left, slightly_left, upright, slightly_right, right, variable

    # Pressure
    pressure_mean: float = 0.0        # Average stroke darkness (0-255)
    pressure_std: float = 0.0         # Pressure variation
    pressure_category: str = "medium" # light, medium, heavy, variable

    # Size
    letter_height_mean: float = 0.0   # Average middle zone height in pixels
    letter_height_std: float = 0.0    # Size variation
    size_category: str = "medium"     # small, medium, large, variable

    # Spacing
    word_spacing_mean: float = 0.0    # Average gap between word groups
    word_spacing_ratio: float = 0.0   # Word spacing / letter height
    letter_spacing_mean: float = 0.0  # Average gap within words
    line_spacing_mean: float = 0.0    # Average vertical gap between lines
    line_spacing_ratio: float = 0.0   # Line spacing / line height
    spacing_category: str = "normal"  # narrow, normal, wide

    # Baseline
    baseline_angle: float = 0.0       # Degrees from horizontal
    baseline_consistency: float = 0.0 # Variation across lines
    baseline_category: str = "straight"  # ascending, descending, straight, wavy

    # Zones
    upper_zone_ratio: float = 0.33    # Proportion of upper zone
    middle_zone_ratio: float = 0.34   # Proportion of middle zone
    lower_zone_ratio: float = 0.33    # Proportion of lower zone
    zone_category: str = "balanced"   # upper_dominant, middle_dominant, lower_dominant, balanced

    # Margins
    left_margin: float = 0.0          # Left margin as ratio of page width
    right_margin: float = 0.0         # Right margin as ratio of page width
    top_margin: float = 0.0           # Top margin as ratio of page height
    bottom_margin: float = 0.0        # Bottom margin as ratio of page height
    margin_category: str = "balanced" # wide, narrow, balanced, irregular

    # Connectivity
    connectivity_ratio: float = 0.0   # Ratio of connected to total strokes
    connectivity_category: str = "mixed"  # disconnected, mixed, connected

    # Stroke characteristics
    stroke_width_mean: float = 0.0
    stroke_width_std: float = 0.0

    # Overall regularity
    regularity_score: float = 0.0     # 0-1, how consistent is the writing


class FeatureExtractor:
    """Extracts graphological features from processed handwriting images."""

    def __init__(self):
        self.image_processor = ImageProcessor()

    def extract(self, processed: ProcessedImage) -> HandwritingFeatures:
        """Extract all graphological features from a processed image."""
        features = HandwritingFeatures()

        self._extract_slant(processed, features)
        self._extract_pressure(processed, features)
        self._extract_size(processed, features)
        self._extract_spacing(processed, features)
        self._extract_baseline(processed, features)
        self._extract_zones(processed, features)
        self._extract_margins(processed, features)
        self._extract_connectivity(processed, features)
        self._extract_stroke_characteristics(processed, features)
        self._compute_regularity(features)

        return features

    def _extract_slant(self, processed: ProcessedImage, features: HandwritingFeatures):
        """Measure slant angle using image moments and contour analysis."""
        angles = []

        for box in processed.bounding_boxes:
            contour = box["contour"]
            if len(contour) < 5:
                continue

            # Fit minimum area rectangle
            rect = cv2.minAreaRect(contour)
            angle = rect[2]
            w, h = rect[1]

            # Normalize angle: we want deviation from vertical
            if w < h:
                angle = angle  # Already relative to vertical
            else:
                angle = angle + 90

            # Constrain to -90 to 90
            if angle > 90:
                angle -= 180
            elif angle < -90:
                angle += 180

            # Only use tall-ish characters (not dots, dashes)
            if h > 0 and w / h < 2.0:
                angles.append(angle)

        if angles:
            features.slant_angle = float(np.median(angles))
            features.slant_consistency = float(np.std(angles))
        else:
            features.slant_angle = 0.0
            features.slant_consistency = 0.0

        # Categorize slant
        angle = features.slant_angle
        consistency = features.slant_consistency

        if consistency > 25:
            features.slant_category = "variable"
        elif angle < -20:
            features.slant_category = "left"
        elif angle < -5:
            features.slant_category = "slightly_left"
        elif angle <= 5:
            features.slant_category = "upright"
        elif angle <= 20:
            features.slant_category = "slightly_right"
        else:
            features.slant_category = "right"

    def _extract_pressure(self, processed: ProcessedImage, features: HandwritingFeatures):
        """Measure writing pressure from grayscale intensity of strokes."""
        pressure_map = self.image_processor.get_pressure_map(
            processed.grayscale, processed.binary
        )
        stroke_pixels = pressure_map[pressure_map > 0]

        if len(stroke_pixels) > 0:
            features.pressure_mean = float(np.mean(stroke_pixels))
            features.pressure_std = float(np.std(stroke_pixels))
        else:
            features.pressure_mean = 0.0
            features.pressure_std = 0.0

        # Categorize pressure
        mean = features.pressure_mean
        std = features.pressure_std
        cv = std / mean if mean > 0 else 0

        if cv > 0.4:
            features.pressure_category = "variable"
        elif mean > 170:
            features.pressure_category = "heavy"
        elif mean > 100:
            features.pressure_category = "medium"
        else:
            features.pressure_category = "light"

    def _extract_size(self, processed: ProcessedImage, features: HandwritingFeatures):
        """Measure letter sizes from bounding box heights."""
        heights = []
        for box in processed.bounding_boxes:
            h = box["h"]
            # Filter out very small (dots/specks) and very tall (ascenders/descenders)
            if 5 < h < processed.height * 0.3:
                heights.append(h)

        if heights:
            # Middle zone approximation: use the mode cluster of heights
            heights = np.array(heights)
            median_h = np.median(heights)
            # Filter to middle zone sized characters (within 1.5x of median)
            middle_zone = heights[(heights > median_h * 0.5) & (heights < median_h * 1.5)]
            if len(middle_zone) > 0:
                features.letter_height_mean = float(np.mean(middle_zone))
                features.letter_height_std = float(np.std(middle_zone))
            else:
                features.letter_height_mean = float(median_h)
                features.letter_height_std = float(np.std(heights))
        else:
            features.letter_height_mean = 0.0
            features.letter_height_std = 0.0

        # Categorize size relative to page
        ratio = features.letter_height_mean / processed.height if processed.height > 0 else 0
        cv = features.letter_height_std / features.letter_height_mean if features.letter_height_mean > 0 else 0

        if cv > 0.4:
            features.size_category = "variable"
        elif ratio > 0.06:
            features.size_category = "large"
        elif ratio > 0.025:
            features.size_category = "medium"
        else:
            features.size_category = "small"

    def _extract_spacing(self, processed: ProcessedImage, features: HandwritingFeatures):
        """Measure word spacing, letter spacing, and line spacing."""
        # Word and letter spacing from horizontal gaps within lines
        word_gaps = []
        letter_gaps = []

        for line in processed.line_segments:
            boxes = sorted(line["boxes"], key=lambda b: b["x"])
            if len(boxes) < 2:
                continue

            gaps = []
            for i in range(len(boxes) - 1):
                gap = boxes[i + 1]["x"] - (boxes[i]["x"] + boxes[i]["w"])
                if gap > 0:
                    gaps.append(gap)

            if gaps:
                median_gap = np.median(gaps)
                # Classify gaps as word vs letter spacing
                for gap in gaps:
                    if gap > median_gap * 1.5:
                        word_gaps.append(gap)
                    else:
                        letter_gaps.append(gap)

        if word_gaps:
            features.word_spacing_mean = float(np.mean(word_gaps))
        if letter_gaps:
            features.letter_spacing_mean = float(np.mean(letter_gaps))
        if features.letter_height_mean > 0:
            features.word_spacing_ratio = features.word_spacing_mean / features.letter_height_mean

        # Line spacing
        line_gaps = []
        lines = processed.line_segments
        for i in range(len(lines) - 1):
            gap = lines[i + 1]["y_start"] - lines[i]["y_end"]
            if gap > 0:
                line_gaps.append(gap)

        if line_gaps:
            features.line_spacing_mean = float(np.mean(line_gaps))
            if lines:
                avg_line_height = np.mean([l["height"] for l in lines])
                features.line_spacing_ratio = features.line_spacing_mean / avg_line_height if avg_line_height > 0 else 0

        # Categorize spacing
        if features.word_spacing_ratio > 2.0:
            features.spacing_category = "wide"
        elif features.word_spacing_ratio < 0.8:
            features.spacing_category = "narrow"
        else:
            features.spacing_category = "normal"

    def _extract_baseline(self, processed: ProcessedImage, features: HandwritingFeatures):
        """Measure baseline angle and consistency across lines."""
        baseline_angles = []

        for line in processed.line_segments:
            boxes = sorted(line["boxes"], key=lambda b: b["x"])
            if len(boxes) < 3:
                continue

            # Get bottom-center points of bounding boxes
            points = []
            for box in boxes:
                cx = box["x"] + box["w"] // 2
                cy = box["y"] + box["h"]
                points.append((cx, cy))

            if len(points) < 2:
                continue

            # Fit a line through the baseline points
            pts = np.array(points, dtype=np.float32)
            line = cv2.fitLine(pts, cv2.DIST_L2, 0, 0.01, 0.01)
            vx = float(line[0][0])
            vy = float(line[1][0])
            angle_rad = np.arctan2(vy, vx)
            angle_deg = np.degrees(angle_rad)
            baseline_angles.append(angle_deg)

        if baseline_angles:
            features.baseline_angle = float(np.mean(baseline_angles))
            features.baseline_consistency = float(np.std(baseline_angles))
        else:
            features.baseline_angle = 0.0
            features.baseline_consistency = 0.0

        # Categorize baseline
        angle = features.baseline_angle
        consistency = features.baseline_consistency

        if consistency > 5:
            features.baseline_category = "wavy"
        elif angle > 3:
            features.baseline_category = "descending"
        elif angle < -3:
            features.baseline_category = "ascending"
        else:
            features.baseline_category = "straight"

    def _extract_zones(self, processed: ProcessedImage, features: HandwritingFeatures):
        """Analyze upper/middle/lower zone proportions.

        Based on Max Pulver's three-zone model:
        - Upper zone: intellectual, abstract thinking
        - Middle zone: daily life, social, ego
        - Lower zone: material, physical, instinctual
        """
        if not processed.line_segments:
            return

        upper_totals = []
        middle_totals = []
        lower_totals = []

        for line in processed.line_segments:
            if not line["boxes"]:
                continue

            heights = [b["h"] for b in line["boxes"]]
            if not heights:
                continue

            median_h = np.median(heights)

            # Characters taller than median contribute to upper zone
            # Characters at median are middle zone
            # Characters extending below baseline contribute to lower zone
            for box in line["boxes"]:
                h = box["h"]
                y_top = box["y"]
                y_bottom = box["y"] + box["h"]
                line_center = (line["y_start"] + line["y_end"]) / 2

                # Approximate zone split
                upper = max(0, line_center - y_top)
                lower = max(0, y_bottom - line_center)
                total = upper + lower if (upper + lower) > 0 else 1

                upper_totals.append(upper / total)
                lower_totals.append(lower / total)

        if upper_totals:
            features.upper_zone_ratio = float(np.mean(upper_totals))
            features.lower_zone_ratio = float(np.mean(lower_totals))
            features.middle_zone_ratio = 1.0 - features.upper_zone_ratio - features.lower_zone_ratio
            features.middle_zone_ratio = max(0, features.middle_zone_ratio)

        # Categorize zones
        ratios = {
            "upper": features.upper_zone_ratio,
            "middle": features.middle_zone_ratio,
            "lower": features.lower_zone_ratio,
        }
        max_zone = max(ratios, key=ratios.get)
        max_val = ratios[max_zone]

        if max_val > 0.45:
            features.zone_category = f"{max_zone}_dominant"
        else:
            features.zone_category = "balanced"

    def _extract_margins(self, processed: ProcessedImage, features: HandwritingFeatures):
        """Analyze page margins and text distribution."""
        if not processed.bounding_boxes:
            return

        all_x_min = min(b["x"] for b in processed.bounding_boxes)
        all_x_max = max(b["x"] + b["w"] for b in processed.bounding_boxes)
        all_y_min = min(b["y"] for b in processed.bounding_boxes)
        all_y_max = max(b["y"] + b["h"] for b in processed.bounding_boxes)

        w = processed.width
        h = processed.height

        if w > 0 and h > 0:
            features.left_margin = all_x_min / w
            features.right_margin = (w - all_x_max) / w
            features.top_margin = all_y_min / h
            features.bottom_margin = (h - all_y_max) / h

        # Categorize margins
        avg_margin = (features.left_margin + features.right_margin +
                      features.top_margin + features.bottom_margin) / 4

        margin_std = np.std([
            features.left_margin, features.right_margin,
            features.top_margin, features.bottom_margin
        ])

        if margin_std > 0.1:
            features.margin_category = "irregular"
        elif avg_margin > 0.15:
            features.margin_category = "wide"
        elif avg_margin < 0.05:
            features.margin_category = "narrow"
        else:
            features.margin_category = "balanced"

    def _extract_connectivity(self, processed: ProcessedImage, features: HandwritingFeatures):
        """Analyze letter connectivity patterns."""
        if not processed.line_segments:
            return

        connected_count = 0
        total_pairs = 0

        for line in processed.line_segments:
            boxes = sorted(line["boxes"], key=lambda b: b["x"])
            for i in range(len(boxes) - 1):
                gap = boxes[i + 1]["x"] - (boxes[i]["x"] + boxes[i]["w"])
                total_pairs += 1
                # Characters with very small or negative gap are connected
                if gap < 2:
                    connected_count += 1

        if total_pairs > 0:
            features.connectivity_ratio = connected_count / total_pairs

        # Categorize connectivity
        if features.connectivity_ratio > 0.6:
            features.connectivity_category = "connected"
        elif features.connectivity_ratio > 0.3:
            features.connectivity_category = "mixed"
        else:
            features.connectivity_category = "disconnected"

    def _extract_stroke_characteristics(self, processed: ProcessedImage, features: HandwritingFeatures):
        """Analyze stroke width patterns."""
        if processed.stroke_widths:
            means = [sw["mean"] for sw in processed.stroke_widths]
            features.stroke_width_mean = float(np.mean(means))
            features.stroke_width_std = float(np.std(means))

    def _compute_regularity(self, features: HandwritingFeatures):
        """Compute overall regularity score from consistency metrics."""
        # Combine multiple consistency measures into a single regularity score
        factors = []

        # Slant consistency (lower std = more regular)
        if features.slant_consistency > 0:
            slant_reg = max(0, 1 - features.slant_consistency / 30)
            factors.append(slant_reg)

        # Pressure consistency
        if features.pressure_mean > 0:
            pressure_cv = features.pressure_std / features.pressure_mean
            pressure_reg = max(0, 1 - pressure_cv)
            factors.append(pressure_reg)

        # Size consistency
        if features.letter_height_mean > 0:
            size_cv = features.letter_height_std / features.letter_height_mean
            size_reg = max(0, 1 - size_cv)
            factors.append(size_reg)

        # Baseline consistency
        if features.baseline_consistency >= 0:
            baseline_reg = max(0, 1 - features.baseline_consistency / 10)
            factors.append(baseline_reg)

        if factors:
            features.regularity_score = float(np.mean(factors))
        else:
            features.regularity_score = 0.5
