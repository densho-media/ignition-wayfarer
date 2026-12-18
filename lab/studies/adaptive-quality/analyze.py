"""Compare the before (main) and after (#124 branch) browser records and the fixtures, and write the evidence summary.

python3 lab/studies/adaptive-quality/analyze.py [--results lab/studies/adaptive-quality/results] [--out <evidence json, default references/evidence/gfx_adaptive_quality_124.json>]
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITES = ("main", "branch")


def route_rows(folder: Path) -> list[dict]:
    rows = []
    for path in sorted(folder.glob("*.json")):
        r = json.loads(path.read_text())
        if r.get("schema") != "wf-device-diagnostics/1":
            continue
        measured = r["frames"]["measured"] or {}
        rows.append({
            "file": path.name,
            "experience": r["experience"],
            "profile": "desktop" if "desktop" in path.name else "phone",
            "cache": r["cache"],
            "class": r["evidence_class"],
            "control_s": round(r["timeline_ms"]["control"] / 1000, 1) if r["timeline_ms"].get("control") else None,
            "bytes_before_control_mb": round(r["bytes"]["transfer_before_control"] / 1e6, 2),
            "p50_ms": measured.get("p50_ms"),
            "p95_ms": measured.get("p95_ms"),
            "p99_ms": measured.get("p99_ms"),
            "wasm_heap_peak_mb": round(r["memory"]["wasm_heap_peak"] / 1e6, 1) if r["memory"].get("wasm_heap_peak") else None,
            "pss_mb": round((r.get("extra") or {}).get("pss_total", 0) / 1e6) or None,
        })
    return rows


def transitions(folder: Path) -> dict:
    path = folder / "transitions.json"
    if not path.exists():
        return {}
    t = json.loads(path.read_text())
    legs = t["legs"]
    return {
        "legs": [{k: leg.get(k) for k in ("leg", "switch_s", "p50_ms", "p95_ms", "pss_mb", "scale_3d")} | {"rung": (leg.get("quality") or {}).get("rung")} for leg in legs],
        "outside_switch_s": [leg["switch_s"] for leg in legs if leg["leg"].startswith("outside")],
        "inside_switch_s": [leg["switch_s"] for leg in legs if leg["leg"].startswith("inside")],
        "pss_first_last_mb": [legs[0]["pss_mb"], legs[-1]["pss_mb"]],
        "scale_changes": sum(1 for a, b in zip(legs, legs[1:]) if a.get("scale_3d") != b.get("scale_3d")),
        "errors": t.get("errors", []),
        "steps": t.get("log"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=HERE / "results")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    out = {"task": "#124 adaptive graphics quality", "class_note": "browser numbers EMU+SW (Chromium SwiftShader, 4 cores): relative only; fixtures are MODEL"}
    for site in SITES:
        base = a.results / site
        out[site] = {"routes": route_rows(base / "routes") + route_rows(base / "desktop"), "transitions": transitions(base / "transitions"),
                     "transitions_repeat": transitions(base / "transitions_repeat")}
    fixture = a.results / "fixture.json"
    if fixture.exists():
        f = json.loads(fixture.read_text())
        out["fixture"] = {name: {"new_steps": d["new_rule"]["steps"], "old_steps": d["old_rule"]["steps"], "new_scale": d["new_rule"]["final_scale"],
                                 "new_lod_px": d["new_rule"]["final_lod_px"], "old_scale": d["old_rule"]["final_scale"],
                                 "new_p95_ms": d["new_rule"]["last_300s_p95_ms"], "old_p95_ms": d["old_rule"]["last_300s_p95_ms"]}
                          for name, d in f["devices"].items()}
    stills = a.results / "stills_compare.json"
    if stills.exists():
        out["stills_main_vs_branch"] = json.loads(stills.read_text())
    settings = a.results / "settings.json"
    if settings.exists():
        out["settings"] = [json.loads(l) for l in settings.read_text().splitlines() if l.strip()]
    text = json.dumps(out, indent=2)
    (a.out or HERE.parents[2] / "references/evidence/gfx_adaptive_quality_124.json").write_text(text + "\n")
    for site in SITES:
        print(f"== {site}")
        for r in out[site]["routes"]:
            print(f"  {r['experience']:9} {r['profile']:7} {str(r['cache']):5} control {r['control_s']} s  bytes {r['bytes_before_control_mb']}  "
                  f"p50 {r['p50_ms']} p95 {r['p95_ms']}  wasm {r['wasm_heap_peak_mb']} MB  pss {r['pss_mb']} MB")
        for t in (out[site]["transitions"], out[site]["transitions_repeat"]):
            if t:
                print(f"  transitions: out {t['outside_switch_s']} in {t['inside_switch_s']} pss {t['pss_first_last_mb']} scale changes {t['scale_changes']} errors {len(t['errors'])}")


if __name__ == "__main__":
    main()
