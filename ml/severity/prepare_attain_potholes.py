from pathlib import Path
import csv
import xml.etree.ElementTree as ET

# --------------------------------------------------
# Paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = (
    PROJECT_ROOT
    / "data"
    / "datasets"
    / "raw"
    / "Attain"
    / "Attain_SMP_WS_V2.0"
)

IMAGES_DIR = DATASET_DIR / "Images"
LABELS_DIR = DATASET_DIR / "Labels"

OUTPUT_DIR = PROJECT_ROOT / "ml" / "severity" / "data"
OUTPUT_PATH = OUTPUT_DIR / "attain_potholes.csv"

# --------------------------------------------------
# Initial source-label mapping (superseded in v2 by VLM + human QA)
# --------------------------------------------------

ATTAIN_POTHOLE_MAPPING = {
    "Pothole - Low": "low",
    "Pothole - High": "medium",
}

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# Index images
# --------------------------------------------------

image_lookup = {
    image.name: image
    for image in IMAGES_DIR.rglob("*")
    if image.is_file()
}

rows = []

counts = {
    "low": 0,
    "medium": 0,
    "high": 0,
}

missing_images = 0
invalid_boxes = 0
invalid_box_details = []
clipped_boxes = 0

# --------------------------------------------------
# Process XML annotations
# --------------------------------------------------

for xml_path in LABELS_DIR.rglob("*.xml"):
    try:
        root = ET.parse(xml_path).getroot()
    except ET.ParseError:
        print(f"Invalid XML: {xml_path.name}")
        continue

    filename = root.findtext("filename")
    if not filename:
        continue

    image_path = image_lookup.get(Path(filename).name)
    if image_path is None:
        print(f"Missing image: {filename}")
        missing_images += 1
        continue

    size = root.find("size")
    if size is None:
        continue

    image_width = int(size.findtext("width"))
    image_height = int(size.findtext("height"))

    for obj in root.findall("object"):
        source_label = obj.findtext("name")

        # Only process potholes
        if source_label not in ATTAIN_POTHOLE_MAPPING:
            continue

        roadwatch_severity = ATTAIN_POTHOLE_MAPPING[source_label]

        box = obj.find("bndbox")
        if box is None:
            continue

        try:
            xmin = int(float(box.findtext("xmin")))
            ymin = int(float(box.findtext("ymin")))
            xmax = int(float(box.findtext("xmax")))
            ymax = int(float(box.findtext("ymax")))
        except (TypeError, ValueError):
            invalid_boxes += 1
            continue

        # Clip bounding box coordinates to image boundaries
        original_box = (xmin, ymin, xmax, ymax)

        xmin = max(0, min(xmin, image_width))
        ymin = max(0, min(ymin, image_height))
        xmax = max(0, min(xmax, image_width))
        ymax = max(0, min(ymax, image_height))

        # Reject only boxes that are still invalid after clipping
        if xmax <= xmin or ymax <= ymin:
            invalid_boxes += 1
            continue

        # Track boxes that required correction
        if original_box != (xmin, ymin, xmax, ymax):
            clipped_boxes += 1

        rows.append({
            "image_path": image_path.relative_to(PROJECT_ROOT).as_posix(),
            "category": "pothole",
            "severity": roadwatch_severity,
            "source_label": source_label,
            "xmin": xmin,
            "ymin": ymin,
            "xmax": xmax,
            "ymax": ymax,
            "image_width": image_width,
            "image_height": image_height,
        })

        counts[roadwatch_severity] += 1

# --------------------------------------------------
# Save CSV
# --------------------------------------------------

fieldnames = [
    "image_path",
    "category",
    "severity",
    "source_label",
    "xmin",
    "ymin",
    "xmax",
    "ymax",
    "image_width",
    "image_height",
]

with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

# --------------------------------------------------
# Summary
# --------------------------------------------------from pathlib import Path
import csv
import xml.etree.ElementTree as ET

# --------------------------------------------------
# Paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = (
    PROJECT_ROOT
    / "data"
    / "datasets"
    / "raw"
    / "Attain"
    / "Attain_SMP_WS_V2.0"
)

IMAGES_DIR = DATASET_DIR / "Images"
LABELS_DIR = DATASET_DIR / "Labels"

OUTPUT_DIR = PROJECT_ROOT / "ml" / "severity" / "data"
OUTPUT_PATH = OUTPUT_DIR / "attain_potholes.csv"

# --------------------------------------------------
# Initial source-label mapping (superseded in v2 by VLM + human QA)
# --------------------------------------------------

ATTAIN_POTHOLE_MAPPING = {
    "Pothole - Low": "low",
    "Pothole - High": "medium",
}

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# Index images
# --------------------------------------------------

image_lookup = {
    image.name: image
    for image in IMAGES_DIR.rglob("*")
    if image.is_file()
}

rows = []

counts = {
    "low": 0,
    "medium": 0,
    "high": 0,
}

missing_images = 0
invalid_boxes = 0
invalid_box_details = []
clipped_boxes = 0

# --------------------------------------------------
# Process XML annotations
# --------------------------------------------------

for xml_path in LABELS_DIR.rglob("*.xml"):
    try:
        root = ET.parse(xml_path).getroot()
    except ET.ParseError:
        print(f"Invalid XML: {xml_path.name}")
        continue

    filename = root.findtext("filename")
    if not filename:
        continue

    image_path = image_lookup.get(Path(filename).name)
    if image_path is None:
        print(f"Missing image: {filename}")
        missing_images += 1
        continue

    size = root.find("size")
    if size is None:
        continue

    image_width = int(size.findtext("width"))
    image_height = int(size.findtext("height"))

    for obj in root.findall("object"):
        source_label = obj.findtext("name")

        # Only process potholes
        if source_label not in ATTAIN_POTHOLE_MAPPING:
            continue

        roadwatch_severity = ATTAIN_POTHOLE_MAPPING[source_label]

        box = obj.find("bndbox")
        if box is None:
            continue

        try:
            xmin = int(float(box.findtext("xmin")))
            ymin = int(float(box.findtext("ymin")))
            xmax = int(float(box.findtext("xmax")))
            ymax = int(float(box.findtext("ymax")))
        except (TypeError, ValueError):
            invalid_boxes += 1
            continue

        # Clip bounding box coordinates to image boundaries
        original_box = (xmin, ymin, xmax, ymax)

        xmin = max(0, min(xmin, image_width))
        ymin = max(0, min(ymin, image_height))
        xmax = max(0, min(xmax, image_width))
        ymax = max(0, min(ymax, image_height))

        # Reject only boxes that are still invalid after clipping
        if xmax <= xmin or ymax <= ymin:
            invalid_boxes += 1
            continue

        # Track boxes that required correction
        if original_box != (xmin, ymin, xmax, ymax):
            clipped_boxes += 1

        rows.append({
            "image_path": image_path.relative_to(PROJECT_ROOT).as_posix(),
            "category": "pothole",
            "severity": roadwatch_severity,
            "source_label": source_label,
            "xmin": xmin,
            "ymin": ymin,
            "xmax": xmax,
            "ymax": ymax,
            "image_width": image_width,
            "image_height": image_height,
        })

        counts[roadwatch_severity] += 1

# --------------------------------------------------
# Save CSV
# --------------------------------------------------

fieldnames = [
    "image_path",
    "category",
    "severity",
    "source_label",
    "xmin",
    "ymin",
    "xmax",
    "ymax",
    "image_width",
    "image_height",
]

with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

# --------------------------------------------------
# Summary
# --------------------------------------------------

print("\n========== CONVERSION SUMMARY ==========")
print(f"Total annotations: {len(rows)}")
print(f"RoadWatch Low:     {counts['low']}")
print(f"RoadWatch Medium:  {counts['medium']}")
print(f"RoadWatch High:    {counts['high']}")
print(f"Missing images:    {missing_images}")
print(f"Invalid boxes:     {invalid_boxes}")
print(f"Clipped boxes:     {clipped_boxes}")
print(f"\nOutput: {OUTPUT_PATH}")

if invalid_box_details:
    print("\n========== INVALID BOX DETAILS ==========")
    for item in invalid_box_details:
        print(item)

print("\n========== CONVERSION SUMMARY ==========")
print(f"Total annotations: {len(rows)}")
print(f"RoadWatch Low:     {counts['low']}")
print(f"RoadWatch Medium:  {counts['medium']}")
print(f"RoadWatch High:    {counts['high']}")
print(f"Missing images:    {missing_images}")
print(f"Invalid boxes:     {invalid_boxes}")
print(f"Clipped boxes:     {clipped_boxes}")
print(f"\nOutput: {OUTPUT_PATH}")

if invalid_box_details:
    print("\n========== INVALID BOX DETAILS ==========")
    for item in invalid_box_details:
        print(item)