"""Collect device-diagnostics records (harness, driver or on-site benchmark JSON) into one table and a summary JSON, grouped by evidence class."""
import argparse
import json
from pathlib import Path

SCHEMA = "wf-device-diagnostics/1"
BENCHMARK_SCHEMA = "wf-browser-benchmark/1"
MB = 1e6


def load_records(folders: list[Path]) -> list[dict]:
    records = []
    for folder in folders:
        for path in sorted(folder.glob("*.json")):
            document = json.loads(path.read_text())
            steps = document.get("steps", []) if document.get("schema") == BENCHMARK_SCHEMA else [document]
            for index, record in enumerate(steps):
                if record.get("schema") == SCHEMA and is_valid_measurement(record):
                    record["_file"] = path.name if len(steps) == 1 else f"{path.name}#{index + 1}"
                    records.append(record)
    return records


def is_valid_measurement(record: dict) -> bool:
    settings = record.get("settings") or {}
    if "valid" in settings:
        return settings["valid"] is True
    return not (settings.get("failure") or settings.get("cancelled") or settings.get("hidden_while_measuring")) \
        and settings.get("reached_control", True) is not False


def seconds(ms):
    return None if ms is None else round(ms / 1000, 2)


def megabytes(n):
    return None if n is None else round(n / MB, 1)


def graphics_label(record: dict) -> str | None:
    graphics = record["settings"].get("graphics")
    if not graphics:
        return None
    return graphics["setting"] + (" (pinned)" if graphics.get("pinned") else "")


def deployed_revision(build: dict) -> str | None:
    for part in ("play", "first_look", "viewer"):
        revision = (build.get(part) or {}).get("git_revision")
        if revision:
            return revision[:7]
    return None


def row(record: dict) -> dict:
    measured = record["frames"]["measured"] or {}
    drift = record["frames"]["drift"] or {}
    timeline = record["timeline_ms"]
    extra = record.get("extra") or {}
    device = record["device"]
    return {
        "file": record["_file"],
        "class": record["evidence_class"],
        "tool": record["tool"],
        "label": record["label"],
        "experience": record["experience"],
        "cache": record["cache"],
        "touch_probe": record["settings"].get("touch_probe"),
        "viewport": f"{device['viewport_css'][0]}x{device['viewport_css'][1]}@{device['dpr']}",
        "renderer": (device.get("gl") or {}).get("renderer"),
        "engine_running_s": seconds(timeline.get("engine_running")),
        "control_s": seconds(timeline.get("control")),
        "first_dialog_s": record.get("setup_dialog_s"),
        "transfer_before_control_mb": megabytes(record["bytes"]["transfer_before_control"]),
        "frame_p50_ms": measured.get("p50_ms"),
        "frame_p95_ms": measured.get("p95_ms"),
        "fps_mean": measured.get("fps_mean"),
        "window_s": record["frames"]["window_s"],
        "drift_p50": drift.get("p50_ratio"),
        "drift_p95": drift.get("p95_ratio"),
        "wasm_heap_mb": megabytes(record["memory"]["wasm_heap_peak"]),
        "js_heap_mb": megabytes(record["memory"]["js_heap_used_peak"]),
        "pss_total_mb": megabytes(extra.get("pss_total")),
        "scale_3d": record["runtime"].get("scale_3d"),
        "graphics": graphics_label(record),
        "revision": deployed_revision(record["build"]),
        "draw_calls": (record["runtime"].get("first_look") or {}).get("draw_calls"),
        "build": (record["build"].get("play") or {}).get("entry"),
    }


COLUMNS = ["class", "tool", "experience", "cache", "viewport", "control_s", "transfer_before_control_mb", "frame_p50_ms",
           "frame_p95_ms", "drift_p50", "wasm_heap_mb", "js_heap_mb", "pss_total_mb", "scale_3d", "touch_probe", "graphics", "draw_calls", "revision"]


def markdown(rows: list[dict]) -> str:
    lines = ["| " + " | ".join(COLUMNS) + " |", "|" + " --- |" * len(COLUMNS)]
    lines += ["| " + " | ".join("" if r[c] is None else str(r[c]) for c in COLUMNS) + " |" for r in rows]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument("--json", type=Path, help="write the rows here")
    args = parser.parse_args()
    rows = sorted((row(r) for r in load_records(args.folders)), key=lambda r: (r["class"], r["experience"], r["tool"], r["file"]))
    print(markdown(rows))
    if args.json:
        args.json.write_text(json.dumps({"schema": SCHEMA, "rows": rows}, indent=1) + "\n")


if __name__ == "__main__":
    main()
