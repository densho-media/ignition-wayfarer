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
var sign_turns := true
var stops_with := [0]                   # the levers that stop it altogether, for the check
var stands_in := ""                     # a part of the ship at the place of a bay that is not built yet: checks and previews find the panel there
var live: WfLiveRing

func letter() -> String:
	return ring.right(1)

func runs() -> bool:
	return true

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

## What a visitor can pull: [place, what it does]. The first one is what Use does until another has been pulled.
func levers() -> Array:
	return [[WfMenuPlace.make(lever_name(), lever_icon(), WfMachineLoop.LEVER, "", WfMenuPlace.Tone.MAIN), throw_the_lever]]

func throw_the_lever() -> void:
	pass

## Whatever changes the levers or the picture without a pull; the panel is drawn anew when it reads otherwise.
func state_now() -> String:
	return str(runs())

## Other dials of the same ring that its people feel as well.
func also() -> Array:
	return []

func people_feel() -> float:
	return ([dial()] + also()).map(WfMachineLook.unwell).max()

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
