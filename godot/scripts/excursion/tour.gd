class_name WfHabitatTour
extends RefCounted
## The Habitat Tour (`--tour`, #interior-tour): checkpoints round ring A, up its crew tube into the trunk, across to ring B, round ring B and
## back to ring A, so a visitor walks the whole habitat. Each checkpoint lights up where it stands, ticks off when reached and may be
## reached in any order; the pointer leads to the suggested one along the walk's own route (deck, landing well, crew tube, trunk). Places
## and captions come from the rig's circulation stage (sector deck boxes, compartment functions, landing wells, trunk junctions); every
## number shown is measured on the body. Presentation and progress only: the motion is the walk's. SIMULATION_ONLY.

const REACH_M := 3.0
const MARKER_AHEAD_M := 6.0
const BEACON_HEIGHT_M := 2.2
const LABEL_BELOW_THE_TOP_M := 0.15
const BEACON_RADIUS_M := 0.22
const COLOR_NEXT := Color(1.0, 0.78, 0.25)
const COLOR_OPEN := Color(0.45, 0.80, 1.0)
const COLOR_DONE := Color(0.35, 0.90, 0.55)

var host                                # WfExcursion
var checkpoints: Array = []             # {id, title, caption, kind, zone, ring, p (index pose), marker, done_s}
var suggested := 0
var guide_on := true
var walked_m := 0.0
var started_s := 0.0
var finished_s := -1.0
var _last_pos := Vector3.INF

func _init(h) -> void:
	host = h
	started_s = WfSession.clock_s
	for k in 2:
		_ring_checkpoints(k)
	_insert_route_checkpoints()
	for cp in checkpoints:
		cp["marker"] = _beacon(cp)
	_refresh()

# ---- the session's record ---------------------------------------------------------------------------------------------------------------------

func kept() -> Dictionary:
	var seen := {}
	for cp in checkpoints:
		if is_done(cp):
			seen[cp["id"]] = cp["done_s"]
	var walked := {}
	for ring in host.progress:
		walked[ring] = Array(host.progress[ring]["bins"])
	return {"done": seen, "walked": walked, "walked_m": walked_m, "started_s": started_s, "suggested": checkpoints[suggested]["id"]}

## Goes on with a tour the session kept; one that was complete begins anew.
func take_up(was: Dictionary) -> void:
	var seen: Dictionary = was.get("done", {})
	if seen.is_empty() or seen.size() >= checkpoints.size() and WfSession.perspective == "":
		return
	for i in checkpoints.size():
		var cp: Dictionary = checkpoints[i]
		if seen.has(cp["id"]):
			cp["done_s"] = float(seen[cp["id"]])
		if cp["id"] == was["suggested"]:
			suggested = i
	for ring in was["walked"]:
		var bins := PackedByteArray(was["walked"][ring])
		host.progress[ring]["bins"] = bins
		host.progress[ring]["circuit"] = bins.count(1) == bins.size()
	walked_m = float(was["walked_m"])
	started_s = float(was["started_s"])
	if complete():
		finished_s = WfSession.clock_s
	_refresh()

# ---- places --------------------------------------------------------------------------------------------------------------------------------

func _circuit(k: int) -> Dictionary:
	return host.stages["circuit"]["RING_" + "AB"[k]]

## Each sector's checkpoint stands on the walking circuit nearest its deck boxes' centre, in the order the walk meets them from the landing.
func _ring_checkpoints(k: int) -> void:
	var c := _circuit(k)
	var zone := "RING_" + "AB"[k]
	var centres := {}
	for q in c["boxes"]:
		if q.get("sector") == null:
			continue
		var sec := int(q["sector"])
		var acc: Array = centres.get(sec, [Vector3.ZERO, 0])
		centres[sec] = [acc[0] + WfLine.g(q["centre_m"]), acc[1] + 1]
	var circuit: Array = c["circuit_m"]
	var landing := int(c["landing_sector"])
	var order := []
	for i in 3:
		order.append((landing - 1 + i) % 3 + 1)
	for sec in order:
		if not centres.has(sec):
			continue
		var mid: Vector3 = centres[sec][0] / float(centres[sec][1])
		var best := WfLine.g(circuit[0])
		for q in circuit:
			var pt := WfLine.g(q)
			if pt.distance_squared_to(mid) < best.distance_squared_to(mid):
				best = pt
		var sid := "%s%d" % ["AB"[k], sec]
		checkpoints.append({"id": "SECTOR_" + sid, "title": WfRooms.with_ring(WfRooms.name_of(c, sid), k), "short": WfRooms.short_name_of(c, sid),
			"caption": WfRooms.purpose_of(c, sid), "kind": "point", "zone": zone, "ring": k, "p": best})
	checkpoints.append({"id": "LAP_" + "AB"[k], "title": "Once round ring %s" % "AB"[k], "caption": "through every room and corridor",
		"kind": "lap", "zone": zone, "ring": k, "p": _landing(k)})

func _landing(k: int) -> Vector3:
	var l: Array = _circuit(k)["landing_m"]
	return WfLine.g(l[l.size() - 1])

func _junction(k: int) -> Vector3:
	var b: WfLine = host.lines["BOARD"]
	var key := "RING_" + "AB"[k]
	return b.at(float(b.marks[key]) if b.marks.has(key) else b.length())[0]

## Between the rings: ring A's crew tube up to the drum, the trunk, then ring B's deck; after ring B, back on ring A's deck.
func _insert_route_checkpoints() -> void:
	var ring_b_at := 0
	for i in checkpoints.size():
		if checkpoints[i]["ring"] == 1:
			ring_b_at = i
			break
	var between := [
		{"id": "TUBE_A", "title": "Ring A's crew tube", "caption": "climb toward the middle: you get lighter with every rung", "kind": "drum",
			"zone": "ACCESS_A", "ring": 0, "p": _landing(0)},
		{"id": "TRUNK", "title": "The trunk", "caption": "nothing turns here, so you float", "kind": "trunk", "zone": "SHIP",
			"ring": -1, "p": _junction(0)},
		{"id": "DECK_B", "title": "Ring B's deck", "caption": "down ring B's crew tube", "kind": "deck", "zone": "RING_B",
			"ring": 1, "p": _landing(1)}]
	for j in between.size():
		checkpoints.insert(ring_b_at + j, between[j])
	checkpoints.append({"id": "BACK_A", "title": "Back on ring A", "caption": "the whole habitat, walked", "kind": "back", "zone": "RING_A",
		"ring": 0, "p": _landing(0)})

# ---- beacons ---------------------------------------------------------------------------------------------------------------------------------

func _frame(cp: Dictionary) -> Dictionary:
	if int(cp["ring"]) < 0:
		return host.frames["STATIONARY"]
	return host.frames[host.ring_ids[int(cp["ring"])]]

func _up_at(cp: Dictionary) -> Vector3:
	if str(cp["zone"]) == "SHIP":
		return Vector3.UP
	var p: Vector3 = cp["p"]
	var radial := Vector3(0.0, p.y, p.z)
	return -radial.normalized() if radial.length() > 1e-3 else Vector3.UP

func _beacon(cp: Dictionary) -> Node3D:
	var f := _frame(cp)
	var up := _up_at(cp)
	var root := Node3D.new()
	var side := up.cross(Vector3.RIGHT)
	if side.length() < 1e-3:
		side = up.cross(Vector3.BACK)
	var basis := Basis(side.normalized(), up, side.normalized().cross(up)).orthonormalized()
	root.transform = Transform3D(basis, (cp["p"] as Vector3) - (f["rest"] as Vector3))
	var column := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = BEACON_RADIUS_M * 0.6
	mesh.bottom_radius = BEACON_RADIUS_M
	mesh.height = BEACON_HEIGHT_M
	mesh.radial_segments = 16
	mesh.rings = 1
	mesh.cap_top = false
	mesh.cap_bottom = false
	column.mesh = mesh
	column.position = Vector3(0, BEACON_HEIGHT_M * 0.5 - 0.9, 0)
	column.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	column.material_override = _glow(COLOR_OPEN)
	root.add_child(column)
	var label := Label3D.new()
	label.text = str(cp["title"])
	label.font_size = 44
	label.pixel_size = 0.0024
	label.outline_size = 8
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = false
	label.position = Vector3(0, BEACON_HEIGHT_M - LABEL_BELOW_THE_TOP_M, 0)     # above a standing body's head
	root.add_child(label)
	root.visible = cp["kind"] in ["point", "deck", "back", "trunk"]
	f["node"].add_child(root)
	return root

func _glow(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_color = Color(c.r, c.g, c.b, 0.38)
	return m

func _paint(cp: Dictionary, c: Color, alpha: float) -> void:
	var root: Node3D = cp["marker"]
	var column := root.get_child(0) as MeshInstance3D
	var m := column.material_override as StandardMaterial3D
	m.albedo_color = Color(c.r, c.g, c.b, alpha)
	var label := root.get_child(1) as Label3D
	label.modulate = c
	label.text = str(cp["title"])

func _refresh() -> void:
	suggested = _first_open_from(suggested)
	for i in checkpoints.size():
		var cp: Dictionary = checkpoints[i]
		if is_done(cp):
			pass
		elif i == suggested:
			_paint(cp, COLOR_NEXT, 0.55)
		else:
			_paint(cp, COLOR_OPEN, 0.30)
		(cp["marker"] as Node3D).visible = guide_on and not is_done(cp) and _available(cp) and cp["kind"] in ["point", "deck", "back", "trunk"]

# ---- progress --------------------------------------------------------------------------------------------------------------------------------

func is_done(cp: Dictionary) -> bool:
	return float(cp.get("done_s", -1.0)) >= 0.0

func done_count() -> int:
	return checkpoints.filter(func(cp): return is_done(cp)).size()

func complete() -> bool:
	return done_count() == checkpoints.size()

func _first_open_from(i: int) -> int:
	for j in checkpoints.size():
		var n := (i + j) % checkpoints.size()
		if not is_done(checkpoints[n]) and _available(checkpoints[n]):
			return n
	return clampi(i, 0, checkpoints.size() - 1)

func _available(cp: Dictionary) -> bool:
	if cp["kind"] == "back":
		return _by_id("LAP_B") != null and is_done(_by_id("LAP_B"))
	return true

func _by_id(id: String):
	for cp in checkpoints:
		if cp["id"] == id:
			return cp
	return null

## The zone the body is in: a ring deck, a ring's access line (drum and crew tube), or the stationary ship (trunk, airlock, station).
func current_zone() -> String:
	if host.move == "WALK":
		return host.walk_zone
	if host.move == "FLOAT" or host.line.zone == "SHIP":
		return "SHIP"
	return "ACCESS_" + str(host.line.zone).right(1)

func _reached(cp: Dictionary) -> bool:
	var zone := current_zone()
	match str(cp["kind"]):
		"point":
			return zone == cp["zone"] and host.actor.global_position.distance_to(cp["p"]) <= REACH_M
		"lap":
			return bool(host.progress[cp["zone"]]["circuit"])
		"drum":
			return zone == "ACCESS_A" and str(host.where()).begins_with("drum A")
		"trunk":
			return zone == "SHIP" and host.where() == "trunk"
		"deck":
			return zone == cp["zone"]
		"back":
			return zone == "RING_A" and _available(cp)
	return false

func step() -> void:
	var p: Vector3 = host.actor.global_position
	if _last_pos != Vector3.INF and finished_s < 0.0:
		var d := p.distance_to(_last_pos)
		if d < 1.0:                                          # a reset or a frame jump is no walking
			walked_m += d
	_last_pos = p
	var changed := false
	for cp in checkpoints:
		if not is_done(cp) and _reached(cp):
			cp["done_s"] = snappedf(WfSession.clock_s, 0.01)
			changed = true
			host._log("tour", {"checkpoint": cp["id"], "clock_s": cp["done_s"]})
			if complete():
				finished_s = WfSession.clock_s
				host.say(summary())
			else:
				host.say("[x] %s · %d of %d done" % [_done_line(cp), done_count(), checkpoints.size()])
	if changed:
		_refresh()

func _done_line(cp: Dictionary) -> String:
	return "%s: %s" % [cp["title"], cp["caption"]] if cp["kind"] in ["point", "trunk"] else str(cp["title"])

func summary() -> String:
	var t := maxf(finished_s - started_s, 0.0)
	return "Tour complete: both rings, %.0f m on foot and hand over hand in %d min %02d s." % [walked_m, int(t / 60.0), int(fmod(t, 60.0))]

func next_suggestion() -> void:
	suggested = _first_open_from(suggested + 1)
	_refresh()

func toggle_guide() -> void:
	guide_on = not guide_on
	_refresh()

# ---- route to the suggested checkpoint --------------------------------------------------------------------------------------------------------

## Whether the way to the suggested checkpoint leads through ring k's access line down to its deck (true) or up to the trunk (false).
func wants_ring(k: int) -> bool:
	if complete():
		return false
	var cp: Dictionary = checkpoints[suggested]
	if cp["kind"] == "drum":
		return k == 0 and not (host.move == "LINE" and host.line.zone == "RING_A" and host.ls > float(host.line.marks["hold"]) - 1e-6)
	return str(cp["zone"]) == "RING_" + "AB"[k]

## The next place to head for on the way to the suggested checkpoint: the checkpoint itself in its own zone, else the exit of this zone
## towards it (the landing well off a deck, the drum's port or the landing well on a crew tube, the ring's junction in the trunk).
func waypoint() -> Dictionary:
	if complete():
		return {}
	var cp: Dictionary = checkpoints[suggested]
	var here := current_zone()
	var goal := str(cp["zone"])
	if cp["kind"] == "drum":
		goal = "ACCESS_A"
	if here == goal and cp["kind"] in ["point", "back", "deck"]:
		return _along_the_deck(int(cp["ring"]), cp["p"], str(cp["title"]))
	if here == goal and cp["kind"] == "lap":
		return {}
	if here.begins_with("RING_"):
		var k := 0 if here == "RING_A" else 1
		return _along_the_deck(k, _landing(k), "Ladder to the trunk")
	if here.begins_with("ACCESS_"):
		var k := 0 if here == "ACCESS_A" else 1
		var L: WfLine = host.lines[here]
		var toward_ring := goal == "RING_" + "AB"[k]
		var s: float = L.length() if toward_ring else float(L.marks["port"])
		return {"p": L.at(s)[0], "frame": host._frame_pivot(), "label": "Ring %s's deck" % "AB"[k] if toward_ring else "Opening to the trunk"}
	var dest := 1 if goal.ends_with("B") else 0
	if cp["kind"] == "trunk":
		return {"p": cp["p"], "frame": host.frames["STATIONARY"], "label": str(cp["title"])}
	return {"p": host.opening_point(dest), "frame": host.frames["STATIONARY"], "label": "Ring %s's opening" % "AB"[dest]}

## On a deck the marker keeps a few steps ahead on the walking circuit, since the straight line to the other side crosses the ring's middle.
func _along_the_deck(k: int, goal: Vector3, label: String) -> Dictionary:
	var way := _along_ring(k, _here_point(), goal)
	return {"p": _point_along(way, MARKER_AHEAD_M), "frame": host.frames[host.ring_ids[k]], "label": label, "distance_m": path_length(way)}

static func _point_along(way: Array, along_m: float) -> Vector3:
	var left := along_m
	for i in range(1, way.size()):
		var a: Vector3 = way[i - 1]
		var b: Vector3 = way[i]
		var step_m := a.distance_to(b)
		if step_m > left:
			return a.lerp(b, left / step_m)
		left -= step_m
	return way[-1]

func waypoint_world(w: Dictionary) -> Vector3:
	var f: Dictionary = w["frame"]
	return (f["node"] as Node3D).global_transform * ((w["p"] as Vector3) - (f["rest"] as Vector3))

# ---- words -----------------------------------------------------------------------------------------------------------------------------------

func header() -> String:
	if complete():
		return "Tour complete"
	return "%d of %d done · Next: %s" % [done_count(), checkpoints.size(), checkpoints[suggested]["title"]]

func goal_text() -> String:
	if complete():
		return summary()
	if WfInput.compact():
		return header()
	return "%s   %s another   %s map" % [header(), host.key("exc.next"), host.key("exc.map")]

## What to do now on a ring's deck; "" when the marker alone says it.
func deck_step() -> String:
	if complete():
		return ""
	var cp: Dictionary = checkpoints[suggested]
	if current_zone() != cp["zone"]:
		return "Follow the marker to the ladder, then press %s to climb to the trunk." % host.key("exc.use")
	if cp["kind"] == "lap":
		return "Walk on in the same direction: %d %% of the ring done." % int(host.walked_percent(int(cp["ring"])))
	return ""

func lines() -> Array:
	var out := []
	for cp in checkpoints:
		out.append("%s %s" % ["[x]" if is_done(cp) else "[ ]", cp["title"]])
	return out

func record() -> Dictionary:
	return {"done": done_count(), "of": checkpoints.size(), "suggested": checkpoints[suggested]["id"], "complete": complete(),
		"walked_m": snappedf(walked_m, 0.1), "guide": guide_on}

# ---- the way there (index-pose points, for the map) -------------------------------------------------------------------------------------------

const ZONES := ["RING_A", "ACCESS_A", "SHIP", "ACCESS_B", "RING_B"]

func _goal_zone(cp: Dictionary) -> String:
	return "ACCESS_A" if cp["kind"] == "drum" else str(cp["zone"])

func _here_point() -> Vector3:
	return host.actor.global_position

func _nearest_index(pts: Array, at: Vector3) -> int:
	var best := 0
	for i in pts.size():
		if (pts[i] as Vector3).distance_squared_to(at) < (pts[best] as Vector3).distance_squared_to(at):
			best = i
	return best

func _circuit_points(k: int) -> Array:
	return (_circuit(k)["circuit_m"] as Array).map(func(q): return WfLine.g(q))

## The shorter way round ring k's walking circuit from a to b.
func _along_ring(k: int, a: Vector3, b: Vector3) -> Array:
	var pts := _circuit_points(k)
	var n := pts.size()
	var i0 := _nearest_index(pts, a)
	var i1 := _nearest_index(pts, b)
	var fwd := (i1 - i0 + n) % n
	var step := 1 if fwd <= n - fwd else -1
	var out := [a]
	var i := i0
	while i != i1:
		i = (i + step + n) % n
		out.append(pts[i])
	out.append(b)
	return out

func _along_line(L: WfLine, s0: float, s1: float) -> Array:
	var out := [L.at(s0)[0]]
	var lo := minf(s0, s1)
	var hi := maxf(s0, s1)
	var inner := []
	for i in L.s.size():
		if float(L.s[i]) > lo and float(L.s[i]) < hi:
			inner.append(L.p[i])
	if s1 < s0:
		inner.reverse()
	out.append_array(inner)
	out.append(L.at(s1)[0])
	return out

func _s_here(L: WfLine) -> float:
	if host.move == "LINE" and host.line == L:
		return host.ls
	return L.nearest_s(_here_point())

func _ring_of(zone: String) -> int:
	return 1 if zone.ends_with("B") else 0

## The way from the body to the checkpoint along the habitat's route: round the deck to the landing well, up the crew tube and through
## the drum to the spine port, along the trunk to the other ring's port, down its tube and round its deck.
func path_to(cp: Dictionary) -> Array:
	var here := current_zone()
	var goal := _goal_zone(cp)
	var zi := ZONES.find(here)
	var zg := ZONES.find(goal)
	var out := []
	var at := _here_point()
	var z := zi
	while true:
		var zone: String = ZONES[z]
		var last := z == zg
		var dir := signi(zg - z)
		if zone.begins_with("RING_"):
			var k := _ring_of(zone)
			var end: Vector3 = cp["p"] if last else _landing(k)
			out.append_array(_along_ring(k, at, end))
			at = end
		elif zone.begins_with("ACCESS_"):
			var L: WfLine = host.lines[zone]
			var s0 := _s_here(L)
			if z != zi:
				s0 = L.length() if ZONES[z - dir].begins_with("RING_") else float(L.marks["port"])
			var s1 := float(L.marks["hold"])
			if not last:
				s1 = L.length() if ZONES[z + dir].begins_with("RING_") else float(L.marks["port"])
			out.append_array(_along_line(L, s0, s1))
			at = out[-1]
		else:
			var B: WfLine = host.lines["BOARD"]
			var s0 := _s_here(B) if z == zi else B.nearest_s(at)
			var s1: float = B.nearest_s(cp["p"]) if last else B.nearest_s(_junction(_ring_of(ZONES[z + dir])))
			out.append_array(_along_line(B, s0, s1))
			at = out[-1]
		if last:
			break
		z += dir
	return out

static func path_length(pts: Array) -> float:
	var d := 0.0
	for i in range(1, pts.size()):
		d += (pts[i] as Vector3).distance_to(pts[i - 1])
	return d

func choose(i: int) -> void:
	if i >= 0 and i < checkpoints.size() and _available(checkpoints[i]) and not is_done(checkpoints[i]):
		suggested = i
		_refresh()
