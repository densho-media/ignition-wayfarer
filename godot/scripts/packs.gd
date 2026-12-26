extends Node
## #122 (autoload WfPacks): the Web package is a core pack (scripts, scenes, data) and resource packs named by their inputs (the ship, the
## walk's character, the spacewalk's suit and drone) that tools/web_play.py lists in res://generated/packs.json. The page downloads
## a perspective's packs (the start perspective's with the engine, a later one's when it is asked for) and this node mounts them
## before the perspective's scene opens. Without that index, or outside the browser, every resource is in the main pack and this
## node does nothing; natively, --packs-dir=<dir> mounts every pack from a directory (the split package's native checks).

const INDEX := "res://generated/packs.json"
const PAGE_DIR := "/tmp/wf_packs/"

var index := {}
var mounted := {}
var mounts: Array = []                  # [{pack, file, how, wait_ms, mount_ms}] one per mounted pack, for the session record
var _pending := {}
var _taken_early := {}
var _active := false

func _init() -> void:
	var local_dir := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--packs-dir="):
			local_dir = a.trim_prefix("--packs-dir=")
	_active = FileAccess.file_exists(INDEX) and (OS.has_feature("web") or local_dir != "")
	if not _active:
		return
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(INDEX))
	index = parsed if parsed is Dictionary else {"packs": {}, "needs": {}}
	for pack in index["packs"]:
		var path := local_dir.path_join(_file(pack)) if local_dir != "" else PAGE_DIR + _file(pack)
		if FileAccess.file_exists(path):
			_mount(pack, path, "local" if local_dir != "" else "with the engine", 0)

func ready_for(perspective: String) -> bool:
	return not _active or _needs(perspective).all(func(p): return mounted.has(p))

## True once every pack the perspective needs is mounted; a failed download waits for the page's Retry. False: the visitor chose to stay.
func ensure(perspective: String) -> bool:
	if not _active:
		return true
	for pack in _needs(perspective):
		while _taken_early.has(pack):
			await get_tree().process_frame
		if not mounted.has(pack) and not _pending.has(pack):
			_pending[pack] = true
			_download(pack)
	while _needs(perspective).any(func(p): return _pending.has(p)):
		await get_tree().process_frame
	return ready_for(perspective)

## The page's copy of a pack goes once everything in it is loaded and held for the session: memory only, the pack stays mounted.
func release_file(pack: String) -> void:
	if _active and OS.has_feature("web") and mounted.has(pack):
		DirAccess.remove_absolute(PAGE_DIR + _file(pack))

## Fetches a pack the scene can do without: false, and nothing said to the visitor, when it does not arrive.
func fetch_optional(pack: String) -> bool:
	if not _active or mounted.has(pack):
		return true
	if not index["packs"].has(pack) or not OS.has_feature("web") or _pending.has(pack):
		return false
	if _taken_early.has(pack):
		return false
	_taken_early[pack] = true
	var arrived := await _take(pack)
	_taken_early.erase(pack)
	return arrived

func kept_by_the_page(pack: String) -> bool:
	return _active and OS.has_feature("web") and not mounted.has(pack) and not _taken_early.has(pack) \
		and bool(JavaScriptBridge.eval("window.wayfarerPacks.kept(%s)" % JSON.stringify(pack), true))

func _take(pack: String) -> bool:
	JavaScriptBridge.eval("window.wayfarerPacks.get(%s, true)" % JSON.stringify(pack), true)
	var t0 := Time.get_ticks_usec()
	while _page_state(pack) == "loading":
		await get_tree().process_frame
	if not _page_state(pack).begins_with("ready"):
		return false
	_mount(pack, PAGE_DIR + _file(pack), "in the background", (Time.get_ticks_usec() - t0) / 1000.0)
	return mounted.has(pack)

func _needs(perspective: String) -> Array:
	return index.get("needs", {}).get(perspective, [])

func _file(pack: String) -> String:
	return index["packs"][pack]["file"]

func _page_state(pack: String) -> String:
	return str(JavaScriptBridge.eval("window.wayfarerPacks.state[%s] || ''" % JSON.stringify(pack), true))

func _download(pack: String) -> void:
	var t0 := Time.get_ticks_usec()
	JavaScriptBridge.eval("window.wayfarerPacks.get(%s)" % JSON.stringify(pack), true)
	while not mounted.has(pack) and _page_state(pack) != "cancelled":
		await get_tree().process_frame
		if _page_state(pack).begins_with("ready"):
			_mount(pack, PAGE_DIR + _file(pack), "on request", (Time.get_ticks_usec() - t0) / 1000.0)
	_pending.erase(pack)

func _mount(pack: String, path: String, how: String, wait_ms: float) -> void:
	var t0 := Time.get_ticks_usec()
	if not ProjectSettings.load_resource_pack(path, false):
		var reason := "the %s package (%s) could not be opened" % [pack, path.get_file()]
		push_error("WF_PACKS " + reason)
		if OS.has_feature("web"):
			JavaScriptBridge.eval("window.wayfarerPacks.fail(%s, %s)" % [JSON.stringify(pack), JSON.stringify(reason)], true)
		return
	var uids: Dictionary = index["packs"][pack].get("uids", {})
	for uid in uids:
		var id := ResourceUID.text_to_id(uid)
		if ResourceUID.has_id(id):
			ResourceUID.set_id(id, uids[uid])
		else:
			ResourceUID.add_id(id, uids[uid])
	var record := {"pack": pack, "file": path.get_file(), "how": how, "wait_ms": roundi(wait_ms),
		"mount_ms": roundi((Time.get_ticks_usec() - t0) / 1000.0)}
	mounted[pack] = record
	mounts.append(record)
	print("WF_PACKS " + JSON.stringify(record))
