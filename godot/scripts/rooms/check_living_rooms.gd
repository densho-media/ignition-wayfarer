class_name WfLivingRoomsCheck
extends RefCounted
## Galley, long table and the wash rooms of both rings on foot (-- --check-living-rooms): the soup and the shower land beside their plumb marks, the table turns a
## quarter with nobody in its way and lines up flat, and the washer spins only behind a shut berths door. Prints WF_GODOT_LIVING_ROOMS.
## With --shots=DIR it keeps a picture of each.

const LEG_S := 20.0
const FLAT_M := 0.002
const SAME_PLACE_M := 0.01
const CORRIDOR_U_M := -0.775

var h: WfExcursion
var rooms: WfLivingRooms
var fails: Array = []
var notes := {}
var shots := ""
var in_ring := "RING_A"

func run(host: WfExcursion) -> void:
	h = host
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--shots="):
			shots = argument.trim_prefix("--shots=")
			RenderingServer.render_loop_enabled = false
	await _ticks(20)
	if h.living_rooms == null:
		fails.append("the package holds no living rooms")
	else:
		await _enter(0)
		if rooms.soup != null:
			await _soup()
			await _table()
			await _shower()
			await _washer()
		await _enter(1)
		if rooms.rain != null:
			await _shower()
			await _washer()
	print("WF_GODOT_LIVING_ROOMS " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	h.get_tree().quit(0 if fails.is_empty() else 1)

func _enter(ring: int) -> void:
	rooms = h.living_rooms.of_ring(ring)
	in_ring = WfRoomsOfBothRings.RINGS[ring]
	var line: String = ["ACCESS_A", "ACCESS_B"][ring]
	h.enter_line(line, h.lines[line].length())
	h.enter_walk(in_ring)
	await _ticks(20)

func _soup() -> void:
	if not await _go_to("soup", 0.25):
		return
	_press_use("pour soup")
	await _ticks(90)
	notes["soup_beside_m"] = snappedf(rooms.soup.beside_m, 0.001)
	if not rooms.soup.running() or rooms.soup.beside_m < 0.05 or rooms.soup.beside_m > 0.10:
		fails.append("the soup lands %.3f m beside the plumb line" % rooms.soup.beside_m)
	_meets_the_stream("soup", rooms.soup)
	await _picture("soup", rooms.soup.drawn_to)

func _meets_the_stream(name: String, falling: WfSideFall) -> void:
	var off := falling.lands().distance_to(falling.drawn_to)
	if off > SAME_PLACE_M:
		fails.append("%s: the drops land %.3f m from the end of the stream" % [name, off])

func _table() -> void:
	if not await _go_to("table", CORRIDOR_U_M):
		return
	await _picture("table_spin", _table_ahead())
	_press_use("turn table")
	await _until(func(): return rooms.table_share == 1.0, float(rooms.table["turns_in_s"]) + 2.0)
	if rooms.table_share != 1.0:
		fails.append("the table does not turn to thrust")
	var stations: Array = rooms.cradles.map(func(q): return _top_of(q))
	var reach: float = stations.max() - stations.min()
	notes["tops_apart_along_the_ship_m"] = snappedf(reach, 0.0001)
	if reach > FLAT_M:
		fails.append("under thrust the six tops stand %.3f m apart" % reach)
	if rooms.cradles.any(func(q): return q["bowls"].visible):
		fails.append("bowls still stand on the turned table")
	await _picture("table_thrust", _table_ahead())
	_press_use("turn table")
	await _ticks(60)
	var on_the_way := rooms.table_share
	await _walk_to(_beside("table", 0.15), 0.12)
	await _ticks(30)
	var stopped_at := rooms.table_share
	await _ticks(60)
	if rooms.table_share != stopped_at or stopped_at == 0.0:
		fails.append("the table turns with the visitor in its way (from %.2f, %.2f to %.2f)" % [on_the_way, stopped_at, rooms.table_share])
	await _walk_to(_beside("table", CORRIDOR_U_M), 0.15)
	await _until(func(): return rooms.table_share == 0.0, float(rooms.table["turns_in_s"]) + 2.0)
	if rooms.table_share != 0.0 or not rooms.cradles.all(func(q): return q["bowls"].visible and q["node"].transform.is_equal_approx(q["rest"])):
		fails.append("the table does not come back to spin as it was")

func _table_ahead() -> Vector3:
	return rooms.cradles[4]["pivot"]

func _top_of(cradle: Dictionary) -> float:
	var turned: Transform3D = cradle["node"].transform * (cradle["rest"] as Transform3D).affine_inverse()
	var pivot: Vector3 = cradle["pivot"] - rooms._ring["rest"]
	var up := -Vector3(0.0, cradle["pivot"].y, cradle["pivot"].z).normalized()
	return (turned * (pivot + up * 0.05)).x

func _shower() -> void:
	if not await _go_to("shower", 0.0):
		return
	_press_use("shower on")
	await _ticks(90)
	var drifts_m := _toward_growing_angles_m(rooms.rain)
	notes["shower_beside_m " + in_ring] = snappedf(drifts_m, 0.001)
	if signf(drifts_m) != (-1.0 if in_ring == "RING_A" else 1.0):
		fails.append("the water of %s does not drift against its turning" % in_ring)
	if not rooms.rain.running() or absf(rooms.rain.beside_m - 0.5) > 0.1:
		fails.append("the water lands %.3f m beside straight down" % rooms.rain.beside_m)
	_meets_the_stream("shower", rooms.rain)
	await _picture("shower_" + in_ring.to_lower(), rooms.rain.drawn_to)
	_press_use("shower off")

func _toward_growing_angles_m(falling: WfSideFall) -> float:
	var foot := falling.lands()
	return falling.beside_m * signf(angle_difference(_angle(falling.starts()), _angle(foot)))

static func _angle(at: Vector3) -> float:
	return atan2(at.y, -at.z)

func _washer() -> void:
	var door: Dictionary = h.circ_doors[rooms.washer["quiet_door"]]
	if not await _go_to("washer", 0.20):
		return
	door["target"] = 1.0
	await _until(func(): return door["value"] == 1.0, 4.0)
	_press_use("washer on")
	await _ticks(240)
	if rooms.washer_pace > 0.0:
		fails.append("the washer spins with the berths door open")
	door["target"] = 0.0
	await _until(func(): return rooms.washer_pace == 1.0, 30.0)
	if rooms.washer_pace != 1.0:
		fails.append("the washer does not start behind the shut door")
	await _picture("washer_" + in_ring.to_lower(), rooms.drums[1]["middle"])
	door["target"] = 1.0
	await _until(func(): return rooms.washer_pace == 0.0, 6.0)
	if rooms.washer_pace > 0.0:
		fails.append("the washer spins on after the berths door has opened")
	door["target"] = 0.0
	await _until(func(): return rooms.washer_left_s == 0.0 and rooms.washer_pace == 0.0, float(rooms.washer["runs_s"]) + 8.0)
	if rooms.washer_pace > 0.0:
		fails.append("the washer never ends")

func _press_use(expected: String) -> void:
	var label := h.use_label()
	var did := h.use()
	if did != expected:
		fails.append("Use did '%s' (labelled '%s'), not '%s'" % [did, label, expected])

func _go_to(what: String, u_m: float) -> bool:
	var place: Vector3 = rooms._places[what]
	var up := -Vector3(0.0, place.y, place.z).normalized()
	h.actor.global_transform = Transform3D(Basis(up.cross(Vector3.RIGHT), up, Vector3.RIGHT).orthonormalized(), _beside(what, CORRIDOR_U_M))
	h.actor.linear_velocity = Vector3.ZERO
	await _ticks(30)
	var there := await _walk_to(_beside(what, u_m), 0.12)
	if not there or rooms.in_reach() != what:
		fails.append("%s cannot be reached on foot" % what)
		return false
	return true

func _beside(what: String, u_m: float) -> Vector3:
	var circuit: Dictionary = h.stages["circuit"][in_ring]
	var place: Vector3 = rooms._places[what]
	var out := Vector3(0.0, place.y, place.z).normalized() * (float(circuit["floor_radius_m"]) - 0.9)
	return Vector3(float(circuit["centre_x_m"]) + u_m, out.y, out.z)

func _walk_to(target: Vector3, within: float) -> bool:
	var arrived := func():
		var d := target - h.actor.global_position
		d -= h.actor.up_now * d.dot(h.actor.up_now)
		h.walk_override = d.normalized()
		return d.length() < within
	var ok := await _until(arrived, LEG_S)
	h.walk_override = Vector3.INF
	return ok

## A still from the visitor's own eyes. Between stills nothing is drawn, so that a software renderer keeps up; that needs --fixed-fps.
func _picture(name: String, looking_at: Vector3) -> void:
	if shots == "":
		return
	var view := h._look_along(looking_at - (h.actor.global_position + h.ref_basis().y * h.EYE_UP))
	h.yaw = view.x
	h.pitch = view.y
	h.view_out = false
	RenderingServer.render_loop_enabled = true
	for i in 6:
		await RenderingServer.frame_post_draw
	h.get_viewport().get_texture().get_image().save_png("%s/%s.png" % [shots, name])
	RenderingServer.render_loop_enabled = false

func _ticks(n: int) -> void:
	for i in n:
		await h.get_tree().physics_frame

func _until(done: Callable, at_most_s: float) -> bool:
	for i in int(at_most_s * Engine.physics_ticks_per_second):
		if done.call():
			return true
		await h.get_tree().physics_frame
	return done.call()
