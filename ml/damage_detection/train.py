from pathlib import Path
import yaml
from ultralytics import YOLO

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]  # main repo folder


def main():
    cfg = yaml.safe_load((HERE / "train_config.yaml").read_text())
    model = YOLO(cfg.pop("model"))

    # Copy Person A's data.yaml with the full path filled in (original untouched)
    data_yaml = REPO / cfg.pop("data")
    data = yaml.safe_load(data_yaml.read_text())
    data["path"] = str(data_yaml.parent.resolve())
    resolved = REPO / "runs" / "resolved_data.yaml"
    resolved.parent.mkdir(exist_ok=True)
    resolved.write_text(yaml.safe_dump(data))

    cfg["project"] = str(REPO / cfg["project"])
    model.train(data=str(resolved), **cfg)


if __name__ == "__main__":  # required on Windows
    main()