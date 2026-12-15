extends Node
## #116 lab prototype (autoload WfPacks in the staged copy only): mounts the split resource packs a perspective needs before its scene
## opens. The core pack (scripts, scenes, data) is the engine's main pack; the ship, the walk's character and the spacewalk's suit and
## drone are separate packs named by their content hash in res://lab_packs/packs.json, fetched once and mounted with
## ProjectSettings.load_resource_pack. In the browser the page downloads them (web/packs.js in the lab study): the start perspective's
## packs with the engine, a later perspective's packs when it is asked for. Every fetch and mount is timed and printed as a WF_PACKS line for the benchmark.

const INDEX := "res://lab_packs/packs.json"
const NEEDS := {"interior": ["ship", "interior"], "exterior": ["ship", "eva"], "helm": ["ship"]}

var index := {}
var mounted := {}
var log: Array = []
var _local_dir := ""
var _pending := {}

func _init() -> void:
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(INDEX)) if FileAccess.file_exists(INDEX) else null
	index = parsed if parsed is Dictionary else {"packs": {}}
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--packs-dir="):
			_local_dir = a.trim_prefix("--packs-dir=")
	if _local_dir != "":
		for pack in index["packs"]:
			_mount(pack, _local_dir.path_join(index["packs"][pack]["file"]), 0)

func ready_for(perspective: String) -> bool:
	return NEEDS.get(perspective, []).all(func(p): return mounted.has(p))

## Fetches every missing pack of the perspective at once and returns when all are mounted (or a fetch failed).
func ensure(perspective: String) -> void:
	for pack in NEEDS.get(perspective, []):
		if not mounted.has(pack) and not _pending.has(pack):
			_pending[pack] = true
			_fetch(pack)
	while NEEDS.get(perspective, []).any(func(p): return _pending.has(p)):
		await get_tree().process_frame

func switch_to(scene: String, perspective: String) -> void:
	await ensure(perspective)
	get_tree().change_scene_to_file.call_deferred(scene)

func _fetch(pack: String) -> void:
	var file: String = index["packs"][pack]["file"]
	var path := "/tmp/wf_packs/" + file
	var t0 := Time.get_ticks_usec()
	var how := "preloaded"
	if not FileAccess.file_exists(path):
		how = "page fetch"
		JavaScriptBridge.eval("window.wayfarerPacks.get(%s)" % JSON.stringify(pack), true)
		var state := ""
		while not state.begins_with("ready"):
			state = str(JavaScriptBridge.eval("window.wayfarerPacks.state[%s] || ''" % JSON.stringify(pack), true))
			if state.begins_with("failed"):
				_pending.erase(pack)
				push_error("WF_PACKS fetch failed: %s %s" % [file, state])
				return
			await get_tree().process_frame
	_mount(pack, path, (Time.get_ticks_usec() - t0) / 1000.0, how)
	_pending.erase(pack)

func _mount(pack: String, path: String, fetch_ms: float, how := "local") -> void:
	var t0 := Time.get_ticks_usec()
	var ok := ProjectSettings.load_resource_pack(path, false)
	var rec := {"pack": pack, "file": path.get_file(), "bytes": index["packs"][pack]["bytes"], "fetch_ms": roundi(fetch_ms), "how": how,
		"mount_ms": roundi((Time.get_ticks_usec() - t0) / 1000.0), "ok": ok}
	log.append(rec)
	if ok:
		mounted[pack] = rec
		var uids: Dictionary = index["packs"][pack].get("uids", {})
		for uid in uids:
			var id := ResourceUID.text_to_id(uid)
			if ResourceUID.has_id(id):
				ResourceUID.set_id(id, uids[uid])
			else:
				ResourceUID.add_id(id, uids[uid])
	else:
		push_error("WF_PACKS mount failed: " + path)
	print("WF_PACKS " + JSON.stringify(rec))
