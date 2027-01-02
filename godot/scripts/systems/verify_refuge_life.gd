extends SceneTree
## Headless check of the sealed refuge alone (no scene, no ship): the proof of src/wayfarer/refuge_life.py and every packaged case replayed.
##   godot --headless --path godot --script res://scripts/systems/verify_refuge_life.gd [-- <folder with the package>]
## Prints one WF_GODOT_REFUGE_LIFE line and quits.

const SAME_HOUR := 1e-6

var failures: Array = []

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var folder: String = args[0] if not args.is_empty() else "res://generated"
	var began := Time.get_ticks_msec()
	var life := WfRefugeLife.load_package(folder + "/wf_refuge_life.json")
	var notes := {"proof_ms": Time.get_ticks_msec() - began}
	if life == null:
		failures.append("the package is missing or its proof is not reproduced")
	else:
		notes["worst_share_of_tolerance"] = life.worst_share_of_tolerance
		for packaged in life.doc["cases"]:
			_replay(life, packaged)
		_looks_ahead_quickly(life, notes)
	print("WF_GODOT_REFUGE_LIFE ", JSON.stringify({"result": "PASS" if failures.is_empty() else "FAIL", "fails": failures, "notes": notes}, "", true, true))
	quit(0 if failures.is_empty() else 1)

func _replay(life: WfRefugeLife, packaged: Dictionary) -> void:
	var got := life.outlook(life.start(int(packaged["people"])), packaged["events"])
	var want: Dictionary = packaged["result"]
	if want["ends_by"] != null and got["ends_by"] != want["ends_by"] or want["ends_by"] == null and got["ends_by"] != "":
		failures.append("%s ends by %s, reference %s" % [packaged["id"], got["ends_by"], want["ends_by"]])
	for hours in ["limits_h", "stores_h"]:
		if got[hours].size() != want[hours].size():
			failures.append("%s: %s are %s, reference %s" % [packaged["id"], hours, got[hours], want[hours]])
		for id in want[hours]:
			if absf(float(got[hours].get(id, INF)) - float(want[hours][id])) > SAME_HOUR:
				failures.append("%s: %s at %s h, reference %s h" % [packaged["id"], id, got[hours].get(id), want[hours][id]])

func _looks_ahead_quickly(life: WfRefugeLife, notes: Dictionary) -> void:
	var st := life.start()
	var before := var_to_bytes(st)
	var began := Time.get_ticks_msec()
	var coarse := life.outlook(st, [], 80.0, WfRefugeLife.LOOK_AHEAD_S)
	notes["look_ahead_80_h_ms"] = Time.get_ticks_msec() - began
	if var_to_bytes(st) != before:
		failures.append("looking ahead changed the room")
	if absf(coarse["lasts_h"] - life.doc["cases"][0]["result"]["lasts_h"]) > 0.1:
		failures.append("looking ahead in long steps ends at %s h" % coarse["lasts_h"])
