extends SceneTree
## #352 headless check (--script): each compact package equals its JSON value for value and type for type, nothing in it can be written, and
## a missing, damaged or outdated compact file gives the JSON instead. Prints one WF_GODOT_SHARED_JSON line and quits.

const PACKAGES := ["manifest_docked.json", "wf_sim_rig.json", "wf_eva_ops.json"]
const SCRATCH := "user://shared_json_check"

var fails: Array = []
var notes := {}

func _init() -> void:
	for name in PACKAGES:
		_same_as_json("res://generated/" + name)
	_falls_back("res://generated/wf_eva_ops.json")
	print("WF_GODOT_SHARED_JSON ", JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	quit(0 if fails.is_empty() else 1)

func _expect(held: bool, what: String) -> void:
	if not held:
		fails.append(what)

func _same_as_json(path: String) -> void:
	_expect(WfSharedJson.is_current(path), "%s has a current compact file" % path)
	var t0 := Time.get_ticks_usec()
	var json = JSON.parse_string(FileAccess.get_file_as_string(path))
	var t1 := Time.get_ticks_usec()
	var shared = WfSharedJson.read(path)
	var t2 := Time.get_ticks_usec()
	notes[path.get_file()] = {"json_ms": snappedf((t1 - t0) / 1000.0, 0.1), "shared_ms": snappedf((t2 - t1) / 1000.0, 0.1)}
	_expect(_equal(json, shared), "%s: the compact package equals its JSON" % path)
	_expect(_locked(shared), "%s: nothing in it can be written" % path)

func _equal(a: Variant, b: Variant) -> bool:
	if typeof(a) != typeof(b):
		return false
	if a is Dictionary:
		return a.keys() == b.keys() and a.keys().all(func(k): return _equal(a[k], b[k]))
	if a is Array:
		return a.size() == b.size() and range(a.size()).all(func(i): return _equal(a[i], b[i]))
	return var_to_bytes(a) == var_to_bytes(b)

func _locked(value: Variant) -> bool:
	if value is Dictionary:
		return value.is_read_only() and value.values().all(_locked)
	if value is Array:
		return value.is_read_only() and value.all(_locked)
	return true

func _falls_back(path: String) -> void:
	DirAccess.make_dir_recursive_absolute(SCRATCH)
	var json := FileAccess.get_file_as_bytes(path)
	var compact := FileAccess.get_file_as_bytes(path.get_basename() + ".shared")
	var other := '{"contract": "newer"}'.to_utf8_buffer()
	var newer = _read_from(other, compact)
	_expect(newer is Dictionary and newer.get("contract") == "newer", "an outdated compact file gives the newer JSON")
	var expected = JSON.parse_string(json.get_string_from_utf8())
	for case in {"missing": PackedByteArray(), "damaged": compact.slice(0, compact.size() - 3), "foreign": json}.values():
		var back = _read_from(json, case)
		_expect(_equal(back, expected) and _locked(back), "a missing or damaged compact file gives the JSON, read-only too")
	_expect(_equal(_read_from(PackedByteArray(), compact), expected), "the compact file alone is enough")

func _read_from(json: PackedByteArray, compact: PackedByteArray) -> Variant:
	var files := {SCRATCH + "/case.json": json, SCRATCH + "/case.shared": compact}
	for path in files:
		DirAccess.remove_absolute(path)
		if not files[path].is_empty():
			var file := FileAccess.open(path, FileAccess.WRITE)
			file.store_buffer(files[path])
			file.close()
	return WfSharedJson.read(SCRATCH + "/case.json")
