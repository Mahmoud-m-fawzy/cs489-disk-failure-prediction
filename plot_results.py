import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    results = data["results"]
    names = ["snapshot_unweighted", "snapshot_weighted", "temporal_unweighted", "temporal_weighted"]
    names_display = ["Snapshot\nunweighted", "Snapshot\nweighted",
                     "Temporal\nunweighted", "Temporal\nweighted"]
    points = [results[name]["operating_points"]["0.001"] for name in names]
    figure, axes = plt.subplots(1, 3, figsize=(12, 4), layout="constrained")
    panels = [
        ([100 * results[name]["average_precision"] for name in names], "Average precision (%)"),
        ([100 * p["test_recall"] for p in points], "Recall (%)"),
        ([100 * p["test_fpr"] for p in points], "False-positive rate (%)"),
    ]
    for axis, (values, label) in zip(axes, panels):
        axis.bar(names_display, values, color=["#3e6680", "#6194ac", "#517956", "#6ca172"])
        axis.set_ylabel(label)
        axis.grid(axis="y", alpha=0.25)
    axes[-1].axhline(0.1, color="#983a38", linestyle="--", label="Validation FPR budget")
    axes[-1].legend(loc="best")
    title = ("Selected Backblaze derivative" if data["mode"] == "derivative"
             else f'Raw Backblaze 2023 · {data["horizon_days"]}-day horizon')
    figure.suptitle(f"{title} | Test metrics, thresholds frozen on validation")
    figure.savefig(path.with_name("comparison.png"), dpi=180)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
