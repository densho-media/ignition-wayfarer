class_name WfTrial
extends RefCounted
## The parts of the running game that the address or the command line can switch, for comparisons and the phone test (#144): --parts=none,
## --parts=<part> alone, --with-<part>, --without-<part>. Without a word about it a part does what ON_BY_ITSELF says.

const KEPT_VIEWS := "kept-views"
const ON_BY_ITSELF := ["lists", KEPT_VIEWS, "carried-view", "early-file", "small-shadow", "shut-hatch", "held-picture", "suit-room"]

static var _asked := {}
static var _only := ""
static var _read := false

static func on(part: String) -> bool:
	if not _read:
		_read_the_arguments(OS.get_cmdline_user_args())
	if _asked.has(part):
		return _asked[part]
	if _only != "":
		return part == _only
	return part in ON_BY_ITSELF and (part != KEPT_VIEWS or WfMemoryLimit.has_room_for_views())

static func chosen() -> Array:
	return (ON_BY_ITSELF + _asked.keys().filter(func(part): return not part in ON_BY_ITSELF)).filter(on)

static func _read_the_arguments(arguments: PackedStringArray) -> void:
	_read = true
	for a in arguments:
		if a.begins_with("--parts="):
			_only = a.trim_prefix("--parts=")
		elif a.begins_with("--with-"):
			_asked[a.trim_prefix("--with-")] = true
		elif a.begins_with("--without-"):
			_asked[a.trim_prefix("--without-")] = false
