import sys
from collections import Counter
from pathlib import Path

root = Path(sys.argv[1])
NAMES = ["longitudinal_crack", "transverse_crack", "alligator_crack", "pothole",
         "trash_pile", "drainage_issues", "damaged_infrastructure"]


def dirs(split):
    a = (root / "images" / split, root / "labels" / split)
    b = (root / split / "images", root / split / "labels")
    return a if a[0].exists() else b


for split in ("train", "val", "test"):
    img_dir, lbl_dir = dirs(split)
    if not img_dir.exists():
        print(f"\n[{split}] not found, skipping")
        continue

    images = {p.stem for p in img_dir.iterdir() if p.is_file()}
    labels = {p.stem for p in lbl_dir.glob("*.txt")}
    counts, problems, empty = Counter(), [], 0

    for txt in lbl_dir.glob("*.txt"):
        lines = txt.read_text().strip().splitlines()
        if not lines:
            empty += 1
        for i, line in enumerate(lines, 1):
            parts = line.split()
            try:
                cls = int(parts[0])
                x, y, w, h = map(float, parts[1:5])
                if len(parts) != 5 or not (0 <= cls < len(NAMES)) \
                        or not all(0 <= v <= 1 for v in (x, y, w, h)) or w <= 0 or h <= 0:
                    problems.append(f"{txt.name}:{i} -> {line}")
                else:
                    counts[cls] += 1
            except (ValueError, IndexError):
                problems.append(f"{txt.name}:{i} -> {line}")

    print(f"\n[{split}] images={len(images)} labels={len(labels)} "
          f"images_without_label={len(images - labels)} "
          f"labels_without_image={len(labels - images)} empty_label_files={empty}")
    for c, n in sorted(counts.items()):
        print(f"   {c} {NAMES[c]:<24} {n}")
    print(f"  bad lines: {len(problems)}")
    for p in problems[:5]:
        print("   ", p)