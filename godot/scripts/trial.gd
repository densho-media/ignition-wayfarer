class_name WfTrial
extends RefCounted
## #315: the parts of the combined build, each switched by the page or the command line: --parts=none, --parts=<part> alone, or
## --with-<part> and --without-<part> on top of what is on by itself.

const ON_BY_ITSELF := ["lists", "kept-views", "carried-view", "early-file", "small-shadow", "shut-hatch"]

static var _chosen := {}

static func on(part: String) -> bool:
	if _chosen.is_empty():
		_choose(OS.get_cmdline_user_args())
	return _chosen.get(part, false)

static func chosen() -> Array:
	on("")
	return _chosen.keys().filter(func(part): return _chosen[part])

static func _choose(args: PackedStringArray) -> void:
	_chosen = {"": false}
	for part in ON_BY_ITSELF:
		_chosen[part] = true
	for a in args:
		if a.begins_with("--parts="):
			for part in ON_BY_ITSELF:
				_chosen[part] = part == a.trim_prefix("--parts=")
	for a in args:
		if a.begins_with("--with-"):
			_chosen[a.trim_prefix("--with-")] = true
		elif a.begins_with("--without-"):
			_chosen[a.trim_prefix("--without-")] = false
