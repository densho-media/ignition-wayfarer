class_name WfAtlasRule
extends RefCounted
## One rule of the IGNITION universe: where a visitor meets it, and what they can try against it. A new one is one file in atlas/rules that
## extends this class (docs/IMPLEMENTATION.md, "Atlas rules").

const NO_TRY := -1

var name := ""
var says := ""                          # the rule in one or two short sentences
var icon := "rules"
var room := ""
var ring := "RING_A"
var bay_deg := 0
var stands_at := ""                     # an exported part of the bay, by its Blender name, where a room without a machine shows its rule
var tries: Array = []                   # of {"name", "icon", "said"}

func add_try(called: String, drawn_as: String, what_happens: String) -> void:
	tries.append({"name": called, "icon": drawn_as, "said": what_happens})

func place_name() -> String:
	return "%s, ring %s" % [room, ring.right(1)]

## The scene, with nothing tried (NO_TRY) or with one of the tries under way.
func draw(_on: CanvasItem, _within: Rect2, _tried: int, _seconds: float) -> void:
	pass
