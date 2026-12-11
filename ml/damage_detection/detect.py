"""Road damage detector: loads the YOLO weights once and returns detections."""

import io
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from PIL import Image
from ultralytics import YOLO

WEIGHTS_ENV_VARIABLE = "DETECTOR_WEIGHTS"
CLASSES_FILE = Path(__file__).with_name("classes.yaml")
CONFIDENCE_THRESHOLD = 0.175
IMAGE_SIZE_PX = 640


class DetectorConfigError(RuntimeError):
    pass


def _read_weights_path() -> Path:
    raw_path = os.environ.get(WEIGHTS_ENV_VARIABLE)
    if not raw_path:
        raise DetectorConfigError(f"{WEIGHTS_ENV_VARIABLE} is not set")
    weights_path = Path(raw_path)
    if not weights_path.is_file():
        raise DetectorConfigError(f"Weights file not found: {weights_path}")
    return weights_path


def _read_expected_class_names() -> dict[int, str]:
    with CLASSES_FILE.open(encoding="utf-8") as file:
        entries = yaml.safe_load(file)["classes"]
    return {entry["id"]: entry["name"] for entry in entries}


def _verify_class_names(model_class_names: dict[int, str]) -> None:
    expected_class_names = _read_expected_class_names()
    if dict(model_class_names) != expected_class_names:
        raise DetectorConfigError(
            f"Model classes {dict(model_class_names)} do not match "
            f"{CLASSES_FILE.name} {expected_class_names}"
        )


@lru_cache(maxsize=1)
def load_model() -> YOLO:
    model = YOLO(str(_read_weights_path()))
    _verify_class_names(model.names)
    return model


def _decode_image(image_bytes: bytes) -> np.ndarray:
    with Image.open(io.BytesIO(image_bytes)) as image:
        # YOLO expects BGR format when passing numpy arrays
        rgb_image = np.array(image.convert("RGB"))
        return rgb_image[:, :, ::-1].copy()  # Convert RGB to BGR


def _build_detection(
    class_id: float, confidence: float, bbox: list[float], class_names: dict[int, str]
) -> dict[str, Any]:
    return {
        "class_name": class_names[int(class_id)],
        "confidence": float(confidence),
        "bbox": [float(value) for value in bbox],
    }


def detect(image_bytes: bytes) -> list[dict[str, Any]]:
    """Return [{class_name, confidence, bbox}] with bbox in original-image pixels."""
    model = load_model()
    result = model.predict(
        _decode_image(image_bytes),
        conf=CONFIDENCE_THRESHOLD,
        imgsz=IMAGE_SIZE_PX,
        verbose=False,
    )[0]
    boxes = result.boxes
    return [
        _build_detection(class_id, confidence, bbox, model.names)
        for class_id, confidence, bbox in zip(
            boxes.cls.tolist(), boxes.conf.tolist(), boxes.xyxy.tolist()
        )
    ]
def detect_and_plot(image_bytes: bytes) -> tuple[list[dict[str, Any]], bytes]:
    """Returns the detections AND the image bytes with boxes drawn on it."""
    model = load_model()
    
    # 1. Decode the image (YOLO expects BGR)
    img_array = _decode_image(image_bytes)
    
    result = model.predict(
        img_array,
        conf=CONFIDENCE_THRESHOLD,
        imgsz=IMAGE_SIZE_PX,
        verbose=False,
    )[0]
    
    # 2. Get the raw detections
    boxes = result.boxes
    detections = [
        _build_detection(class_id, confidence, bbox, model.names)
        for class_id, confidence, bbox in zip(
            boxes.cls.tolist(), boxes.conf.tolist(), boxes.xyxy.tolist()
        )
    ]
    
    # 3. Get the plotted array (OpenCV BGR format)
    plotted_array = result.plot()
    
    # 4. Convert BGR back to RGB so the dashboard shows normal colors
    import cv2
    plotted_rgb = cv2.cvtColor(plotted_array, cv2.COLOR_BGR2RGB)
    
    # 5. Save as JPEG
    from PIL import Image
    import io
    plotted_pil = Image.fromarray(plotted_rgb)
    buffer = io.BytesIO()
    plotted_pil.save(buffer, format="JPEG", quality=90)
    
    return detections, buffer.getvalue()
    """Returns the normal detections, AND the image bytes with boxes drawn on it."""
    model = load_model()
    result = model.predict(
        _decode_image(image_bytes),
        conf=CONFIDENCE_THRESHOLD,
        imgsz=IMAGE_SIZE_PX,
        verbose=False,
    )[0]
    
    # 1. Get the detections (same as before)
    boxes = result.boxes
    detections = [
        _build_detection(class_id, confidence, bbox, model.names)
        for class_id, confidence, bbox in zip(
            boxes.cls.tolist(), boxes.conf.tolist(), boxes.xyxy.tolist()
        )
    ]
    
    # 2. Get the image with boxes drawn on it
    # Ultralytics has a built-in method for this!
    plotted_array = result.plot() 
    
    # 3. Convert the numpy array back to JPEG bytes
    from PIL import Image
    import io
    plotted_pil = Image.fromarray(plotted_array)
    buffer = io.BytesIO()
    plotted_pil.save(buffer, format="JPEG")
    
    return detections, buffer.getvalue()