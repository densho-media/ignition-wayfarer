class_name WfDustExercise
extends WfFlightExercise
## A grain of dust (#253): the visitor sets how fast it meets the Bow Shield. Its energy is physics; what the wall does is said only as far as
## walls have been tested (lab/studies/dust-shield-validity). Grain, flash and slow motion are illustrative.

const SHOWN_FOR_S := 4.2
const HITS_AT_SHARE := 0.5
const STRIKES := Vector3(178.0, 6.0, 9.0)
const COMES_FROM_M := 26.0
const EYE := Vector3(214.0, 17.0, 33.0)
const EYE_ON_AN_UPRIGHT_PHONE := Vector3(232.0, 22.0, 46.0)
const LOOKS_AT := Vector3(182.0, 2.0, 5.0)
const TRAIL_M := 5.0
const TRAIL_RADIUS_M := 0.05
const LARGEST_FLASH_M := 3.2
const FLASH_FADES_SHARE := 0.42
const FLASH_COLOR := Color(1.0, 0.93, 0.82)

var _grain := MeshInstance3D.new()
var _flash := MeshInstance3D.new()
var _light := OmniLight3D.new()
var _flash_surface := StandardMaterial3D.new()

func _init() -> void:
	var trail := CylinderMesh.new()
	trail.top_radius = TRAIL_RADIUS_M
	trail.bottom_radius = TRAIL_RADIUS_M
	trail.height = TRAIL_M
	_grain.mesh = trail
	_grain.rotation.z = PI * 0.5
	var bright := StandardMaterial3D.new()
	bright.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	bright.albedo_color = FLASH_COLOR
	_grain.material_override = bright
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	_flash.mesh = ball
	_flash_surface.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_flash_surface.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_flash_surface.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_flash.material_override = _flash_surface
	_flash.position = STRIKES
	_light.position = STRIKES + Vector3(4.0, 0.0, 0.0)
	_light.light_color = FLASH_COLOR
	for shown: Node3D in [_grain, _flash, _light]:
		shown.visible = false
		add_child(shown)

func _options() -> int:
	return (numbers["impacts"] as Array).size()

func _impact(which := option) -> Dictionary:
	return numbers["impacts"][which]

func _get_ready() -> void:
	if voyage.phase == "MOORED":
		voyage.stand_at("OORT")

func _run_lasts_s() -> float:
	return SHOWN_FOR_S

func shows_the_map() -> bool:
	return false

func has_the_camera() -> bool:
	return true

func place_camera(camera: Camera3D) -> void:
	camera.position = EYE_ON_AN_UPRIGHT_PHONE if _upright() else EYE
	camera.look_at(LOOKS_AT, Vector3.UP)

func refresh() -> void:
	super()
	_helm.solar.names.marks = []
	var share := run_share() if beat == "run" else 1.0
	_grain.visible = beat == "run" and share < HITS_AT_SHARE
	_grain.position = STRIKES + Vector3.RIGHT * (TRAIL_M * 0.5 + COMES_FROM_M * (1.0 - share / HITS_AT_SHARE))
	var since := (share - HITS_AT_SHARE) / FLASH_FADES_SHARE
	_flash.visible = beat == "run" and since >= 0.0 and since < 1.0
	_light.visible = _flash.visible
	if _flash.visible:
		_show_the_flash(since)

func _show_the_flash(since: float) -> void:
	var across_m := _flash_m()
	_flash.scale = Vector3.ONE * across_m * (0.35 + 0.65 * sqrt(since))
	_flash_surface.albedo_color = Color(FLASH_COLOR, pow(1.0 - since, 1.5))
	_light.omni_range = across_m * 14.0
	_light.light_energy = 0.0 if _calm else 6.0 * pow(1.0 - since, 2.0)

## A hot cloud of the same density grows with the third root of its energy.
func _flash_m() -> float:
	return LARGEST_FLASH_M * pow(float(_impact()["energy_j"]) / _most_energy_j(), 1.0 / 3.0)

func _most_energy_j() -> float:
	return (numbers["impacts"] as Array).back()["energy_j"]

static func _km_s(speed_m_s: float) -> String:
	return "%s km/s" % grouped(speed_m_s / 1000.0)

func _speed(which := option) -> String:
	return _km_s(_impact(which)["speed_m_s"])

static func _joules(energy_j: float) -> String:
	return "%s J" % short_number(energy_j)

static func _height(metres: float) -> String:
	if metres < 1.0:
		return "%s mm" % short_number(metres * 1000.0)
	return "%s m" % short_number(metres) if metres < 1000.0 else "%s km" % short_number(metres / 1000.0)

func _card_ask() -> Dictionary:
	return {"words": "A grain of dust, as wide as a hair and a millionth of a gram, meets the Bow Shield. How fast? Set now: %s%s." % [_speed(), ", our cruise" if option == _options() - 1 else ""],
		"use": "Let it hit", "ops": "Other speed", "bars": _bars_of_the_tries(), "certainty": "Slow motion. Grain and flash are drawn larger than life."}

func _card_run() -> Dictionary:
	return {"words": "It comes at %s." % _speed() if run_share() < HITS_AT_SHARE else "Hit.", "use": "Skip ahead"}

func _card_result() -> Dictionary:
	var tested: bool = _impact(int(_this_try()["option"]))["within_tests"]
	return super().merged({"certainty": "Physics: the energy. Model: the rule. It called 15 of 22 walls that held failed, and one of 11 that failed safe. Our own shield has never been tested." if tested
		else "Physics: the energy. Open: the wall. No shield like this has been tested at this speed."})

func _result_words() -> String:
	var which := int(_this_try()["option"])
	var hit := _impact(which)
	var fell := "At %s it hits like 1 kg dropped from %s." % [_speed(which), _height(hit["one_kg_dropped_m"])]
	if hit["within_tests"]:
		return fell + " Shields are tested at such speeds. The rule from those tests says ours stops a grain %s million times heavier." % short_number(float(hit["rule_stops_kg"]) / float(numbers["grain_kg"]) / 1e6)
	var open := " Does the shield hold? Nobody knows: the tests end at %s." % _km_s(numbers["tests_end_m_s"])
	if which < _options() - 1:
		return fell + open
	return fell + open + " Rules stretched this far let through from less than one grain to about %s on one way to the Oort region." % grouped(snappedf(numbers["through_per_leg_between"][1], 1000.0))

func _bar(did: Dictionary) -> Array:
	var hit := _impact(int(did["option"]))
	return [_speed(int(did["option"])), float(hit["energy_j"]) / _most_energy_j(), _joules(hit["energy_j"]), -1.0]

func _readings() -> Array:
	return ["The Bow Shield, seen from ahead"]
