"""Preliminary severity estimate using the Stage-2 ConvNeXt model."""

import io
from collections.abc import Mapping, Sequence
from PIL import Image

try:
    from .predict_severity import SeverityPredictor
except ImportError:
    from predict_severity import SeverityPredictor

# Load the model once when the server starts.
# This will look for: ml/severity/runs/severity_convnext_tiny_v2/best_severity_model.pt
_predictor = None

def _get_predictor():
    global _predictor
    if _predictor is None:
        _predictor = SeverityPredictor()
    return _predictor

def severity(
    image_bytes: bytes,
    detections: Sequence[Mapping],
    image_width: int,
    image_height: int,
) -> dict:
    """Return {"label", "score"} for the highest severity detection."""
    
    if image_width <= 0 or image_height <= 0:
        raise ValueError("Image width and height must be positive")
        
    if not detections:
        return {"label": "None", "score": 0.0}

    # Convert raw bytes to a PIL Image for the model
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    
    predictor = _get_predictor()
    
    # Run Stage-2 inference on all detections
    enriched = predictor.predict_detections(image, list(detections))
    
    # The backend expects ONE label for the whole report.
    # We take the most severe prediction among all detections.
    severity_map = {"low": 0, "medium": 1, "high": 2}
    reverse_map = {0: "Low", 1: "Medium", 2: "High"}
    
    worst_detection = max(enriched, key=lambda d: severity_map[d["severity"]])
    worst_score = worst_detection["severity_confidence"]
    worst_label = reverse_map[severity_map[worst_detection["severity"]]]

    return {
        "label": worst_label,
        "score": float(worst_score),
    }