# Machine Learning

This directory contains RoadWatch's ML components, dataset workflows, and
experiments. Datasets and VLM pre-labeling artifacts live under `data/`; model
training and evaluation runs live under `runs/`, and benchmark outputs remain
under `roadwatch_vlm_benchmark/results/`. Do not commit raw datasets or model
weights.

## Structure

```text
ml/
├── clustering/             # Geographic duplicate-candidate clustering
├── damage_detection/        # Road-damage detection and training data
├── dataset_tools/           # Dataset conversion, preparation, and splitting CLIs
├── data/                    # Local datasets, manifests, and workflow outputs
├── docs/                    # ML workflow guides
├── roadwatch_vlm_benchmark/ # Standalone VLM severity evaluation pipeline
├── runs/                    # Local model checkpoints and run outputs
│   └── archive/             # Retained outputs from older runs
├── severity/                # Severity rules and classifier training
├── tests/                   # ML-focused tests
└── vlm/                     # VLM pre-labeling tools and severity service
```

Run commands from the repository root so their existing `ml/data/...` paths
resolve as intended. For example:

```powershell
python ml/vlm/prelabel_dataset.py --input ml/data/shards/manifest_shard_1_of_3.csv --output-dir ml/data/shard_1_out --concurrency 1
```

See [docs/VLM Pre-Labeling Sprint Guide.md](docs/VLM%20Pre-Labeling%20Sprint%20Guide.md)
for the shard workflow and [roadwatch_vlm_benchmark/README.md](roadwatch_vlm_benchmark/README.md)
for benchmark setup and execution.
