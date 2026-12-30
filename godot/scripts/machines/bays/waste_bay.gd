extends WfMachine
## The waste bay of ring A: waste is dried, its water comes back and the rest is pressed. With the dryer off the wet waste waits and its water
## is missing.

const EQUIPMENT := "DRYER"
const WET := ["brine_w", "brine_s", "trash_w", "trash_s"]
const TIDY_KG := 10.0                   # about a day of six people; PROTOTYPE marks
const TOO_MUCH_KG := 30.0
const SHOWN_TO_KG := 40.0

var ahead := WfDaysAhead.at_pace(0.25)
var _at_first := {}

func _init() -> void:
	name = "Waste"
	icon = "press"
	bay = "Prod_RA_WASTE_Press"
	stands_in = "Ring_1_Circ_Light_2_14"
	reach_m = 2.4
	sign_above_deck_m = 2.09

func runs() -> bool:
	return not live.ready() or live.is_on(letter(), EQUIPMENT)

func has_power() -> bool:
	return live.has_power(letter(), EQUIPMENT)

func throw_the_lever() -> void:
	live.switch(letter(), EQUIPMENT, not runs())

func state_now() -> String:
	return str([runs(), has_power()])

func let_go() -> void:
	_at_first = {}

func wet_kg() -> float:
	var held := live.stocks(letter())
	return WET.reduce(func(sum, stock): return sum + float(held[stock]), 0.0)

func pressed_kg() -> float:
	return float(live.stocks(letter())["brick_w"]) + float(live.stocks(letter())["brick_s"])

func won_back_kg() -> float:
	return float(live.counted(letter())["won_back"])

## Pressed and won back since the panel was opened.
func since_opened() -> Dictionary:
	var now := {"pressed": pressed_kg(), "won_back": won_back_kg()}
	if _at_first.is_empty():
		_at_first = now
	return {"pressed": now["pressed"] - _at_first["pressed"], "won_back": now["won_back"] - _at_first["won_back"]}

func people_feel() -> float:
	return WfRingDials.felt(live, letter())

func waits() -> bool:
	return not (runs() and has_power()) and wet_kg() >= TOO_MUCH_KG

func goes_its_own_pace(frame_s: float) -> bool:
	since_opened()
	ahead.go(live, frame_s)
	return true

func pace_in_words() -> String:
	return "waits" if live.waits() != WfLiveRing.Waits.FOR_NOTHING or waits() else ahead.in_words()

func dial() -> Dictionary:
	return {"now": wet_kg(), "good_to": TIDY_KG, "bad_from": TOO_MUCH_KG, "ends_at": SHOWN_TO_KG, "says": "%.0f kg wet" % wet_kg()} if live.ready() else {}

func said() -> String:
	if live.waits() != WfLiveRing.Waits.FOR_NOTHING:
		return "Time waits until the ring has good air and cooling again."
	var tidy := wet_kg() <= TIDY_KG
	if runs() and not has_power():
		return "No power, no heat. The wet waste waits."
	if runs():
		return "Dry it, press it, get the water back." if tidy else "The dryer works off the pile."
	if waits():
		return "Full, and it smells. Time waits until the dryer runs."
	return "The dryer is cold. Wet waste waits." if tidy else "It piles up, and its water is missing."

func lever_name() -> String:
	return "Stop the dryer" if runs() else "Start the dryer"

func in_ink() -> Color:
	return WfMachineLook.WET_WASTE

func out_ink() -> Color:
	return WfMachineLook.WATER if runs() else WfMenuLook.SHUT

func touch_picture() -> WfMenuPicture:
	return WfWastePicture.new(self)

func opened_says() -> String:
	return "Press a part to see why it is there. Rates are study values; what the bricks are used for is OPEN."

func parts() -> Array:
	return [
		WfMachinePart.make("Sealed bin", "bag", "Its lid keeps smell and germs in.", WfMachineLook.WET_WASTE, WfWasteReasons.sealed_bin),
		WfMachinePart.make("Dryer", "flame", "Heat drives the water out. Dry waste cannot rot.", WfMachineLook.VAPOUR, WfWasteReasons.dryer),
		WfMachinePart.make("Cold plate", "cold", "Steam turns to drops. The water goes round again.", WfMachineLook.WATER, WfWasteReasons.cold_plate),
		WfMachinePart.make("Press", "press", "Loose waste is mostly air. Pressed, it stacks.", WfMachineLook.PRESSED, WfWasteReasons.press),
		WfMachinePart.make("Brick store", "shelf", "Strapped in, bricks stay put when the engine pushes.", WfMachineLook.PRESSED, WfWasteReasons.brick_store),
	]
