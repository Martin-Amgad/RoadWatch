"""Score a trained model on the untouched test split and save per-class results."""
import argparse
import json
from pathlib import Path

import yaml
from ultralytics import YOLO


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", default="runs/baseline_v1/weights/best.pt")
    ap.add_argument("--data", default="data/datasets/full/yolo_clean_v1/data.yaml")
    ap.add_argument("--name", default="test_baseline_v1")
    args = ap.parse_args()

    data_path = Path(args.data).resolve()
    cfg = yaml.safe_load(data_path.read_text(encoding="utf-8"))
    cfg["path"] = data_path.parent.as_posix()  # absolute, so YOLO finds the images
    runs = Path("runs").resolve()
    runs.mkdir(exist_ok=True)
    tmp = runs / f"{args.name}_data.yaml"
    tmp.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    model = YOLO(args.weights)
    m = model.val(data=str(tmp), split="test", imgsz=640, batch=16, device=0,
                  workers=2, project=str(runs), name=args.name)

    result = {
        "weights": args.weights,
        "data": args.data,
        "split": "test",
        "all": dict(zip(["precision", "recall", "mAP50", "mAP50_95"],
                        [round(float(v), 4) for v in m.box.mean_results()])),
        "per_class": {},
    }
    for i, cls in enumerate(m.box.ap_class_index):
        values = [round(float(v), 4) for v in m.box.class_result(i)]
        result["per_class"][m.names[int(cls)]] = dict(
            zip(["precision", "recall", "mAP50", "mAP50_95"], values))

    out = Path(m.save_dir) / "test_metrics.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
