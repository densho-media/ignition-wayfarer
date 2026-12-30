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

## Loads what is its own, once its place is found; false when it cannot work.
func prepare() -> bool:
	return true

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

## The lever Use goes on with after a pull.
func lever_after(pulled: int) -> int:
	return pulled

## The visitor closed its panel.
func let_go() -> void:
	pass

## Ship time waits while its panel is open, for a reason of its own.
func waits() -> bool:
	return false

## Ship hours in a second of its open panel.
func pace_h_s() -> float:
	return live.pace_h_s()

## Moves the ring's time itself, for a story of days (WfDaysAhead); false leaves it to pace_h_s().
func goes_its_own_pace(_frame_s: float) -> bool:
	return false

func pace_in_words() -> String:
	return live.pace_in_words()

## The ring's doors it keeps shut now, and what it says to somebody who wants to open one.
func holds_the_door(_id: String) -> bool:
	return false

func is_behind_the_doors(_turned_rad: float) -> bool:
	return false

func why_shut() -> String:
	return ""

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

## What the opened machine's page says, with what is study value and what is OPEN.
func opened_says() -> String:
	return "Press a part to see why it is there. Simulation: the ship's own unit is not chosen yet."
