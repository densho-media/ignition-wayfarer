extends WfSenseRoom
## Signal room: a blade stops cooling, and the visitor asks the Earth. How long the light takes from where the ship stands is reckoned by the ship's
## own voyage model, how long the blade lasts comes from the helm's exercises. Far out the blade cannot wait.

const FAULT := "blade"
const SHORT_NAMES := {"LUNA_YARD": "Moon"}
const EARTH := 0.0
const SHIP := 1.0
const SHIP_SECONDS_A_SECOND := 8.0
const SHORT_WAIT_S := 20.0              # a shorter wait passes second by second
const SPARK_M := 0.035
const WORDS_OVER_THE_LINE_M := 0.20
const WORDS_STAY_WITHIN := Vector2(0.18, 0.82)      # of the way, clear of the Earth and the ship
const SHIP_IN_VIEW := 0.85

var places: Array = []                  # of {"id", "name", "light_s"}, the nearest first
var fault := {}
var here := 0
var been := {}                          # place id -> "earth" or "alone"
var waited_s := 0.0
var _spark: MeshInstance3D
var _words: Label3D
var _earth: Vector3
var _ship: Vector3

func _init() -> void:
	super()
	name = "Signal room"
	icon = "dish"
	pack = "RB_SIGNAL_ROOM"
	stands_at = "Signal_Key"
	reach_m = 1.95

func first_beat() -> String:
	_reckon_the_light()
	return "where"

func furnish() -> void:
	_earth = stage.middle_of(stage.part_of.call("Way_Earth"))
	_ship = stage.middle_of(stage.part_of.call("Way_Ship"))
	_spark = stage.shape(WfSenseStage.ball(SPARK_M), WfSenseStage.MARK_INK)
	_words = stage.words(Vector3.ZERO, WfSenseStage.MARK_INK)
	put_away()

func _reckon_the_light() -> void:
	var exercise: Dictionary = WfPracticeVoyage.load_exercises()["delay"]
	fault = exercise["faults"].filter(func(f): return f["id"] == FAULT)[0]
	var voyage: WfVoyage = WfSession.flight if WfSession.flight is WfVoyage else WfVoyage.new().setup(WfVoyage.load_voyage())
	places.clear()
	for id in exercise["places"]:
		places.append({"id": id, "name": SHORT_NAMES.get(id, voyage.destinations[id]["name"]), "light_s": WfCoursePlan.light_time_s(voyage, id, voyage.t)})
	places.sort_custom(func(a, b): return a["light_s"] < b["light_s"])

func put_away() -> void:
	_spark.visible = false
	_words.visible = false

## On the wall between the Earth and the ship, 0 to 1, a little proud of the line.
func on_the_way(share: float, over_m := 0.0) -> Vector3:
	var u := minf(_earth.x, _ship.x) - SPARK_M
	return stage.at(u, lerpf(stage.height_of(_earth), stage.height_of(_ship), share) + over_m, lerpf(stage.along_of(_earth), stage.along_of(_ship), share))

func answer_after_s(place := here) -> float:
	return 2.0 * float(places[place]["light_s"])

func answers_in_time(place := here) -> bool:
	return answer_after_s(place) <= float(fault["limit_s"])

func shown() -> Dictionary:
	match beat:
		"where":
			return {"head": name, "said": "Light carries your words. Where is the ship?", "picture": WfSenseWayPicture.new(self), "choices": range(places.size()).map(_place_choice)}
		"alarm":
			return {"use": "Ask the Earth", "does": ask}
		"waiting":
			return {"use": "Decide here", "does": decide.bind("alone")}
	return {"head": _heading(), "said": _lesson(), "picture": WfSenseWayPicture.new(self), "choices": [
		main_choice("Next: %s" % places[_next()]["name"], "course", stand_at.bind(_next())), choice("Other place", "map", go_to.bind("where"))]}

func _place_choice(i: int) -> Array:
	var tone := WfMenuPlace.Tone.ON if i == _next() else WfMenuPlace.Tone.PLAIN
	return choice(("✓ " if been.has(places[i]["id"]) else "") + places[i]["name"], "dish", stand_at.bind(i), tone, "", "light: " + WfDelayExercise.span(places[i]["light_s"]))

func _next() -> int:
	for i in range(places.size()):
		if not been.has(places[i]["id"]):
			return i
	return (here + 1) % places.size()

func _heading() -> String:
	return "The Earth answered in time" if beat == "earth" else "You decided alone" if beat == "alone" else "The blade could not wait"

func _lesson() -> String:
	var times := "The blade lasts %s, the answer takes %s." % [WfDelayExercise.span(fault["limit_s"]), WfDelayExercise.span(answer_after_s())]
	match beat:
		"earth": return "%s So near, you can ask." % times
		"alone" when answers_in_time(): return "%s Here you could have asked." % times
		"alone": return "%s Nothing outruns light. Far out, the ship decides." % times
	return "%s The engine shut itself off. Far out, the ship decides." % times

func stand_at(place: int) -> void:
	here = place
	waited_s = 0.0
	_carry_the_spark_to(SHIP)
	_spark.visible = true
	_words.visible = true
	_words.text = "%s\na blade stops cooling" % places[here]["name"]
	stage.look_at_place(on_the_way(SHIP_IN_VIEW))
	go_to("alarm")

func ask() -> void:
	stage.look_at_place(on_the_way(0.5))
	go_to("waiting")

func decide(how: String) -> void:
	been[places[here]["id"]] = how
	put_away()
	go_to(how)

func _carry_the_spark_to(share: float) -> void:
	_spark.position = on_the_way(share)
	_words.position = on_the_way(clampf(share, WORDS_STAY_WITHIN.x, WORDS_STAY_WITHIN.y), WORDS_OVER_THE_LINE_M)

func way_done() -> float:
	return minf(waited_s / answer_after_s(), 1.0)

func step(dt: float) -> void:
	if beat != "waiting":
		return
	waited_s += dt * (1.0 if answer_after_s() < SHORT_WAIT_S else SHIP_SECONDS_A_SECOND)
	_carry_the_spark_to(absf(1.0 - 2.0 * way_done()))
	if answer_after_s() >= SHORT_WAIT_S and not WfMachineLook.is_calm():
		stage.look_at_place(_spark.position)
	_words.text = "Blade: %s left" % WfDelayExercise.span(maxf(float(fault["limit_s"]) - waited_s, 0.0))
	if way_done() >= 1.0:
		decide("earth")
	elif waited_s >= float(fault["limit_s"]):
		decide("late")
