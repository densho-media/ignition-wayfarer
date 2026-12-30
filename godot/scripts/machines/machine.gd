class_name WfMachine
extends RefCounted
## One machine a visitor can see, touch and open. A new one is one file in machines/bays that extends this class and fills in what is its
## own; the sign on its bay, the panel, the keys, the finger and the time come from here (docs/IMPLEMENTATION.md, "Machine panels").

var name := ""
var icon := "machines"
var bay := ""                           # the exported part it stands in, by its Blender name
var coming_at_deg := NAN                # where round ring A its bay is to be, for --with-coming-bays while the ship is still without it
var ring := "RING_A"
var reach_m := 1.75                     # from the middle of the bay, at the deck's height or above
var sign_above_deck_m := 1.95
var hours_a_second := 1.0               # ship time while its panel is open
var live: WfLiveRing

## Loads what is its own, once its bay is found; false when it cannot work.
func prepare() -> bool:
	return true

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

func lever_tone() -> WfMenuPlace.Tone:
	return WfMenuPlace.Tone.MAIN

## More to press on its picture: [WfMenuPlace, what it does]. The panel shows the machine anew after each press.
func more_places() -> Array:
	return []

func pace_says() -> String:
	return "1 s = %d h" % roundi(hours_a_second) if hours_a_second >= 1.0 else "1 s = %d min" % roundi(60.0 * hours_a_second)

## The visitor closed its panel.
func let_go() -> void:
	pass

## The ring's doors it keeps shut now, and what it says to somebody who wants to open one.
func holds_the_door(_id: String) -> bool:
	return false

func is_behind_the_doors(_turned_rad: float) -> bool:
	return false

func why_shut() -> String:
	return ""

## Ship time waits here, so nobody comes to harm while a visitor looks.
func time_waits() -> bool:
	return false

## Moves the ring's time itself, for a story of days; false leaves it to hours_a_second.
func goes_its_own_pace(_frame_s: float) -> bool:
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

## What the opened machine's page says, with what is study value and what is OPEN.
func opened_says() -> String:
	return "Press a part to see why it is there. Simulation: the ship's own unit is not chosen yet."
