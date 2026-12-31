extends WfMachine
## The control post of ring exit A, beside the way out through the roof (WfRingExitRoom). The visitor looks into the gap between the rings, where
## the other ring rushes past. Practice only.

var trim: WfRingTrim = null
var looks_into_the_gap := false

func _init() -> void:
	name = "Ring exit"
	icon = "leave"
	ring = "RING_A"
	bay = "Prod_RA_EXIT_POST_Console"
	reach_m = 1.75
	sign_above_deck_m = 1.9

func prepare() -> bool:
	trim = WfRingTrim.load_package(ring)
	return trim != null

func runs() -> bool:
	return not looks_into_the_gap

func throw_the_lever() -> void:
	looks_into_the_gap = not looks_into_the_gap

func let_go() -> void:
	looks_into_the_gap = false

func pace_h_s() -> float:
	return SHIP_TIME_H_S

func people_feel() -> float:
	return WfRingDials.felt(live, letter())

func other_ring() -> String:
	return "A" if letter() == "B" else "B"

## How fast the rims of the two rings pass each other.
func passes_m_s() -> float:
	return 2.0 * float(trim.p["spin_rad_s"]) * float(trim.p["floor_radius_m"])

func lever_name() -> String:
	return "Step back" if looks_into_the_gap else "Look into the gap"

func lever_icon() -> String:
	return "back" if looks_into_the_gap else "look"

func said() -> String:
	if looks_into_the_gap:
		return "Ring %s comes past at %d m/s. The gap between the rings is deadly." % [other_ring(), roundi(passes_m_s())]
	return "Ring %s turns the other way. The way out leads through the roof, away from the gap." % other_ring()

func touch_picture() -> WfMenuPicture:
	return WfGapPicture.new(self)

func opened_says() -> String:
	return "For practice and emergencies only. A simulation: no exit from a turning ring is approved."

func parts() -> Array:
	return [
		WfMachinePart.make("Roof hatch", "up", "You climb out against the pull. You stand on the roof, not below the floor.", WfMenuLook.AIR, WfGapReasons.roof_hatch),
		WfMachinePart.make("Two tethers", "tether", "Clip the next one before you free the last.", WfMenuLook.CHOSEN, WfGapReasons.two_tethers),
		WfMachinePart.make("The gap", "alert", "Your ring stands still for you. The other one does not.", WfMenuLook.WARNING, WfGapReasons.the_gap),
	]
