"""Pair two bench.mjs output folders: workload ratios, pick agreement and picture difference per view."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

VISIBLE_STEP = 8


def picture(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def compare(before: Path, after: Path) -> dict:
    a, b = (json.loads((folder / "bench.json").read_text()) for folder in (before, after))
    assert a["glb"] == b["glb"] and a["viewport"] == b["viewport"], "the runs show different models or sizes"
    workloads = {name: {key: [a["workloads"][name][key], b["workloads"][name][key]] for key in a["workloads"][name]} for name in a["workloads"]}
    picks = {name: {"rays": len(p["ids"]), "hits": sum(x is not None for x in p["ids"]),
                    "different": sum(x != y for x, y in zip(p["ids"], b["picks"][name]["ids"], strict=True)),
                    "pick_ms_p50": [p["pick_ms_p50"], b["picks"][name]["pick_ms_p50"]]} for name, p in a["picks"].items()}
    pictures = {}
    for path in sorted(before.glob("*.png")):
        difference = np.abs(picture(path) - picture(after / path.name)).max(axis=2)
        pictures[path.stem] = {"mean_level": round(float(difference.mean()), 4), "max_level": int(difference.max()),
                               "visible_share": round(float((difference > VISIBLE_STEP).mean()), 6)}
    return {"viewport": a["viewport"], "cpu_slowdown": a["cpu_slowdown"], "renderer": a["renderer"], "glb": a["glb"],
            "ready_ms": [a["ready_ms"], b["ready_ms"]], "selection_ms": [a["selection_ms"], b["selection_ms"]],
            "workloads": workloads, "picks": picks, "pictures": pictures,
            "memory": {k: [a["memory"][k], b["memory"][k]] for k in a["memory"]}, "page_errors": [a["page_errors"], b["page_errors"]]}


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]), Path(sys.argv[2])), indent=1))
