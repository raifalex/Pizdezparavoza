"""
Image Processing Pipeline for Handwriting Analysis

Uses OpenCV to preprocess handwriting images for feature extraction:
- Grayscale conversion
- Noise reduction
- Adaptive thresholding
- Contour detection
- Line segmentation
- Character isolation
"""

import cv2
import numpy as np
from dataclasses import dataclass, field


@dataclass
class ProcessedImage:
    """Container for processed image data."""
    original: np.ndarray
    grayscale: np.ndarray
    binary: np.ndarray
    denoised: np.ndarray
    contours: list = field(default_factory=list)
    line_segments: list = field(default_factory=list)
    bounding_boxes: list = field(default_factory=list)
    stroke_widths: list = field(default_factory=list)
    height: int = 0
    width: int = 0


class ImageProcessor:
    """Processes handwriting images for graphological feature extraction."""

    def __init__(self, target_width=1200):
        self.target_width = target_width

    def process(self, image_path: str) -> ProcessedImage:
        """Full processing pipeline for a handwriting image."""
        original = cv2.imread(image_path)
        if original is None:
            raise ValueError(f"Cannot read image: {image_path}")

        # Resize for consistent analysis
        original = self._resize(original)
        h, w = original.shape[:2]

        # Core preprocessing
        grayscale = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY)
        denoised = cv2.GaussianBlur(grayscale, (5, 5), 0)
        binary = cv2.adaptiveThreshold(
            denoised, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            blockSize=11,
            C=7
        )

        # Extract structural elements
        contours = self._find_contours(binary)
        bounding_boxes = self._get_bounding_boxes(contours)
        line_segments = self._segment_lines(binary, bounding_boxes)
        stroke_widths = self._estimate_stroke_widths(binary, contours)

        return ProcessedImage(
            original=original,
            grayscale=grayscale,
            binary=binary,
            denoised=denoised,
            contours=contours,
            line_segments=line_segments,
            bounding_boxes=bounding_boxes,
            stroke_widths=stroke_widths,
            height=h,
            width=w,
        )

    def _resize(self, image: np.ndarray) -> np.ndarray:
        """Resize image to target width while preserving aspect ratio."""
        h, w = image.shape[:2]
        if w <= self.target_width:
            return image
        scale = self.target_width / w
        new_h = int(h * scale)
        return cv2.resize(image, (self.target_width, new_h), interpolation=cv2.INTER_AREA)

    def _find_contours(self, binary: np.ndarray) -> list:
        """Find contours of handwriting strokes."""
        contours, _ = cv2.findContours(
            binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        # Filter out noise (very small contours)
        min_area = (binary.shape[0] * binary.shape[1]) * 0.00005
        return [c for c in contours if cv2.contourArea(c) > min_area]

    def _get_bounding_boxes(self, contours: list) -> list:
        """Get bounding rectangles for all contours."""
        boxes = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            boxes.append({"x": x, "y": y, "w": w, "h": h, "contour": contour})
        # Sort left to right
        boxes.sort(key=lambda b: b["x"])
        return boxes

    def _segment_lines(self, binary: np.ndarray, bounding_boxes: list) -> list:
        """Segment text into lines using horizontal projection."""
        h, w = binary.shape
        horizontal_proj = np.sum(binary, axis=1) / 255

        # Find line boundaries via projection profile
        threshold = np.max(horizontal_proj) * 0.05
        in_line = False
        lines = []
        line_start = 0

        for y in range(h):
            if horizontal_proj[y] > threshold and not in_line:
                line_start = y
                in_line = True
            elif horizontal_proj[y] <= threshold and in_line:
                if y - line_start > 5:  # Minimum line height
                    lines.append({
                        "y_start": line_start,
                        "y_end": y,
                        "height": y - line_start,
                        "boxes": []
                    })
                in_line = False

        # Handle last line
        if in_line and h - line_start > 5:
            lines.append({
                "y_start": line_start,
                "y_end": h,
                "height": h - line_start,
                "boxes": []
            })

        # Assign bounding boxes to lines
        for box in bounding_boxes:
            box_center_y = box["y"] + box["h"] // 2
            for line in lines:
                if line["y_start"] <= box_center_y <= line["y_end"]:
                    line["boxes"].append(box)
                    break

        return lines

    def _estimate_stroke_widths(self, binary: np.ndarray, contours: list) -> list:
        """Estimate stroke widths using distance transform."""
        dist_transform = cv2.distanceTransform(binary, cv2.DIST_L2, 5)
        stroke_widths = []

        for contour in contours:
            mask = np.zeros(binary.shape, dtype=np.uint8)
            cv2.drawContours(mask, [contour], -1, 255, -1)
            masked_dist = dist_transform * (mask / 255)
            nonzero = masked_dist[masked_dist > 0]
            if len(nonzero) > 0:
                stroke_widths.append({
                    "mean": float(np.mean(nonzero)),
                    "max": float(np.max(nonzero)),
                    "std": float(np.std(nonzero)),
                })

        return stroke_widths

    def get_pressure_map(self, grayscale: np.ndarray, binary: np.ndarray) -> np.ndarray:
        """Generate a pressure intensity map from grayscale values.

        Darker strokes = more pressure. Returns inverted grayscale masked
        to only handwriting areas.
        """
        # Invert so darker strokes have higher values
        pressure = 255 - grayscale
        # Mask to only handwriting pixels
        mask = (binary > 0).astype(np.uint8)
        return pressure * mask

    def get_skeleton(self, binary: np.ndarray) -> np.ndarray:
        """Skeletonize the binary image to get stroke centerlines."""
        skeleton = np.zeros(binary.shape, dtype=np.uint8)
        element = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
        temp = binary.copy()

        while True:
            eroded = cv2.erode(temp, element)
            dilated = cv2.dilate(eroded, element)
            diff = cv2.subtract(temp, dilated)
            skeleton = cv2.bitwise_or(skeleton, diff)
            temp = eroded.copy()
            if cv2.countNonZero(temp) == 0:
                break

        return skeleton
