class_name WfLivingRooms
extends RefCounted
## Galley, long table and wash room of one ring in the walk (issue #388, src/wayfarer/living_bays.py): what Use does at the soup station, the
## table, the shower and the washers. Open only where the package holds the rooms; display only, PROTOTYPE values.

const WALK_TARGET := "living_room"
const REACH_M := 1.3
const MIRRORED := " It drifts the other way in this ring."
const POURS_S := 7.0
const RAINS_S := 9.0
const WASHER_SPINS_UP_S := 3.0
const BODY_CLEAR_OF_THE_TABLE_M := WfExcursion.WALK_RADIUS_M + 0.05
const HALF_A_CRADLE_M := 0.43

var soup: WfSideFall = null
var rain: WfSideFall = null
var cradles: Array = []
var table := {}
var table_share := 0.0                    # 0 stands for spin, 1 for thrust
var washer := {}
var drums: Array = []
var washer_left_s := 0.0
var washer_pace := 0.0

var _host: WfExcursion
var _ring_index := 0
var _ring: Dictionary
var _nodes := {}
var _places := {}                         # what Use works -> where it is worked, index pose
var _table_goal := 0.0

func _init(host: WfExcursion, by_name: Dictionary, ring_index: int, rooms: Dictionary) -> void:
	_host = host
	_ring_index = ring_index
	_ring = host.frames[host.ring_ids[ring_index]]
	for record in host.manifest["nodes"]:
		if by_name.has(record["node"]):
			_nodes[str(record.get("source_name", ""))] = by_name[record["node"]]
	if rooms.has("galley"):
		_places["soup"] = WfLine.g(rooms["galley"]["use_at_m"])
		soup = WfSideFall.new(host, _ring, rooms["galley"]["pour"], _node(rooms["galley"]["pour"]["node"]), 0.006)
	if rooms.has("table"):
		_open_table(rooms["table"])
	if rooms.has("wash"):
		var shower: Dictionary = rooms["wash"]["shower"]
		_places["shower"] = WfLine.g(shower["use_at_m"])
		rain = WfSideFall.new(host, _ring, shower, _node(shower["node"]), 0.012)
		_open_washer(rooms["wash"]["washer"])

func _node(name: String) -> Node3D:
	var node: Node3D = _nodes.get(name)
	if node == null:
		push_error("LIVING-ROOMS: %s is not in the package" % name)
	return node

func _open_table(rec: Dictionary) -> void:
	table = rec
	_places["table"] = WfLine.g(rec["use_at_m"])
	for q in rec["cradles"]:
		var node := _node(q["node"])
		if node != null:
			cradles.append({"node": node, "bowls": _node(q["bowls"]), "rest": node.transform, "pivot": WfLine.g(q["pivot_m"]), "axis": WfLine.g(q["axis"]).normalized()})

func _open_washer(rec: Dictionary) -> void:
	washer = rec
	_places["washer"] = WfLine.g(rec["use_at_m"])
	for q in rec["drums"]:
		var node := _node(q["node"])
		if node != null:
			drums.append({"node": node, "rest": node.transform, "middle": WfLine.g(q["middle_m"]), "axis": WfLine.g(q["axis"]).normalized(), "turned": 0.0})

# What Use does -------------------------------------------------------------------------------------------------------------------------------

## The nearest thing in reach to work, "" for none.
func in_reach() -> String:
	if _host.move != "WALK" or WfFrames.ring_index(_host.walk_zone) != _ring_index:
		return ""
	var best := ""
	var nearest := REACH_M
	for what in _places:
		var away := _over_the_floor(_places[what], _host.actor.global_position).length()
		if away < nearest:
			nearest = away
			best = what
	return best

func places() -> Dictionary:
	return _places

func place_in_reach() -> Vector3:
	return _places[in_reach()]

func use_label() -> String:
	match in_reach():
		"soup": return "Use · pour the soup"
		"shower": return "Use · turn off the shower" if rain.running() else "Use · turn on the shower"
		"table": return "Use · turn the table for %s" % ("thrust" if _table_goal == 0.0 else "spin") if _ring_turns() else ""
		"washer": return "Use · stop the washer" if washer_left_s > 0.0 else "Use · start the washer"
	return ""

func use() -> String:
	match in_reach():
		"soup":
			soup.run(POURS_S)
			_host.say("The blue line shows straight down. The soup lands %d cm beside it: while it falls, the floor turns on." % roundi(soup.beside_m * 100.0))
			return "pour soup"
		"shower":
			if rain.running():
				rain.stop()
				return "shower off"
			rain.run(RAINS_S)
			_host.say("The water flies straight on, and the floor turns away under it. It lands %d cm beside the blue mark.%s" % [roundi(rain.beside_m * 100.0), MIRRORED if _ring_index == 1 else ""])
			return "shower on"
		"table": return _use_the_table()
		"washer": return _use_the_washer()
	return ""

func _use_the_table() -> String:
	if not _ring_turns():
		return ""
	_table_goal = 1.0 - _table_goal
	_host.say("Set for thrust. When the engines burn, down is the shut front of this room, and the six tops make one flat table." if _table_goal == 1.0
		else "Set for spin. Down is the floor, and the floor bends. So the table bends with it, and every bowl stands level.")
	return "turn table"

func _use_the_washer() -> String:
	if washer_left_s > 0.0:
		washer_left_s = 0.0
		return "washer off"
	if not quiet():
		_host.say("The washer waits: the door to the berths is open, and people sleep there. It starts once the door is shut.")
	else:
		_host.say("The washer spins. Open the door to the berths, and it stops.")
	washer_left_s = float(washer["runs_s"])
	return "washer on"

func quiet() -> bool:
	var door: Dictionary = _host.circ_doors[washer["quiet_door"]]
	return door["target"] == 0.0 and door["value"] == 0.0

# Every tick ----------------------------------------------------------------------------------------------------------------------------------

func step(dt: float) -> void:
	for falling in [soup, rain]:
		if falling != null:
			falling.step(dt)
	if not cradles.is_empty():
		_step_the_table(dt)
	if not drums.is_empty():
		_step_the_washer(dt)

func _step_the_table(dt: float) -> void:
	var goal := _table_goal if _ring_turns() else 1.0
	if table_share == goal or _somebody_in_its_way():
		return
	table_share = move_toward(table_share, goal, dt / float(table["turns_in_s"]))
	for q in cradles:
		var pivot: Vector3 = q["pivot"] - _ring["rest"]
		q["node"].transform = Transform3D(Basis.IDENTITY, pivot) * Transform3D(Basis(q["axis"], smoothstep(0.0, 1.0, table_share) * PI * 0.5), Vector3.ZERO) \
			* Transform3D(Basis.IDENTITY, -pivot) * (q["rest"] as Transform3D)
		if q["bowls"] != null:
			q["bowls"].visible = table_share == 0.0

func _step_the_washer(dt: float) -> void:
	var spins := washer_left_s > 0.0 and quiet()
	if spins:
		washer_left_s = maxf(washer_left_s - dt, 0.0)
	washer_pace = move_toward(washer_pace, 1.0 if spins else 0.0, dt / WASHER_SPINS_UP_S)
	if washer_pace == 0.0:
		return
	for q in drums:
		q["turned"] = fposmod(q["turned"] + washer_pace * float(washer["turns_per_s"]) * TAU * dt, TAU)
		var middle: Vector3 = q["middle"] - _ring["rest"]
		q["node"].transform = Transform3D(Basis(q["axis"], q["turned"]), middle) * Transform3D(Basis.IDENTITY, -middle) * (q["rest"] as Transform3D)

func _ring_turns() -> bool:
	return _host.ctl.ring_state == "ROTATING"

func _somebody_in_its_way() -> bool:
	var people := []
	if _host.move == "WALK" and WfFrames.ring_index(_host.walk_zone) == _ring_index:
		people.append(_host.actor.global_position)
	if _host.mentor != null:
		people.append_array(_host.mentor.people().filter(func(p: WfDeckPerson): return p.ring == _ring_index).map(func(p: WfDeckPerson): return p.here()))
	return people.any(func(at: Vector3): return cradles.any(func(q): return _within_the_swing(q, at)))

func _within_the_swing(cradle: Dictionary, at: Vector3) -> bool:
	var away := _over_the_floor(cradle["pivot"], at)
	return absf(away.x) < float(table["swings_m"]) + BODY_CLEAR_OF_THE_TABLE_M and absf(away.dot(cradle["axis"])) < HALF_A_CRADLE_M + BODY_CLEAR_OF_THE_TABLE_M

func _over_the_floor(from: Vector3, to: Vector3) -> Vector3:
	var up := -Vector3(0.0, from.y, from.z).normalized()
	var is_across_the_ring := to.dot(up) > 0.0
	if is_across_the_ring:
		return Vector3.INF
	return (to - from) - up * (to - from).dot(up)
