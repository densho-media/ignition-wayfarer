class_name WfRoomsOfBothRings
extends RefCounted
## The living rooms of ring A and ring B (WfLivingRooms), as the walk asks for them: Use and time go to the ring the visitor is in.

const FILE := "res://generated/wf_living_rooms.json"

const RINGS := ["RING_A", "RING_B"]

var _rings: Array = []
var _host: WfExcursion

static func open(host: WfExcursion, by_name: Dictionary) -> WfRoomsOfBothRings:
	if WfExcursion.training_requested() or not WfSharedJson.exists(FILE):
		return null
	return WfRoomsOfBothRings.new(host, by_name, WfSharedJson.read(FILE)["rings"])

func _init(host: WfExcursion, by_name: Dictionary, rings: Dictionary) -> void:
	_host = host
	for i in RINGS.size():
		_rings.append(WfLivingRooms.new(host, by_name, i, rings.get(RINGS[i], {})))

func of_ring(i: int) -> WfLivingRooms:
	return _rings[i]

func _here() -> WfLivingRooms:
	return _rings[maxi(WfFrames.ring_index(_host.walk_zone), 0)]

func place_in_reach() -> Vector3:
	return _here().place_in_reach()

func use_label() -> String:
	return _here().use_label()

func use() -> String:
	return _here().use()

func step(dt: float) -> void:
	for rooms in _rings:
		rooms.step(dt)
