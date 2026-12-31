class_name WfWeightLesson
extends RefCounted
## Apparent weight in the spinning ring, tried out: a ball let go beside a "straight down" mark, a walk with and against the spin, and a
## climb past marks at a fraction of the deck's radius. The numbers are the rig's ring rate and floor radius, or read on the visitor's body.

const BALL_RADIUS_M := 0.045
const TRAIL_EVERY_S := 0.05
const BALL_LEAVES_THE_HAND_AFTER_S := 1.6
const MISS_LINE_WIDE_M := 0.03
const MISS_LABEL_ASIDE_M := -0.22
const WALKING_M_S := 0.9
const STEADY_S := 0.6
const IN_WORDS := [[0.52, "a little more than half"], [0.47, "about half"], [0.36, "well under half"], [0.28, "about a third"], [0.20, "about a quarter"], [0.10, "less than a fifth"], [0.04, "less than a tenth"]]
const MARK_COLOR := Color(1.0, 0.72, 0.16)
const TRAIL_COLOR := Color(0.45, 0.80, 1.0)

var host: WfExcursion
var engineer: WfDeckPerson
var props := Node3D.new()
var ball := MeshInstance3D.new()
var plumb := Node3D.new()
var beside := Node3D.new()
var beside_line := MeshInstance3D.new()
var beside_label := Label3D.new()
var trail: Array[MeshInstance3D] = []
var held_at: Vector3
var show_from := {}                      # {at, faces}: where the engineer drops the ball, and waits, out of the visitor's way
var waits_at := {}
var fall: WfSpinFall = null
var tube_marks_m: Array = []
var beat := ""
var complete := false
var why_shown := false
var spin_rad_s := 0.0
var floor_radius_m := 0.0
var standing_g := 0.0
var walked_g := {"with": 0.0, "against": 0.0}
var climbed_g := {}
var _t := 0.0
var _steady_s := {"with": 0.0, "against": 0.0}
var _radius_before := INF
var _seen_from_outside := false

func _init(of: WfExcursion, by: WfDeckPerson, places: Dictionary) -> void:
	host = of
	engineer = by
	var ring: Dictionary = host.dyn["rings"][0]
	spin_rad_s = float(ring["omega_rad_s"])
	floor_radius_m = float(ring["floor_radius_m"])
	tube_marks_m = places["tube_marks_m"]
	held_at = WfLine.g(places["ball_held_at_m"])
	show_from = engineer.stand_in(places, "ball")
	waits_at = engineer.stand_in(places, "weight")
	engineer.pivot.add_child(props)
	_make_ball()
	_make_plumb_mark()
	_make_landing_mark()
	_make_tube_marks()
	props.visible = false

func felt_g(radius_m: float, spinward_m_s := 0.0) -> float:
	return WfFrames.spin_gravity_g(host.dyn, 0, radius_m, spinward_m_s)

func begin() -> void:
	props.visible = true
	_step_up_to_show()

func resume() -> void:
	props.visible = true
	if beat in ["", "steps_up", "hold", "falling", "landed"]:
		_step_up_to_show()

func pause() -> void:
	_put_the_ball_away()
	if beat != "climb":
		props.visible = false

func _step_up_to_show() -> void:
	beat = "steps_up"
	plumb.visible = false
	ball.visible = false
	_clear_trail()
	engineer.walk_to(show_from["at"], show_from["faces"], false)

func _put_the_ball_away() -> void:
	engineer.figure.release("r")
	ball.visible = false
	engineer.walk_to(waits_at["at"], waits_at["faces"], false)
	if _seen_from_outside:
		_seen_from_outside = false
		host.view_out = true

func sends_the_visitor() -> bool:
	return beat == "climb"

func use() -> void:
	match beat:
		"hold": _let_go()
		"landed" when WfAssignments.running("ball"): complete = true
		"landed":
			_put_the_ball_away()
			beat = "walk"
		"walk": _start_climb()
		"climbed": complete = true

func ops() -> void:
	match beat:
		"landed": _hold_the_ball()
		"walk", "climb", "climbed": why_shown = not why_shown

func card() -> Dictionary:
	match beat:
		"steps_up", "hold":
			return {"words": "The turning floor pushes your feet round: that is your weight. I let this ball go. Will it land on the yellow mark?",
				"use": "Drop the ball" if beat == "hold" and _t > BALL_LEAVES_THE_HAND_AFTER_S else ""}
		"falling":
			return {"words": "Watch the mark straight below it."}
		"landed":
			return {"words": "%d cm beside the mark. The ball flew straight on, and the floor turned under it." % roundi(fall.lands_beside_m() * 100.0),
				"use": "Done" if WfAssignments.running("ball") else "Feel it yourself", "ops": "Drop it again"}
		"walk":
			var why := {"words": "Walk along the ring, then back. Against the spin you cancel some of the turning, so you weigh less.",
				"bars": [_bar("Standing", standing_g), _bar("With the spin", walked_g["with"]), _bar("Against it", walked_g["against"])]}
			return _in_one_line(why, "Here you weigh %s." % _share_of_earth(standing_g if standing_g > 0.0 else felt_g(floor_radius_m)), "Go higher")
		"climb":
			var where := "Now up the ladder." if host.move == "WALK" else "Climb on. You weigh %s." % _share_of_earth(felt_g(_radius_now()))
			return _in_one_line({"words": "The nearer to the middle, the smaller the circle you turn on, and the less you weigh.", "bars": _climb_bars()}, where, "")
		"climbed":
			return _in_one_line({"words": "Half the distance to the middle, half the weight.", "bars": _climb_bars()}, "Now %s. In the middle you float." % _share_of_earth(felt_g(_radius_now())), "Got it")
	return {}

## One line and one button; "Why?" opens the drawing with its sentence.
func _in_one_line(why: Dictionary, line: String, go_on: String) -> Dictionary:
	return why.merged({"use": go_on, "ops": "Close why"}) if why_shown else {"words": line, "use": go_on, "ops": "Why?"}

## A weight in everyday words, for instance "about half of what you weigh on Earth".
func _share_of_earth(g: float) -> String:
	for step in IN_WORDS:
		if g >= float(step[0]):
			return "%s of what you weigh on Earth" % step[1]
	return "almost nothing"

func _radius_now() -> float:
	return Vector2(host.actor.global_position.y, host.actor.global_position.z).length()

## What the assignment brought to light, "" before the ball has landed.
func seen() -> String:
	return "The ball landed %d cm beside the mark, not on it." % roundi(fall.lands_beside_m() * 100.0) if fall != null else ""

func _bar(name: String, g: float) -> Array:
	return [name, g / 0.6, "%d %%" % roundi(g * 100.0) if g > 0.0 else "try it", -1.0]

func _climb_bars() -> Array:
	var bars := [_bar("Deck, %s" % _mark_name(floor_radius_m), felt_g(floor_radius_m))]
	for m in tube_marks_m:
		bars.append([_mark_name(m), float(climbed_g.get(m, 0.0)) / 0.6, "%d %%" % roundi(climbed_g[m] * 100.0) if climbed_g.has(m) else "climb", -1.0])
	return bars

func _mark_name(radius_m: float) -> String:
	return "%d m out" % roundi(radius_m)

func step(dt: float) -> void:
	_t += dt
	match beat:
		"steps_up":
			if engineer.arrived():
				_hold_the_ball()
		"falling": _fall()
		"walk": _read_the_walk(dt)
		"climb": _read_the_climb()

# The ball ----------------------------------------------------------------------------------------------------------------------------------

func _hold_the_ball() -> void:
	beat = "hold"
	_t = 0.0
	_seen_from_outside = _seen_from_outside or host.view_out
	host.view_out = false
	host.draw_the_eye_to(held_at.lerp(_mark_below(), 0.45))
	_clear_trail()
	plumb.visible = true
	ball.visible = true
	var palm := engineer.figure.socket("palm_r")
	ball.reparent(palm, false)
	ball.transform = Transform3D(Basis.IDENTITY, Vector3(0.0, 0.0, BALL_RADIUS_M))
	engineer.figure.reach("r", func() -> Transform3D: return _over_the_ball(0.0), WfCrewMotion.Kind.PALM)

func _over_the_ball(raised_m: float) -> Transform3D:
	var up := engineer.up_at(held_at)
	var away := held_at - engineer.here()
	away = (away - up * away.dot(up)).normalized()
	var top := held_at + up * (BALL_RADIUS_M + raised_m)
	var turned := engineer.pivot.global_basis
	return Transform3D(turned * Basis(away.cross(-up), away, -up), engineer.in_world(top))

func _let_go() -> void:
	ball.reparent(props, false)
	ball.transform = Transform3D(Basis.IDENTITY, held_at - engineer.rest)
	fall = WfSpinFall.new(held_at, engineer.centre, Vector3.RIGHT * spin_rad_s * signf(float(host.frames[host.ring_ids[0]]["rate"])),
		Vector2(held_at.y, held_at.z).length() + engineer.height_above_deck_m(held_at) - BALL_RADIUS_M)
	engineer.figure.reach("r", func() -> Transform3D: return _over_the_ball(0.10), WfCrewMotion.Kind.PALM)
	_t = 0.0
	beat = "falling"

func _fall() -> void:
	var now := minf(_t, fall.falls_for_s)
	ball.position = fall.place(now) - engineer.rest
	while trail.size() * TRAIL_EVERY_S < now:
		_leave_a_dot(fall.place(trail.size() * TRAIL_EVERY_S))
	if _t > fall.falls_for_s + 0.4:
		engineer.figure.release("r")
		_show_the_miss()
		beat = "landed"

func _leave_a_dot(at: Vector3) -> void:
	var dot := MeshInstance3D.new()
	var shape := SphereMesh.new()
	shape.radius = 0.014
	shape.height = 0.028
	shape.radial_segments = 8
	shape.rings = 4
	dot.mesh = shape
	dot.material_override = _glow(TRAIL_COLOR)
	dot.position = at - engineer.rest
	props.add_child(dot)
	trail.append(dot)

func _clear_trail() -> void:
	beside.visible = false
	for dot in trail:
		dot.queue_free()
	trail.clear()

func _make_ball() -> void:
	var shape := SphereMesh.new()
	shape.radius = BALL_RADIUS_M
	shape.height = BALL_RADIUS_M * 2.0
	shape.radial_segments = 20
	shape.rings = 10
	ball.mesh = shape
	ball.material_override = WfShipPaint.glowing(Color(0.90, 0.32, 0.12), 0.25, 0.55)
	props.add_child(ball)

func _mark_below() -> Vector3:
	return held_at - engineer.up_at(held_at) * engineer.height_above_deck_m(held_at)

## A ring on the deck straight below the ball and the plumb line up to it.
func _make_plumb_mark() -> void:
	var up := engineer.up_at(held_at)
	var below := _mark_below()
	plumb.transform = Transform3D(Basis(Vector3.RIGHT, up, Vector3.RIGHT.cross(up)), below - engineer.rest)
	var circle := TorusMesh.new()
	circle.inner_radius = 0.075
	circle.outer_radius = 0.10
	circle.rings = 32
	circle.ring_segments = 6
	var on_deck := MeshInstance3D.new()
	on_deck.mesh = circle
	on_deck.position.y = 0.012
	on_deck.material_override = _glow(MARK_COLOR)
	plumb.add_child(on_deck)
	var string := MeshInstance3D.new()
	var thread := CylinderMesh.new()
	thread.top_radius = 0.004
	thread.bottom_radius = 0.004
	thread.height = held_at.distance_to(below)
	thread.radial_segments = 6
	string.mesh = thread
	string.position.y = thread.height * 0.5
	string.material_override = _glow(MARK_COLOR)
	plumb.add_child(string)
	props.add_child(plumb)

## A line on the deck from the mark to where the ball came down, with its length.
func _make_landing_mark() -> void:
	beside_line.material_override = _glow(TRAIL_COLOR)
	beside.add_child(beside_line)
	beside_label.font_size = 64
	beside_label.pixel_size = 0.0016
	beside_label.outline_size = 16
	beside_label.modulate = TRAIL_COLOR
	beside_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	beside.add_child(beside_label)
	beside.visible = false
	props.add_child(beside)

func _show_the_miss() -> void:
	var from := _mark_below()
	var to := fall.landing() - engineer.up_at(fall.landing()) * BALL_RADIUS_M
	var strip := BoxMesh.new()
	strip.size = Vector3(MISS_LINE_WIDE_M, 0.006, from.distance_to(to))
	beside_line.mesh = strip
	var up := engineer.up_at(from)
	var along := (to - from).normalized()
	beside.transform = Transform3D(Basis(up.cross(along), up, along), (from + to) * 0.5 + up * 0.008 - engineer.rest)
	beside_label.text = "%d cm" % roundi(fall.lands_beside_m() * 100.0)
	beside_label.position = Vector3(MISS_LABEL_ASIDE_M, 0.05, 0.0)
	beside.visible = true

# The visitor's own weight -------------------------------------------------------------------------------------------------------------------

func _read_the_walk(dt: float) -> void:
	if host.move != "WALK":
		return
	var body := host.actor
	var sense := signf(float(host.frames[host.ring_ids[0]]["rate"]))
	var spinward := body.linear_velocity.dot(engineer.spinward_at(body.global_position)) * sense
	var radius := Vector2(body.global_position.y, body.global_position.z).length()
	if body.linear_velocity.length() < 0.1:
		standing_g = felt_g(radius)
	for way in ["with", "against"]:
		var walks := spinward > WALKING_M_S if way == "with" else spinward < -WALKING_M_S
		_steady_s[way] = _steady_s[way] + dt if walks else 0.0
		if _steady_s[way] > STEADY_S:
			walked_g[way] = felt_g(radius, spinward)

func _start_climb() -> void:
	beat = "climb"
	plumb.visible = false
	_clear_trail()
	_radius_before = INF

func _read_the_climb() -> void:
	var at := host.actor.global_position
	var radius := Vector2(at.y, at.z).length()
	for m in tube_marks_m:
		if _radius_before > m and radius <= m:
			climbed_g[m] = felt_g(m)
	_radius_before = radius
	if climbed_g.size() == tube_marks_m.size():
		beat = "climbed"

func _make_tube_marks() -> void:
	var tube: Dictionary = host.stages["tube"]
	var foot := WfLine.g(tube["axis_m"][1])
	var out := Vector3(0.0, foot.y, foot.z).normalized()
	var clear: float = tube["clear_radius_m"]
	for m in tube_marks_m:
		var band := MeshInstance3D.new()
		var circle := TorusMesh.new()
		circle.inner_radius = clear - 0.045
		circle.outer_radius = clear - 0.005
		circle.rings = 48
		circle.ring_segments = 6
		band.mesh = circle
		band.material_override = _glow(MARK_COLOR)
		band.transform = Transform3D(Basis(Vector3.RIGHT, -out, Vector3.RIGHT.cross(-out)), Vector3(foot.x, 0.0, 0.0) + out * float(m) - engineer.rest)
		props.add_child(band)

static func _glow(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color = color
	return material
