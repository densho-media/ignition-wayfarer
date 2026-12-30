class_name WfMachinePart
extends RefCounted
## A part of an opened machine: what it hands on to the next one, and its reason as a picture. `reason` draws one half of that picture:
## reason.call(on: CanvasItem, within: Rect2, with_it: bool, seconds: float).

var name: String
var icon: String
var why: String
var hands_on: Color
var reason: Callable

static func make(called: String, drawn_as: String, because: String, passes: Color, shown_by: Callable) -> WfMachinePart:
	var part := WfMachinePart.new()
	part.name = called
	part.icon = drawn_as
	part.why = because
	part.hands_on = passes
	part.reason = shown_by
	return part
