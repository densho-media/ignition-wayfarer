class_name WfWorkerCheck
extends RefCounted
## WF-6 (#90) headless check (-- --check-worker): the generic worker's route on the default ring A start, driven through the player's own
## inputs: the touch buttons' actions (WfInput.trigger, the InputEventAction a touch button sends), the bound desktop keys (key events
## from the player's bindings) and the move command, never by moving the body. It asserts the physical promises: apparent gravity falls
## from about 0.50 g on the deck to free fall in the trunk in proportion to the radius (w^2 r), a body let go in the trunk keeps a constant
## velocity (no field, no input changes it), a caught handhold stops it, the hands bring it back onto the rail without a jump, the work
## station answers only while the worker holds on, and the steps and the rings' phase carry the session's state. Prints one
## WF_GODOT_WORKER line and quits.

var h: WfExcursion
var fails: Array = []
var notes := {}
var t0 := 0
var ex := WfExcursionCheck.new()

func run(host: WfExcursion) -> void:
	h = host
	ex.h = host
	t0 = Time.get_ticks_msec()
	await _ticks(30)
	var W := h.worker
	if W == null:
		fail("the default ring start has no worker route")
		return _end()
	if h.move != "WALK" or h.walk_zone != "RING_A":
		fail("the worker does not start on ring A's deck")
	notes["g_deck"] = snappedf(W.g_rest(), 0.001)
	if absf(W.g_rest() - 0.5) > 0.03:
		fail("apparent gravity on the deck %.3f g, not about 0.50 g" % W.g_rest())
	# the rings' phase follows the session clock (continuity across perspectives)
	var f: Dictionary = h.frames[h.ring_ids[0]]
	var want := fposmod(float(f["rate"]) * WfSession.clock_s, TAU)
	notes["ring_phase_err_rad"] = snappedf(absf(wrapf(float(f["angle"]) - want, -PI, PI)), 0.0001)
	if absf(wrapf(float(f["angle"]) - want, -PI, PI)) > 0.02:
		fail("ring A's phase %.3f rad does not follow the session clock (%.3f rad)" % [f["angle"], want])
	# 1. the ladder: Use (touch button), then forward (the real move action) climbs to the drum's restraint
	if not await press("exc.use", true):
		pass
	if h.move != "LINE" or h.line.id != "ACCESS_A":
		fail("Use at the landing did not take the ladder (%s %s)" % [h.move, h.line.id if h.line != null else ""])
		return _end()
	var hold: float = h.line.marks["hold"]
	WfInput.set_virtual("player.move_forward", 1.0)      # the touch stick pushed up
	var cor := 0.0
	for i in 60 * 240:
		await _ticks(1)
		cor = maxf(cor, W.g_coriolis())
		if absf(h.ls - hold) < 1e-6 and absf(h.lv) < 1e-9:
			break
	WfInput.set_virtual("player.move_forward", 0.0)
	notes["climb"] = {"at_hold": absf(h.ls - hold) < 1e-6, "coriolis_max_g": snappedf(cor, 0.0001), "wall_s": _wall()}
	if absf(h.ls - hold) > 1e-6:
		fail("forward did not climb to the drum's restraint (s %.2f, hold %.2f)" % [h.ls, hold])
		return _end()
	if cor < 0.01:
		fail("climbing showed no Coriolis push (%.4f g)" % cor)
	# 2. the drum despins to the spine (desktop key E)
	await key("exc.use")
	if not await ex.wait_until(func(): return h.drum[0]["mode"] == "DESPUN" and h.closures[h._port_gate(0)]["value"] >= 1.0, 30.0, "drum A despun and the port open"):
		return _end()
	# 3. out through the port into the trunk: forward keeps the climbing direction (smaller s) onto the boarding line
	ex.face(-h.line.tangent(h.ls))          # the worker looks up the drum toward the port: forward pulls the way they look
	WfInput.set_virtual("player.move_forward", 1.0)      # the touch stick pushed up
	for i in 60 * 60:
		await _ticks(1)
		if h.line.id == "BOARD":
			break
	WfInput.set_virtual("player.move_forward", 0.0)
	await _ticks(30)
	if h.line.id != "BOARD" or h.where() != "trunk":
		fail("the worker did not reach the trunk (%s, %s)" % [h.line.id, h.where()])
		return _end()
	# the measured profile: g proportional to the radius, deck to trunk
	var prof: Array = []
	var ratio_min := INF
	var ratio_max := 0.0
	for k in W.profile:
		var r: Array = W.profile[k]
		prof.append([r[0], r[1]])
		if float(r[0]) > 2.5:
			var q := float(r[1]) / float(r[0])
			ratio_min = minf(ratio_min, q)
			ratio_max = maxf(ratio_max, q)
	prof.sort_custom(func(a, b): return a[0] < b[0])
	notes["profile"] = prof
	var w: float = h.dyn["rings"][0]["omega_rad_s"]
	var expect: float = w * w / float(h.dyn["standard_gravity_m_s2"])
	notes["g_per_m"] = {"measured": [snappedf(ratio_min, 0.00001), snappedf(ratio_max, 0.00001)], "w2_over_g0": snappedf(expect, 0.00001)}
	if prof.size() < 20:
		fail("the gravity profile has %d radius bins (deck to trunk)" % prof.size())
	if ratio_min == INF or absf(ratio_min - expect) > expect * 0.02 or absf(ratio_max - expect) > expect * 0.02:
		fail("apparent gravity is not w^2 r along the tube (%.5f..%.5f g/m, want %.5f)" % [ratio_min, ratio_max, expect])
	if absf(W.g_rest()) > 1e-6:
		fail("the trunk is not in free fall (%.4f g)" % W.g_rest())
	# 4. forward along the trunk to between hatch frames 2 and 3, then let go facing forward (touch button "Let go")
	var B: WfLine = h.lines["BOARD"]
	await ex.line_to(B.nearest_s(Vector3(73.4, 0, 0)))
	ex.face(-B.tangent(h.ls))
	if h.float_push_label() != "Let go":
		fail("no Let go offered on the trunk rail (%s)" % h.float_push_label())
	await press("exc.jump", true)
	if h.move != "FLOAT":
		fail("Let go did not float the worker (%s)" % h.move)
		return _end()
	await _ticks(5)
	var p0 := h.actor.global_position
	var v0 := h.actor.linear_velocity
	await _ticks(60)
	var p1 := h.actor.global_position
	var drift_err := (p1 - p0 - v0).length()
	notes["float"] = {"v_m_s": snappedf(v0.length(), 0.001), "drift_err_m": snappedf(drift_err, 0.0001), "dv_m_s": snappedf((h.actor.linear_velocity - v0).length(), 0.0001)}
	if absf(v0.length() - WfExcursion.FLOAT_PUSH_DV) > 0.02:
		fail("let go at %.3f m/s, not the push %.2f" % [v0.length(), WfExcursion.FLOAT_PUSH_DV])
	if drift_err > 0.005 or (h.actor.linear_velocity - v0).length() > 0.002:
		fail("the free body did not keep its velocity (%.4f m off, dv %.4f)" % [drift_err, (h.actor.linear_velocity - v0).length()])
	# the move keys give no thrust
	Input.action_press("player.move_back")
	await _ticks(30)
	Input.action_release("player.move_back")
	if (h.actor.linear_velocity - v0).length() > 0.002:
		fail("a move key changed the free body's velocity")
	# 5. catch a rail (desktop key E): the grip stops the body
	await key("exc.use")
	await _ticks(10)
	notes["catch"] = W.catch_rec.duplicate()
	if h.actor.grip == null or h.actor.linear_velocity.length() > 0.01:
		fail("catching a rail did not stop the worker (grip %s, %.3f m/s)" % [h.actor.grip != null, h.actor.linear_velocity.length()])
	# push off again (desktop key Space) and catch again after a second: the drill repeats
	await key("exc.jump")
	await _ticks(60)
	if h.actor.grip != null or h.actor.linear_velocity.length() < 0.3:
		fail("push off a held rail did not move the worker (%.3f m/s)" % h.actor.linear_velocity.length())
	# drifting near the axis a rail may be just out of reach (0.75 m): the worker reaches out again until one is in reach
	var tries := 0
	for i in 12:
		tries += 1
		await press("exc.use", true)
		await _ticks(10)
		if h.actor.grip != null:
			break
	notes["second_catch_tries"] = tries
	if h.actor.grip == null:
		var dmin := INF
		for hh in h.handholds:
			dmin = minf(dmin, h.actor.global_position.distance_to(hh.anchor_near(h.actor.global_position)))
		fail("the second catch did not hold (at %s, nearest rail %.3f m, said '%s')" % [h.actor.global_position, dmin, h.refusal])
	# 6. recover onto the rail (touch Use): the hands draw the body back to the line at its pace
	await press("exc.use", true)
	if h.move != "LINE":
		fail("Use while holding did not return the worker to the rail (%s)" % h.move)
		return _end()
	await _ticks(240)
	var on_line := h.actor.global_position.distance_to(h.line.at(h.ls)[0])
	notes["recover_offset_m"] = snappedf(on_line, 0.001)
	if on_line > 0.05:
		fail("after recovery the body is %.3f m off the rail's line" % on_line)
	# 7. the work station at the storeroom port: line there, stop, Use
	await ex.line_to(B.nearest_s(Vector3(W.station_x, 0, 0)))
	if not W.station_in_reach():
		fail("the work station is not in reach at the storeroom port (x %.2f, station %.2f)" % [h.actor.global_position.x, W.station_x])
	elif h.use_label() != "Use · work station":
		fail("the Use button does not offer the work station (%s)" % h.use_label())
	await press("exc.use", true)
	notes["log"] = W.log_rec.duplicate()
	if not W.complete():
		fail("the shift is incomplete: next %s, done %s" % [W.next_step(), W.done.keys()])
	# 8. the ending: the whole ship from outside, then back inside
	await _ticks(180)
	if h.ending.showing != "shift" or h.ending.remote_camera().is_empty():
		fail("the finished shift does not show the ship from outside")
	await press("exc.ops", true)
	if h.ending.showing != "" or h.use_label() != "Use · select inspection":
		fail("the ending does not lead back inside (%s)" % h.use_label())
	# state continuity: the session holds every step and the profile
	var sw: Dictionary = WfSession.worker
	if (sw.get("done", {}) as Dictionary).size() != WfWorker.STEPS.size() or (sw.get("profile", {}) as Dictionary).size() != W.profile.size():
		fail("the session does not hold the worker's state (%s)" % [(sw.get("done", {}) as Dictionary).keys()])
	var again := WfWorker.new(h)
	if not again.complete() or again.profile.size() != W.profile.size():
		fail("a new worker (a perspective switch) does not resume from the session (%s)" % [again.done.keys()])
	if again.marker != null:
		again.marker.queue_free()
	_end()

func _end() -> void:
	if h.max_jump > WfExcursionCheck.MAX_JUMP_M:
		fail("the body jumped %.3f m beyond its own motion in one step (%s)" % [h.max_jump, h.max_jump_at])
	var out := {"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes, "max_jump_m": snappedf(h.max_jump, 0.0001),
		"steps": h.worker.done.keys() if h.worker != null else [], "wall_s": _wall(), "physics_frames": Engine.get_physics_frames()}
	print("WF_GODOT_WORKER " + JSON.stringify(out))
	h.get_tree().quit(0 if fails.is_empty() else 1)

func _wall() -> float:
	return snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)

func _ticks(n: int) -> void:
	for i in n:
		await h.get_tree().physics_frame

## A touch button's press (WfInput.trigger: the InputEventAction the button sends), then a few frames for the handler.
func press(id: String, _touch := true) -> bool:
	var ok := WfInput.trigger(id)
	if not ok:
		fail("the %s button could not be pressed" % id)
	await _ticks(3)
	return ok

## The desktop key bound to the action (the player's own binding), pressed and released.
func key(id: String) -> void:
	var evs: Array = WfInput.events_of(id).filter(func(d): return str(d.get("t", "")) == "key")
	if evs.is_empty() and WfInput.essential(id):
		# CTRL-001 asks an essential action's key at the first visit (no silent defaults): answer the setup with its suggested key
		var sug: Array = WfInput.action(id).get("keys", [])
		if not sug.is_empty():
			WfInput.assign(id, {"t": "key", "k": int(sug[0])})
			notes["setup_" + id] = "assigned the suggested key, as the first-visit setup does"
		evs = WfInput.events_of(id).filter(func(d): return str(d.get("t", "")) == "key")
	if evs.is_empty():
		fail("no desktop key is bound to %s" % id)
		return
	notes["key_" + id] = WfInput.describe(evs[0])
	for down in [true, false]:
		var e: InputEventKey = WfInput.to_event(evs[0])
		e.pressed = down
		Input.parse_input_event(e)
		await _ticks(1)
	await _ticks(2)

func fail(s: String) -> void:
	fails.append(s)
	push_warning("WORKER check: " + s)
