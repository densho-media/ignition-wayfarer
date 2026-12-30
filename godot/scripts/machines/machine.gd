class_name WfMachine
extends RefCounted
## One machine a visitor can see, touch and open. A new one is one file in machines/bays that extends this class and fills in what is its
## own; the sign on its bay, the panel, the keys, the finger and the time come from here (docs/IMPLEMENTATION.md, "Machine panels").

var name := ""
var icon := "machines"
var bay := ""                           # the exported part it stands in, by its Blender name
var ring := "RING_A"
var reach_m := 1.75                     # from the middle of the bay, at the deck's height or above
var sign_above_deck_m := 1.95
var hours_a_second := 1.0               # ship time while its panel is open
var live: WfLiveRing

func runs() -> bool:
	return true

func set_running(_on: bool) -> void:
	pass

## {"now", "good_to", "bad_from", "ends_at", "says"}: where the needle stands, between which marks it is well, and the number in words.
func dial() -> Dictionary:
	return {}

## What the panel says under the machine's name, one short sentence for each state.
func said() -> String:
	return ""

func lever_name() -> String:
	return ""

func lever_icon() -> String:
	return "shut" if runs() else "run"

## Ship time waits here, so nobody comes to harm while a visitor looks.
func time_waits() -> bool:
	return false

## What goes in and what comes out, as colours.
func in_ink() -> Color:
	return WfMenuLook.CHOSEN.lerp(WfMenuLook.WARNING, WfMachineLook.unwell(dial()))

func out_ink() -> Color:
	return WfMenuLook.AIR if runs() else WfMenuLook.SHUT

func touch_picture() -> WfMenuPicture:
	return WfMachineLoop.new(self)

## The moving part in the middle of the machine.
func draw_heart(on: CanvasItem, middle: Vector2, radius: float, seconds: float) -> void:
	WfMachineLook.fan(on, middle, radius, seconds if runs() else 0.0, WfMenuLook.INK if runs() else WfMenuLook.WARNING)

## The parts in the order in which things pass through them (WfMachinePart).
func parts() -> Array:
	return []
