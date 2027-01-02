class_name WfFlightGoal
extends RefCounted
## Takes the place picked on the map (WfMapGoal) on into the spacewalk: the backpack first, then the flight's own way to the stop. A place
## inside the ship leads back to the airlock hatch and in.

const HATCH_STOP := "HOME"
const AT_THE_HATCH_M := 6.0

var ops

func _init(o) -> void:
	ops = o

func leads() -> bool:
	return WfMapGoal.is_set() and not ops.airlock.inside() and not ops.ring_exit.on()

func needs_the_backpack() -> bool:
	return leads() and WfMapGoal.is_outside() and not ops.backpack.worn

func puts_the_backpack_on() -> bool:
	return needs_the_backpack() and ops.active == "suit" and ops.rail.goal_x == null and ops.backpack.refusal() == ""

func can_go_in() -> bool:
	return leads() and not ops.way_in.on and not WfMapGoal.is_outside() and ops.active == "suit" and not ops.tour.travelling \
		and ops.suit.global_position.distance_to(ops.tour.checkpoints[stop_of(HATCH_STOP)]["p"]) < AT_THE_HATCH_M

func step() -> void:
	if not leads() or not ops.backpack.worn:
		return
	if WfMapGoal.is_outside():
		var stop := stop_of(WfMapGoal.place()["id"])
		WfMapGoal.forget()
		ops.tour.choose(stop)
	elif not ops.tour.touring or WfStormPractice.under_way() and _another_stop_draws_away():
		head_home()

func _another_stop_draws_away() -> bool:
	return not can_go_in() and not ops.way_in.on and (ops.tour.viewing >= 0 or ops.tour.suggested != stop_of(HATCH_STOP))

func lead_to(place: Dictionary) -> void:
	WfMapGoal.lead_to(place)
	if not WfShipPlaces.is_outside(place) and ops.backpack.worn:
		head_home()
	step()

func head_home() -> void:
	ops.tour.choose(stop_of(HATCH_STOP))

func stop_of(id: String) -> int:
	return ops.tour.checkpoints.find_custom(func(cp): return cp["id"] == id)

func waypoint() -> Dictionary:
	return {"p": ops.world.station["rack"], "label": "Flight backpack"} if needs_the_backpack() else {}

func has_words() -> bool:
	return ops.way_in.on and not ops.airlock.inside() or leads() and (needs_the_backpack() or not WfMapGoal.is_outside() and not ops.tour.travelling)

func words() -> String:
	if ops.way_in.on:
		return ops.way_in.words()
	var title := WfShipPlaces.title_in_full(WfMapGoal.place())
	if needs_the_backpack():
		if puts_the_backpack_on():
			return "TO: %s\n%s puts on the flight backpack beside you, then flies you there." % [title.to_upper(), ops.key("evaops.go")]
		return "TO: %s\nFirst to the flight backpack at the station beside the hatch." % title.to_upper()
	if can_go_in():
		return "TO: %s\n%s takes you in through the airlock." % [title.to_upper(), ops.key("evaops.exit")]
	return "TO: %s\nBack to the airlock hatch%s, then %s takes you inside." % [title.to_upper(),
		": %s flies you there" % ops.key("evaops.go") if ops.backpack.worn else "", ops.key("evaops.exit")]
