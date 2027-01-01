class_name WfFlightMapGuide
extends WfMapGuide

func here() -> Dictionary:
	return {"zone": WfShipPlan.OUTSIDE, "p": host.suit.global_position}

func next_id() -> String:
	if WfMapGoal.is_set() or not host.tour.touring or host.tour.resting():
		return super()
	return host.tour.checkpoints[host.tour.suggested]["id"]

func is_a_stop(id: String) -> bool:
	return host.flight_goal.stop_of(id) >= 0

func is_seen(id: String) -> bool:
	return is_a_stop(id) and host.tour.is_done(host.tour.checkpoints[host.flight_goal.stop_of(id)])

func way_to(place: Dictionary) -> Array:
	var stop: int = host.flight_goal.stop_of(place["id"])
	return host.tour.path_to(host.tour.checkpoints[stop]) if stop >= 0 else super(place)

func go(place: Dictionary) -> void:
	host.flight_goal.lead_to(place)

func can_ride_to(place: Dictionary) -> bool:
	return host.get("transport") != null and WfShipPlaces.is_outside(place)

## Why the drone cannot take the visitor there, or "" once it is on its way.
func ride_to(place: Dictionary) -> String:
	var why_not: String = host.transport.can_ride_to(place)
	if why_not == "":
		host.transport.ride_to({"id": place["id"], "title": place["title"], "p": place["p"], "look": place["look"]})
	return why_not

## Where the drone is that is on its way to the visitor or carries them, INF while none is.
func drone_at() -> Vector3:
	var transport = host.get("transport")
	if transport != null and transport.shown():
		return transport.position()
	var refill = host.get("refill_drone")
	return host.drone.global_position if refill != null and refill.under_way() else Vector3.INF

func to_do() -> Array:
	return host.tour.checkpoints.map(func(cp): return "%s %s" % ["[x]" if host.tour.is_done(cp) else "[ ]", cp["title"]]) if host.tour.touring else []

func goes_on_foot() -> bool:
	return not host.backpack.worn

func map_action() -> String:
	return "evaops.map"
