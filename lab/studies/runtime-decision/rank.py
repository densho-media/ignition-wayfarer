"""Combine the #85, #115, #116 and #118 results and the live Pages headers into the #120 decision record."""

import argparse
import json
from pathlib import Path

STUDY = Path(__file__).resolve().parent
STUDIES = STUDY.parent

THRESHOLDS_85 = {
    "interior_frame_p50_ms": {"keep": 33, "godot_work": 50},
    "interior_frame_p95_ms": {"keep": 50},
    "cold_gzip_before_control_mb": {"keep": 25, "godot_work": 50},
    "tab_pss_mb": {"keep": 600, "godot_work": 1000},
}

MB = 1e6


def load(relative_path):
    return json.loads((STUDIES / relative_path).read_text())


def band(value, limits):
    if value <= limits["keep"]:
        return "keep Godot as is"
    if value <= limits.get("godot_work", float("inf")):
        return "Godot-side work first"
    return "above the Godot-side band"


def transfer_s(gzip_bytes, link):
    return gzip_bytes * 8 / (link["mbit_s"] * MB)


def live_compression_check(live, delivery):
    measured_by_kind = {
        "wasm": delivery["payload"]["production"]["engine.wasm"]["gzip"],
        "pck": delivery["payload"]["production"]["walk.pck"]["gzip"],
    }
    rows = []
    for row in live["rows"]:
        kind = row["path"].rsplit(".", 1)[-1]
        if row["path"].startswith("play/") and kind in measured_by_kind:
            rows.append({
                "path": row["path"],
                "content_encoding": row["content_encoding"],
                "live_wire_mb": round(row["wire_bytes"] / MB, 2),
                "study_gzip6_mb": round(measured_by_kind[kind] / MB, 2),
                "live_over_study": round(row["wire_bytes"] / measured_by_kind[kind], 4),
            })
    return rows


def current_position(parity, diagnostics, delivery):
    godot_route = parity["groups"]["godot-phone-cpu1"]
    phone_rows = [r for r in diagnostics["rows"] if r["viewport"].startswith("844x390")]
    pss_phone_mb = sorted(r["pss_total_mb"] for r in phone_rows)
    production_gzip_mb = delivery["first_control_bytes"]["production, any path"]["gzip"] / MB
    split_interior_gzip_mb = delivery["first_control_bytes"]["split, interior"]["gzip"] / MB
    split = delivery["payload"]["split"]
    no_lod_ship_mb = delivery["ship_variants"]["nolods"]["ship_pack"]["gzip"] / MB
    lod_saving_mb = split["ship.pck"]["gzip"] / MB - no_lod_ship_mb
    interior_without_ship_mb = sum(split[name]["gzip"] for name in ("engine.wasm", "engine.js", "core.pck", "interior.pck")) / MB
    return {
        "class": "frames and PSS EMU+SW (relative only; band shown for orientation, not a device verdict); bytes MEASURED",
        "interior_frame_p50_ms": {"value": godot_route["frames_route"]["p50_ms"], "band": "PENDING (HW)"},
        "interior_frame_p95_ms": {"value": godot_route["frames_route"]["p95_ms"], "band": "PENDING (HW)"},
        "cold_gzip_before_control_mb": {
            "production": round(production_gzip_mb, 1),
            "split_interior": round(split_interior_gzip_mb, 1),
            "split_interior_without_lods": round(split_interior_gzip_mb - lod_saving_mb, 1),
            "band_production": band(production_gzip_mb, THRESHOLDS_85["cold_gzip_before_control_mb"]),
            "band_split": band(split_interior_gzip_mb, THRESHOLDS_85["cold_gzip_before_control_mb"]),
            "band_split_without_lods": band(split_interior_gzip_mb - lod_saving_mb, THRESHOLDS_85["cold_gzip_before_control_mb"]),
            "interior_without_ship": round(interior_without_ship_mb, 1),
            "ship_budget_for_keep_band": round(THRESHOLDS_85["cold_gzip_before_control_mb"]["keep"] - interior_without_ship_mb, 1),
            "ship_smallest_in_godot_measured": round(no_lod_ship_mb, 1),
        },
        "tab_pss_mb": {
            "phone_profile_range": [round(pss_phone_mb[0]), round(pss_phone_mb[-1])],
            "band": "PENDING (HW); SW range " + band(pss_phone_mb[-1], THRESHOLDS_85["tab_pss_mb"]),
            "records": len(phone_rows),
        },
    }


def options(parity, delivery, mobile):
    link = parity["link_profiles"]["typical_4g"]
    first = delivery["first_control_bytes"]
    production_gzip = first["production, any path"]["gzip"]
    eva_pack_gzip = delivery["payload"]["split"]["eva.pck"]["gzip"]
    ship_pack_gzip = delivery["payload"]["split"]["ship.pck"]["gzip"]
    no_lod_ship_gzip = delivery["ship_variants"]["nolods"]["ship_pack"]["gzip"]
    raw_glb_gzip = mobile["payload_bytes"]["proto_docked-raw.glb"]["gzip"]
    code_fix = delivery["code_fix_redownload"]
    three_slice_gzip = parity["groups"]["three-phone-cpu1"]["bytes_gzip"]

    def saving(bytes_saved, evidence):
        return {"gzip_mb": round(bytes_saved / MB, 1), "typical_4g_s": round(transfer_s(bytes_saved, link), 1), "class": evidence}

    return [
        {"id": "D1", "name": "Production pack split (C1 design: core, ship, interior, eva packs, content-hashed)",
         "kind": "delivery", "engine": "same", "effort": "M", "reversible": True,
         "first_visit_interior": saving(production_gzip - first["split, interior"]["gzip"], "MEASURED bytes, ESTIMATE time"),
         "first_visit_exterior": saving(production_gzip - first["split, exterior"]["gzip"], "MEASURED bytes, ESTIMATE time"),
         "returning_after_code_fix": saving(code_fix["production"]["gzip"] - code_fix["split"]["gzip"], "MEASURED bytes, ESTIMATE time"),
         "cost": {"first_outside_wait_typical_4g_s": round(transfer_s(eva_pack_gzip, link), 1),
                  "memory": "no change (EMU+SW)"},
         "gate": "#85 D2 packaging approval (owner); #122 stops before adoption without it"},
        {"id": "D2", "name": "Prefetch the other perspective's pack once the first one has control",
         "kind": "delivery", "engine": "same", "effort": "S (after D1)", "reversible": True,
         "first_switch": saving(eva_pack_gzip, "MEASURED bytes, ESTIMATE time"),
         "cost": {"walk_only_visitor_extra_gzip_mb": round(eva_pack_gzip / MB, 1)},
         "gate": "visitor-flow choice of #85 D2; off by default until owner chooses"},
        {"id": "D3", "name": "Ship scene imported without LOD chains",
         "kind": "delivery+memory", "engine": "same", "effort": "S", "reversible": True,
         "first_visit_any": saving(ship_pack_gzip - no_lod_ship_gzip, "MEASURED bytes, ESTIMATE time"),
         "cost": {"frames": "UNKNOWN: distant views lose LODs (exterior orbit); vertex order differs on 1,942 meshes"},
         "gate": "HW frame times with and without LODs on the reference phone (H4)"},
        {"id": "D4", "name": "Load the ship GLB at run time (GLTFDocument) instead of the imported scene",
         "kind": "delivery", "engine": "same", "effort": "L", "reversible": True,
         "first_visit_any_upper_bound": saving(ship_pack_gzip - raw_glb_gzip, "MEASURED bytes (raw GLB gzip), UNMEASURED in Godot"),
         "cost": {"frames": "UNKNOWN", "start": "run-time import on the phone CPU UNMEASURED; no import-time LODs; IDs and materials to re-verify"},
         "gate": "a lab measurement first; not a #122 candidate"},
        {"id": "D5", "name": "Size-optimised engine template (unused modules off)",
         "kind": "delivery", "engine": "same", "effort": "L", "reversible": True,
         "first_visit_any": {"gzip_mb": None, "class": "SOURCE: Godot docs call module savings very low to moderate; wasm is 10.1 MB gzip"},
         "cost": {"maintenance": "own template build per Godot release; CI workflow change (excluded from #122)"},
         "gate": "separate goal; needs a workflow change"},
        {"id": "D6", "name": "Brotli or precompressed files on Pages",
         "kind": "delivery", "engine": "same", "effort": "-", "reversible": True,
         "first_visit_any": {"gzip_mb": 0, "class": "DEPLOY: Pages answered gzip to Accept-Encoding gzip, br"},
         "gate": "rejected: not offered by the host"},
        {"id": "E1", "name": "three.js first view before the Godot start (#85 D3)",
         "kind": "engine/visitor flow", "engine": "second runtime for the first view", "effort": "M-L", "reversible": True,
         "first_view": saving(production_gzip - three_slice_gzip, "MEASURED bytes of a one-route slice, ESTIMATE time"),
         "cost": {"maintenance": "a second runtime of the walk to keep in step; Godot still downloads for the full experience"},
         "gate": "owner decision #85 D3; escalate separately, not adopted"},
        {"id": "E2", "name": "Engine migration to three.js",
         "kind": "engine", "engine": "switch", "effort": "XL (several months, ESTIMATE)", "reversible": False,
         "frames": {"route_p50_ms": [parity["groups"]["godot-phone-cpu1"]["frames_route"]["p50_ms"],
                                     parity["groups"]["three-phone-cpu1"]["frames_route"]["p50_ms"]],
                    "class": "SW+EMU; parity gaps listed in #115"},
         "gate": "not proposed; only on HW numbers past the #85 section 8 thresholds, as a separate owner decision"},
        {"id": "E3", "name": "WebGPU or a threaded Godot web build",
         "kind": "engine", "engine": "same engine, other target", "effort": "-", "reversible": True,
         "gate": "rejected for now: no official Godot WebGPU export; threads need COOP/COEP headers Pages cannot send"},
        {"id": "Q1", "name": "Adaptive quality with hysteresis (render scale, lamp count, frame cap) for #124",
         "kind": "adaptive quality", "engine": "same", "effort": "M", "reversible": True,
         "benefit": {"class": "UNKNOWN until HW: SW frames cannot rank quality levers"},
         "gate": "after #122; HW records from #118 PROCEDURE.md"},
        {"id": "M1", "name": "Memory: free page-side pack buffers after mount, measure MEMFS share",
         "kind": "memory", "engine": "same", "effort": "S", "reversible": True,
         "benefit": {"class": "UNMEASURED: the split showed no PSS change; the share held by MEMFS copies is not isolated"},
         "gate": "measure inside #122 with the D1 change"},
    ]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=STUDY / "results" / "decision.json")
    args = parser.parse_args()

    delivery = load("progressive-delivery/results/summary.json")
    parity = load("runtime-parity/results/summary.json")
    diagnostics = load("device-diagnostics/results/sw_summary.json")
    mobile = load("mobile-runtime/results/summary.json")
    live = json.loads((STUDY / "results" / "live_headers.json").read_text())

    decision = {
        "issue": 120,
        "inputs": {
            "mobile-runtime (#85)": "lab/studies/mobile-runtime/results/summary.json",
            "runtime-parity (#115)": "lab/studies/runtime-parity/results/summary.json",
            "progressive-delivery (#116)": "lab/studies/progressive-delivery/results/summary.json",
            "device-diagnostics (#118)": "lab/studies/device-diagnostics/results/sw_summary.json",
            "live headers": "lab/studies/runtime-decision/results/live_headers.json",
        },
        "thresholds_85": THRESHOLDS_85,
        "live_compression": live_compression_check(live, delivery),
        "position": current_position(parity, diagnostics, delivery),
        "options": options(parity, delivery, mobile),
        "ranking": ["D1", "D3", "D2", "M1", "Q1", "E1", "D4", "D5", "E2", "D6", "E3"],
        "selected_for_122": "D1",
    }
    args.out.write_text(json.dumps(decision, indent=1) + "\n")
    print(json.dumps({k: decision[k] for k in ("live_compression", "position")}, indent=1))
    for option in decision["options"]:
        print(option["id"], {k: v for k, v in option.items() if k not in ("id", "name", "kind", "engine", "gate")})


if __name__ == "__main__":
    main()
