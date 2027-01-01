class_name WfWalkMapGuide
extends WfMapGuide

func here() -> Dictionary:
	return {"zone": host.map_goal.zone_here(), "p": host.actor.global_position}

func next_id() -> String:
	if WfMapGoal.is_set():
		return super()
	if host.tour == null or host.tour.complete():
		return ""
	return str(WfShipPlaces.by_id(host.tour.checkpoints[host.tour.suggested]["id"]).get("id", ""))

func is_a_stop(id: String) -> bool:
	return not _checkpoints(id).is_empty()

func is_seen(id: String) -> bool:
	return is_a_stop(id) and _checkpoints(id).all(host.tour.is_done)

func _checkpoints(id: String) -> Array:
	return [] if host.tour == null else host.tour.checkpoints.filter(func(cp): return WfShipPlaces.SAME_PLACE.get(cp["id"], cp["id"]) == id)

## An open stop of the tour becomes its next one; anywhere else is a goal of its own.
func go(place: Dictionary) -> void:
	for cp in _checkpoints(place["id"]):
		if not host.tour.is_done(cp) and host.tour._available(cp):
			WfMapGoal.forget()
			host.tour.choose(host.tour.checkpoints.find(cp))
			return
	super(place)

func to_do() -> Array:
	return host._step_list() if host.tour == null else host.tour.lines()

func starts_with() -> WfShipView.Area:
	return WfShipView.Area.HABITAT
