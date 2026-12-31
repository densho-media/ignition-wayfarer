class_name WfRingPlaces
extends RefCounted
## The two places of the rings that lead on: the exit room of ring A with its suits and roof hatch, and the chart table of ring B's navigation
## room. The walk asks here what Use does, what page is open and whether the visitor stands still. Not in the trainings.

const WALK_TARGET := "ring_place"

var exit_room: WfRingExitRoom = null
var navigation: WfNavigationTable = null

static func open(host: WfExcursion, by_name: Dictionary) -> WfRingPlaces:
	return null if WfExcursion.training_requested() else WfRingPlaces.new(host, by_name)

func _init(host: WfExcursion, by_name: Dictionary) -> void:
	var by_source := {}
	for record in host.manifest["nodes"]:
		if by_name.has(record["node"]):
			by_source[str(record.get("source_name", ""))] = by_name[record["node"]]
	exit_room = WfRingExitRoom.of(host, by_source)
	navigation = WfNavigationTable.of(host, by_source)

func _places() -> Array:
	return [exit_room, navigation].filter(func(place): return place != null)

func _in_use():
	for place in _places():
		if place.use_label() != "" or place.busy():
			return place
	return null

func use_label() -> String:
	var place = _in_use()
	return place.use_label() if place != null else ""

func place_in_reach() -> Vector3:
	return _in_use().place_in_reach()

func use() -> String:
	return _in_use().use()

func ops_label() -> String:
	return exit_room.ops_label() if exit_room != null else ""

func ops() -> String:
	return exit_room.ops() if exit_room != null else ""

func busy() -> bool:
	return _places().any(func(place): return place.busy())

func step_text() -> String:
	return exit_room.step_text() if exit_room != null else ""

func page() -> Control:
	for place in _places():
		if place.page() != null:
			return place.page()
	return null

func step(dt: float) -> void:
	for place in _places():
		place.step(dt)

func arrive() -> void:
	if exit_room != null:
		exit_room.arrive()
