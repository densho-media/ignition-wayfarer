class_name WfWorker
extends RefCounted
## WF-6 (#90): a generic worker of the twelve going on shift, from ring A's spin gravity through the crew tube and the transfer drum into
## the stationary trunk, where they float free, catch a handhold, recover onto the rail and check in at the trunk work station.
## Presentation and route state only: the motion is the walk's (WfCrewBody, WfFrameField, the drum interlock), every number shown is
## measured on the body or read from the rig's `dynamics` block. The steps survive a perspective switch and a page reload through the
## session (WfSession.worker). SIMULATION_ONLY; the work station's placement at the storeroom port is PROTOTYPE.

const STEPS := ["climb", "drum", "trunk", "float", "catch", "recover", "station"]
const LABELS := {"climb": "climb the crew tube", "drum": "cross the transfer drum", "trunk": "reach the trunk (free fall)",
	"float": "let go and float", "catch": "catch a handhold", "recover": "recover onto the rail", "station": "check in at the work station"}
const PROFILE_BIN_M := 1.0          # the apparent-gravity profile is kept per metre of radius from the spin axis
const STATION_PORT := "Crew_Store_Port"
const STATION_REACH_M := 0.6        # PROTOTYPE: the work station is worked within this distance along the trunk of the port's centre line

var host                            # WfExcursion
var done := {}                      # step -> session clock (s) when it was done
var profile := {}                   # int radius bin -> [r_m, g at rest, g measured with the body's motion, coriolis g]
var catch_rec := {}                 # the last handhold catch: {anchor, speed_m_s, impulse_n_s}
var log_rec := {}                   # the work station's check-in record
var station_x := INF
var station_n := Vector3.ZERO
var marker: Label3D = null

func _init(h) -> void:
	host = h
	var w: Dictionary = WfSession.worker
	done = (w.get("done", {}) as Dictionary).duplicate()
	for k in w.get("profile", {}):
		profile[int(k)] = w["profile"][k]
	catch_rec = (w.get("catch", {}) as Dictionary).duplicate()
	log_rec = (w.get("log", {}) as Dictionary).duplicate()
	for o in host.stages["trunk"]["openings"]:
		if str(o["name"]) == STATION_PORT:
			station_x = float(o["x_m"])
			var th := deg_to_rad(float(o["theta_deg"]))
			station_n = Vector3(0, sin(th), -cos(th))
	if station_x < INF:
		marker = Label3D.new()
		marker.text = "WORK STATION\nstoreroom port"
		marker.font_size = 40
		marker.pixel_size = 0.0025
		marker.modulate = Color(1.0, 0.82, 0.35)
		marker.outline_size = 8
		marker.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		marker.position = Vector3(station_x, 0, 0) + station_n * 0.45
		host.world.add_child(marker)

func is_done(step: String) -> bool:
	return done.has(step)

func mark(step: String) -> void:
	if done.has(step):
		return
	done[step] = snappedf(WfSession.clock_s, 0.01)
	host._log("worker", {"step": step, "clock_s": done[step]})
	save()

func next_step() -> String:
	for s in STEPS:
		if not done.has(s):
			return s
	return ""

func complete() -> bool:
	return next_step() == ""

func save() -> void:
	var p := {}
	for k in profile:
		p[str(k)] = profile[k]
	WfSession.worker = {"done": done, "profile": p, "catch": catch_rec, "log": log_rec}

## Apparent gravity at the body now: the frame's field at rest there (the spin's centripetal part and the ship's acceleration), and the
## Coriolis part of the body's own motion. Both from the walk's WfFrameField, nothing computed here.
func g_rest() -> float:
	return host.field.g_of(host.field.eval(WfFrames.from_vec(host.actor.global_position), WfFrames.v3(0, 0, 0)))

func g_coriolis() -> float:
	var v: Vector3 = host.actor.linear_velocity
	if not host.field.ring_zone():
		return 0.0
	return host.field.g_of(WfFrames.mul(WfFrames.cross(host.field.w, WfFrames.from_vec(v)), 2.0))

func radius_m() -> float:
	var p: Vector3 = host.actor.global_position
	return Vector2(p.y, p.z).length()

func spin_rpm() -> float:
	var w = host.field.w
	return absf(float(w[0])) * 60.0 / TAU

## Called every physics step by the walk.
func step() -> void:
	var r := radius_m()
	var bin := int(floor(r / PROFILE_BIN_M))
	var g := g_rest()
	var gc := g_coriolis()
	var rec: Array = profile.get(bin, [])
	if rec.is_empty() or absf(r - (bin + 0.5) * PROFILE_BIN_M) < absf(float(rec[0]) - (bin + 0.5) * PROFILE_BIN_M):
		profile[bin] = [snappedf(r, 0.01), snappedf(g, 0.0001), snappedf(host.actor.field_now.length() / 9.80665, 0.0001), snappedf(gc, 0.0001)]
	var w: String = host.where()
	if host.move == "LINE" and host.line.zone == "RING_A" and host.ls < float(host.line.marks["run"]) - 0.05:
		mark("climb")
	if is_done("climb") and host.move == "LINE" and host.line.zone == "RING_A" and host.ls <= float(host.line.marks["port"]) + 1e-6 \
			and host.drum[0]["mode"] == "DESPUN":
		mark("drum")
	if is_done("drum") and host.move == "LINE" and host.line.id == "BOARD" and w == "trunk":
		mark("trunk")
	if host.move == "FLOAT" and is_done("trunk"):
		mark("float")

func on_catch(anchor: String, speed: float, impulse: float) -> void:
	catch_rec = {"anchor": anchor, "speed_m_s": snappedf(speed, 0.001), "impulse_n_s": snappedf(impulse, 0.01), "clock_s": snappedf(WfSession.clock_s, 0.01)}
	if is_done("float") and speed > 0.02:
		mark("catch")
	save()

func on_recover() -> void:
	if is_done("catch"):
		mark("recover")

## The work station: within reach along the trunk of the storeroom port, holding on (a rail on the line, or a gripped handhold).
func station_in_reach() -> bool:
	if station_x == INF:
		return false
	var held: bool = (host.move == "LINE" and host.line.id == "BOARD" and absf(host.lv) < 1e-6) or (host.move == "FLOAT" and host.actor.grip != null)
	return held and absf(host.actor.global_position.x - station_x) <= STATION_REACH_M

func use_station() -> String:
	var rows: Array = profile_rows()
	log_rec = {"clock_s": snappedf(WfSession.clock_s, 0.01), "mode": host.ctl.mode, "ring_rpm": snappedf(absf(host.ctl.omega_now(0)) * 60.0 / TAU, 0.01),
		"drums": [host.drum[0]["mode"], host.drum[1]["mode"]], "profile": rows, "catch": catch_rec}
	mark("station")
	save()
	var parts: Array = []
	for r in rows:
		parts.append("%.0f m %.2f g" % [r[0], r[1]])
	return "WORK STATION (storeroom port): checked in at ship time %s. Mode %s, rings %.1f rpm, drums A %s and B %s. Your transfer: %s.%s" % [
		WfSession.clock_text(), host.ctl.mode, log_rec["ring_rpm"], host.drum[0]["mode"], host.drum[1]["mode"], ", ".join(parts), WfInspection.station_text()]

## A few points of the measured profile, deck to trunk: [radius m, g at rest].
func profile_rows() -> Array:
	var keys := profile.keys()
	keys.sort()
	var out: Array = []
	if keys.is_empty():
		return out
	var picks := [keys[-1]]
	for target in [20.0, 10.0, 2.0]:
		var best = null
		for k in keys:
			if best == null or absf(float(profile[k][0]) - target) < absf(float(profile[best][0]) - target):
				best = k
		if not best in picks:
			picks.append(best)
	if not keys[0] in picks:
		picks.append(keys[0])
	for k in picks:
		out.append([float(profile[k][0]), float(profile[k][1])])
	return out

## The worker's line of the goal panel: what is next and what the body feels here.
func goal_text() -> String:
	var r := radius_m()
	var here := "Apparent gravity %.2f g at %.1f m from the spin axis" % [g_rest(), r]
	if host.field.ring_zone() and spin_rpm() > 0.01:
		here += " (from the ring's spin, %.1f rpm)" % spin_rpm()
		var gc := g_coriolis()
		if gc > 0.005:
			here += "; moving adds %.2f g of Coriolis push sideways" % gc
	else:
		here += " (stationary trunk: free fall, nothing presses you anywhere)"
	var nxt := next_step()
	var mv := "%s/%s" % [host.key("player.move_forward"), host.key("player.move_back")]
	var todo := ""
	match nxt:
		"climb":
			todo = "Go on shift in the spine: at the landing well face the ladder, press %s and climb (%s: forward climbs). Watch the gravity fall as you rise." % [host.key("exc.use"), mv]
		"drum":
			todo = "Climb to the transfer drum's restraint, press %s: the drum despins from the ring to the stationary spine. Then pull yourself out through the port (%s)." % [host.key("exc.use"), mv]
		"trunk":
			todo = "Pull yourself out of the despun drum through the spine port into the trunk (%s)." % mv
		"float":
			todo = "In the trunk, let go: %s pushes you off the rail along your view. Nothing then slows you." % host.key("exc.jump")
		"catch":
			todo = "Drifting: catch a handrail within reach with %s before you hit a hatch frame." % host.key("exc.use") if host.move == "FLOAT" and host.actor.grip == null \
				else "Push off again (%s) and catch a rail while you drift (%s)." % [host.key("exc.jump"), host.key("exc.use")]
		"recover":
			todo = "Holding the rail. %s: the hands bring you back onto the trunk's line." % host.key("exc.use")
		"station":
			todo = "Float to the work station at the storeroom port (yellow tag), stop there holding on and press %s." % host.key("exc.use")
		"":
			if not WfInspection.selected():
				todo = "SHIFT CHECK-IN DONE. Use at the work station again to take today's inspection outside (WF-7). The ladder leads back down to the ring."
			else:
				todo = "SHIFT CHECK-IN DONE. The ladder leads back down to the ring; Outside steps out of the ship."
	return "WORKER SHIFT %d/%d. %s\n%s." % [done.size(), STEPS.size(), todo, here]

func lines() -> Array:
	var out: Array = []
	for s in STEPS:
		out.append("%s %s" % ["[x]" if done.has(s) else "[ ]", LABELS[s]])
	return out

func next_lines() -> Array:
	var open := STEPS.filter(func(s): return not done.has(s))
	if open.is_empty():
		return ["[x] Ring work: all %d steps" % STEPS.size()]
	return ["[ ] %s (ring work %d/%d)" % [LABELS[open[0]], STEPS.size() - open.size(), STEPS.size()]]

func record() -> Dictionary:
	var p := {}
	for k in profile:
		p[str(k)] = profile[k]
	return {"done": done.keys(), "next": next_step(), "g": snappedf(g_rest(), 0.0001), "r_m": snappedf(radius_m(), 0.01),
		"coriolis_g": snappedf(g_coriolis(), 0.0001), "profile": p, "catch": catch_rec, "log": log_rec,
		"station_in_reach": station_in_reach()}
