extends WfSenseRoom
## Spin lab: guess where a ball lands, let it go, and see that it misses the plumb line because the floor turns on under it.

const HEIGHTS_M := {"Overhead": 2.0, "Hand high": 1.2, "Knee high": 0.6}
const BALL_M := 0.045
const JAW_TO_ARM_END_M := 0.075         # the arm reaches out to the middle of its ring of this radius
const JAW_ABOVE_BALL_M := 0.055
const TRAIL_EVERY_S := 0.05
const STAYS_IN_VIEW_S := 0.5
const HELD_VIEW := 0.95                  # share of the height the eye is drawn to
const FALL_VIEW := 0.25
const WORDS_BESIDE_M := 0.25
const DECK_STRIP_M := 0.012
const SIDES := {-1: "to the left", 0: "straight below", 1: "to the right"}

var height := "Overhead"
var guessed := 0
var misses_m := {}                      # height -> how far beside the line, to the right positive
var fall: WfSpinFall
var _t := 0.0
var _drop_u := 0.0
var _drop_along := 0.0
var _arm: MeshInstance3D
var _arm_rest: Vector3
var _arm_built_m := 0.0
var _ball: MeshInstance3D
var _line: MeshInstance3D
var _miss: MeshInstance3D
var _miss_words: Label3D
var _trail: Array[MeshInstance3D] = []

func _init() -> void:
	super()
	name = "Spin lab"
	icon = "ball"
	pack = "RB_SPIN_LAB"
	stands_at = "Drop_Stand"
	reach_m = 2.3
	steps_back_m = 1.7

func first_beat() -> String:
	return "guess"

func furnish() -> void:
	_arm = stage.part_of.call("Drop_Arm")
	var box := stage.global_transform.affine_inverse() * _arm.global_transform * _arm.get_aabb()
	_arm_rest = _arm.position
	_drop_u = box.position.x + JAW_TO_ARM_END_M
	_drop_along = stage.along_of(box.get_center())
	_arm_built_m = stage.height_of(box.get_center()) - JAW_ABOVE_BALL_M
	_ball = stage.shape(WfSenseStage.ball(BALL_M), Color.WHITE)
	_ball.material_override = WfShipPaint.glowing(Color(0.90, 0.32, 0.12), 0.25, 0.55)
	_line = stage.shape(BoxMesh.new(), WfSenseStage.MARK_INK)
	_miss = stage.shape(BoxMesh.new(), WfSenseStage.TRAIL_INK)
	_miss_words = stage.words(Vector3.ZERO, WfSenseStage.TRAIL_INK)
	put_away()

func put_away() -> void:
	for thing in [_ball, _line, _miss, _miss_words]:
		thing.visible = false
	_clear_the_trail()

func held_at(of_height := height) -> Vector3:
	return stage.at(_drop_u, HEIGHTS_M[of_height], _drop_along)

func reckon(of_height: String) -> WfSpinFall:
	return WfSpinFall.new(held_at(of_height), stage.on_the_axis(), stage.spin_rad_s(), stage.floor_radius_m - BALL_M)

func lands_right_m(of_fall: WfSpinFall) -> float:
	return -of_fall.lands_beside_m() * signf(stage.along_of(of_fall.landing()) - _drop_along)

func shown() -> Dictionary:
	match beat:
		"guess":
			return {"head": name, "said": "A ball hangs over the line. Let go, and where does it land?", "picture": WfSenseGuessPicture.new(), "choices": [
				choice("Left", "ball", guess.bind(-1), WfMenuPlace.Tone.PLAIN, "-1"), choice("Below", "ball", guess.bind(0), WfMenuPlace.Tone.ON, "0"),
				choice("Right", "ball", guess.bind(1), WfMenuPlace.Tone.PLAIN, "1")]}
		"held":
			return {"use": "Let the ball go", "does": let_go}
		"falling":
			return {"use": "Watch the line", "does": func(): pass}
		"landed":
			return {"use": "Why there?", "does": go_to.bind("why")}
	return {"head": "%d cm beside the line" % roundi(absf(misses_m[height]) * 100.0), "said": _verdict() + " The ball flies straight. The floor goes round.",
		"picture": WfSenseSpinPicture.new(fall, stage), "choices": HEIGHTS_M.keys().map(_height_choice)}

func _verdict() -> String:
	if height != "Overhead":
		return "A shorter fall gives the floor less time."
	return "You were right." if signi(roundi(misses_m[height] * 100.0)) == guessed else "You said %s." % SIDES[guessed]

func _height_choice(of_height: String) -> Array:
	var next: bool = of_height == _next_height()
	return choice(of_height, "ball", drop_from.bind(of_height), WfMenuPlace.Tone.MAIN if next else WfMenuPlace.Tone.PLAIN, "",
		"%d cm beside" % roundi(absf(misses_m[of_height]) * 100.0) if misses_m.has(of_height) else "try it")

func _next_height() -> String:
	var untried := HEIGHTS_M.keys().filter(func(h): return not misses_m.has(h))
	return height if untried.is_empty() else untried[0]

func guess(side: int) -> void:
	guessed = side
	drop_from("Overhead")

func drop_from(of_height: String) -> void:
	height = of_height
	put_away()
	_arm.position = _arm_rest + _arm.get_parent_node_3d().global_basis.inverse() * (stage.global_basis * (held_at() - stage.at(_drop_u, _arm_built_m, _drop_along)))
	_ball.position = held_at()
	_ball.visible = true
	_hang_the_line()
	stage.look_at_place(stage.at(_drop_u, HEIGHTS_M[height] * HELD_VIEW, _drop_along))
	go_to("held")

func let_go() -> void:
	fall = reckon(height)
	_t = 0.0
	stage.look_at_place(stage.at(_drop_u, HEIGHTS_M[height] * FALL_VIEW, _drop_along))
	go_to("falling")

func step(dt: float) -> void:
	if beat != "falling":
		return
	_t += dt
	var flown := minf(_t, fall.falls_for_s)
	_ball.position = fall.place(flown)
	while _trail.size() * TRAIL_EVERY_S < flown:
		_trail.append(stage.shape(WfSenseStage.ball(0.013), WfSenseStage.TRAIL_INK, fall.place(_trail.size() * TRAIL_EVERY_S)))
	if _t > fall.falls_for_s + STAYS_IN_VIEW_S:
		misses_m[height] = lands_right_m(fall)
		_show_the_miss()
		go_to("landed")

func _clear_the_trail() -> void:
	for dot in _trail:
		dot.queue_free()
	_trail.clear()

func _hang_the_line() -> void:
	var tall: float = HEIGHTS_M[height] - BALL_M
	(_line.mesh as BoxMesh).size = Vector3(0.006, tall, 0.006)
	_line.position = stage.at(_drop_u, tall * 0.5, _drop_along)
	_line.visible = true

func _show_the_miss() -> void:
	var landed_along := stage.along_of(fall.landing())
	(_miss.mesh as BoxMesh).size = Vector3(0.03, 0.006, absf(landed_along - _drop_along))
	_miss.position = stage.at(_drop_u, DECK_STRIP_M, (landed_along + _drop_along) * 0.5)
	_miss_words.text = "%d cm" % roundi(fall.lands_beside_m() * 100.0)
	_miss_words.position = stage.at(_drop_u, 0.12, _drop_along + signf(_drop_along - landed_along) * WORDS_BESIDE_M)
	_miss.visible = true
	_miss_words.visible = true
