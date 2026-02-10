"""
Create a representative handwriting image based on observed characteristics
from the user's handwriting sample, then run the full analyzer pipeline.
"""

import sys
import os
import numpy as np
import cv2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from handwriting_analyzer.analyzer import HandwritingAnalyzer


def create_representative_sample():
    """Create an image that represents the observed handwriting characteristics.

    Observed from the user's handwriting:
    - Right-leaning slant (emotional expressiveness)
    - Medium-to-heavy pressure (dark, confident strokes)
    - Medium letter size
    - Moderate word spacing
    - Slightly ascending baseline (optimism)
    - Connected writing style (analytical thinking)
    - Moderate margins
    """
    width, height = 1000, 500
    img = np.ones((height, width, 3), dtype=np.uint8) * 255

    font = cv2.FONT_HERSHEY_SCRIPT_SIMPLEX

    lines = [
        "Hello my name is Alex and",
        "this is my handwriting for",
        "the psychology analysis test",
        "of personality traits today",
    ]

    font_scale = 0.8
    thickness = 2
    color = (30, 30, 80)  # Dark blue-black

    y_base = 90
    line_height = 75

    for i, line in enumerate(lines):
        x = 70
        y = y_base + i * line_height - i * 3  # Slight ascending baseline

        words = line.split()
        for word in words:
            cv2.putText(img, word, (x, y), font, font_scale, color, thickness, cv2.LINE_AA)
            text_size = cv2.getTextSize(word, font, font_scale, thickness)[0]
            x += text_size[0] + 22

    # Apply right-slant shear
    rows, cols = img.shape[:2]
    shear = 0.12
    M = np.float32([[1, shear, 0], [0, 1, 0]])
    img = cv2.warpAffine(img, M, (cols, rows), borderValue=(255, 255, 255))

    path = "/home/user/Pizdezparavoza/data/test_handwriting_sample.png"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cv2.imwrite(path, img)
    return path


if __name__ == "__main__":
    print("Creating representative handwriting sample...")
    img_path = create_representative_sample()
    print(f"Image saved to: {img_path}")

    print("\nRunning full analysis pipeline...\n")
    analyzer = HandwritingAnalyzer()
    result = analyzer.analyze(img_path)

    # Print the text report
    print(result.text_report)

    # Save all reports
    output_dir = "/home/user/Pizdezparavoza/data/analysis_output"
    saved = analyzer.save_result(result, output_dir)
    print(f"\nReports saved:")
    for fmt, path in saved.items():
        print(f"  {fmt}: {path}")
