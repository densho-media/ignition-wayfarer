extends WfMachine
## The water bay of ring A: one drop on its way from the shower to the cup, slime that clogs the membranes, and fresh membranes. The visitor lets
## weeks pass; time waits before the cups run dry.

const EQUIPMENT := "WATER"
const CLEAN_AT_LEAST_DAYS := 3.0
const UNWELL_AT := 0.5                  # of the flow the people need

var ahead := WfDaysAhead.at_pace(4.0)
var _slime_may_grow := false
var _tank_fills_again := false

func _init() -> void:
	name = "Water"
	icon = "shower"
	bay = "Prod_RA_WATER_Membranes"
	stands_in = "Ring_1_Circ_Light_2_12"
	reach_m = 2.4
	sign_above_deck_m = 2.09

func stocks() -> Dictionary:
	return live.stocks(letter())

func flow_share() -> float:
	return live.provisions.membrane_flow(stocks()) / float(live.provisions.q["membrane_kg_s"]) if has_power() else 0.0

func has_power() -> bool:
	return live.has_power(letter(), EQUIPMENT)

func recovery() -> float:
	return float(live.provisions.q["recovery"])

## The share of the fresh membranes' flow that keeps up with what the people use.
func needed_share() -> float:
	var q := live.provisions.q
	return live.people(letter()) * (float(q["wash"]) + float(q["urine_w"]) + float(q["vapour"])) / float(q["membrane_kg_s"])

func used_a_day_kg() -> float:
	var q := live.provisions.q
	return live.people(letter()) * (float(q["wash"]) + float(q["drink_nominal"])) * WfRingProvisions.DAY_S

func clean_days() -> float:
	return float(stocks()["potable"]) / used_a_day_kg()

func is_clogged() -> bool:
	return flow_share() < needed_share()

func runs() -> bool:
	return not live.ready() or not (_slime_may_grow or is_clogged())

func throw_the_lever() -> void:
	if runs():
		_slime_may_grow = true
		return
	live.provide(["swap", letter()])
	_tank_fills_again = true
	_slime_may_grow = false

func state_now() -> String:
	return str([runs(), _tank_fills_again])

func let_go() -> void:
	_slime_may_grow = false
	_tank_fills_again = false

func people_feel() -> float:
	return WfRingDials.felt(live, letter())

func waits() -> bool:
	return _slime_may_grow and clean_days() < CLEAN_AT_LEAST_DAYS

func goes_its_own_pace(frame_s: float) -> bool:
	if _tank_fills_again and (not has_power() or float(stocks()["potable"]) >= float(live.provisions.q["potable_start"])):
		_tank_fills_again = false
	if not (_slime_may_grow or _tank_fills_again):
		return false
	ahead.go(live, frame_s)
	return true

func pace_in_words() -> String:
	if live.waits() != WfLiveRing.Waits.FOR_NOTHING or waits():
		return "waits"
	return ahead.in_words() if _slime_may_grow or _tank_fills_again else super()

func dial() -> Dictionary:
	if not live.ready():
		return {}
	var needed := needed_share()
	return {"now": 1.0 - flow_share(), "good_to": 1.0 - needed, "bad_from": 1.0 - UNWELL_AT * needed, "ends_at": 1.0, "says": "%d %% flow" % roundi(100.0 * flow_share())}

func said() -> String:
	if live.waits() != WfLiveRing.Waits.FOR_NOTHING:
		return "Time waits until the ring has good air and cooling again."
	if not has_power():
		return "No power, no flow. The clean tank still holds %d days." % floori(clean_days())
	if waits():
		return "Clean water for %d more days. Time waits until you swap." % roundi(clean_days())
	if _tank_fills_again:
		return "Fresh membranes. The clean tank fills again."
	if _slime_may_grow:
		return "Too little gets through. Used water piles up." if is_clogged() else "Slime grows on the membranes. The flow drops."
	return "Slime clogs the membranes. Swap them." if is_clogged() else "Follow one drop from the shower to the cup."

func lever_name() -> String:
	return "Let slime grow" if runs() else "Swap the membranes"

func lever_icon() -> String:
	return "clock" if runs() else "again"

func in_ink() -> Color:
	return WfMachineLook.USED_WATER

func out_ink() -> Color:
	return WfMachineLook.WATER

func touch_picture() -> WfMenuPicture:
	return WfDropPicture.new(self)

func opened_says() -> String:
	return "Press a part to see why it is there. %d %% back is the study's value; the ship's own share is OPEN." % roundi(100.0 * recovery())

func parts() -> Array:
	return [
		WfMachinePart.make("Used-water tank", "tank", "All shower at once. The tank evens out the rush.", WfMachineLook.USED_WATER, WfWaterReasons.used_tank),
		WfMachinePart.make("Pump", "pump", "Salt holds water back. Only pressure pushes it through.", WfMachineLook.USED_WATER, WfWaterReasons.pump),
		WfMachinePart.make("Membranes", "filter", "Water slips through. Salt and soap stay behind.", WfMachineLook.WATER, WfWaterReasons.membranes),
		WfMachinePart.make("Spare membranes", "again", "Slime sticks fast. A fresh set goes in instead.", WfMachineLook.WATER, WfWaterReasons.spares),
		WfMachinePart.make("Tester", "inspect", "It tastes first. Bad water goes round again.", WfMachineLook.WATER, WfWaterReasons.tester),
		WfMachinePart.make("Clean tank", "tank", "Days of water, while the membranes rest.", WfMachineLook.WATER, WfWaterReasons.clean_tank),
	]
