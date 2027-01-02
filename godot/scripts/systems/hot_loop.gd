class_name WfHotLoop
extends RefCounted
## The engine's lithium and the blades that cool it: the runtime copy of HotLoop in src/wayfarer/voyage_flight.py. One temperature stands for all
## the lithium that flows, one for the blades whose pumps stand: capacity x dT/dt = the drive's heat - the fed blades' limit x (T / sheet)^4.

const HEAT_STEP_S := 5.0
const SETTLED_K := 0.01
const LIMIT_REACHED_WITHIN_K := 1.0
const ONE_CLOCK_STEP_S := 1.0
const FIELDS := ["blades_fed", "loop_k", "shut_k", "frozen", "given_j", "radiated_j", "held_j", "mixed_start_j"]

var heat := {}
var blade_count := 0
var coldest_k := 0.0                     # the flowing lithium is kept from getting colder
var freezes_k := 0.0
var blades_fed := 0.0
var loop_k := 0.0
var shut_k := 0.0
var frozen := 0.0
var given_j := 0.0
var radiated_j := 0.0
var held_j := 0.0
var mixed_start_j := 0.0
var before_step := PackedFloat64Array()

static func read_numbers(paths: Array) -> Dictionary:
	for path: String in paths:
		var file: String = ProjectSettings.globalize_path("res://").path_join(path.trim_prefix("res://")) if path.contains("..") else path
		if FileAccess.file_exists(file):
			var read = JSON.parse_string(FileAccess.get_file_as_string(file))
			if read is Dictionary:
				return read
	return {}

func setup(numbers: Dictionary, blades: int, held_above_k := 0.0, freezing_k := 0.0) -> WfHotLoop:
	heat = numbers
	blade_count = blades
	coldest_k = held_above_k
	freezes_k = freezing_k
	start_at(coldest_k)
	return self

func start_at(temperature_k: float) -> void:
	blades_fed = blade_count
	loop_k = temperature_k
	shut_k = temperature_k
	frozen = 0.0
	given_j = 0.0
	radiated_j = 0.0
	held_j = 0.0
	mixed_start_j = stored_j()
	before_step = record()

func record() -> PackedFloat64Array:
	return PackedFloat64Array(FIELDS.map(func(field: String) -> float: return get(field)))

func put_back(kept: PackedFloat64Array) -> void:
	for i in FIELDS.size():
		set(FIELDS[i], kept[i])

func capacity_j_k(blades: float) -> float:
	return float(heat["lithium_kg"]) * float(heat["lithium_J_kgK"]) * (blades / blade_count)

func limit_w(blades := blades_fed) -> float:
	return float(heat["limit_W"]) * (blades / blade_count)

func stored_j() -> float:
	return capacity_j_k(blades_fed) * loop_k + capacity_j_k(blade_count - blades_fed) * shut_k

func unaccounted_j() -> float:
	return stored_j() - mixed_start_j - given_j - held_j + radiated_j

func a_blade_is_shut() -> bool:
	return blades_fed < blade_count

## The share of full thrust whose heat the blades still fed can give off without rising above their working temperature.
func engine_allowed() -> float:
	return minf(1.0, limit_w() / float(heat["drive_W"]))

func settled_k(blades: float, heat_w: float) -> float:
	return float(heat["sheet_K"]) * pow(heat_w / limit_w(blades), 0.25)

func _radiates_w(temperature_k: float, blades: float) -> float:
	return limit_w(blades) * pow(temperature_k / float(heat["sheet_K"]), 4.0)

## [temperature, heat radiated, heat that had to be added to stay at the coldest allowed] after a time at steady heating.
func _after(temperature_k: float, blades: float, heat_w: float, seconds: float, coldest: float) -> PackedFloat64Array:
	var goal := settled_k(blades, heat_w)
	var capacity := capacity_j_k(blades)
	var left := seconds
	var now := temperature_k
	var gone_j := 0.0
	while left > 0.0 and absf(now - goal) > SETTLED_K:
		if now <= coldest and goal < coldest:
			var lost_j := _radiates_w(coldest, blades) * left
			return PackedFloat64Array([coldest, gone_j + lost_j, lost_j - heat_w * left + capacity * (coldest - now)])
		var dt := minf(HEAT_STEP_S, left)
		var halfway := now + 0.5 * dt * ((heat_w - _radiates_w(now, blades)) / capacity)
		var rate_w := _radiates_w(halfway, blades)
		now += dt * ((heat_w - rate_w) / capacity)
		gone_j += dt * rate_w
		left -= dt
	return PackedFloat64Array([now, gone_j + heat_w * left, 0.0])

func seconds_until_the_limit(heat_w: float) -> float:
	var highest := float(heat["highest_K"])
	if not a_blade_is_shut() or settled_k(blades_fed, heat_w) <= highest:
		return INF
	var capacity := capacity_j_k(blades_fed)
	var now := loop_k
	var seconds := 0.0
	while now < highest:
		now += ONE_CLOCK_STEP_S * ((heat_w - _radiates_w(now, blades_fed)) / capacity)
		seconds += ONE_CLOCK_STEP_S
	return maxf(ONE_CLOCK_STEP_S, seconds - ONE_CLOCK_STEP_S)

func pass_time(heat_w: float, seconds: float) -> void:
	before_step = record()
	var flowing := _after(loop_k, blades_fed, heat_w, seconds, coldest_k)
	loop_k = flowing[0]
	radiated_j += flowing[1]
	held_j += flowing[2]
	given_j += heat_w * seconds
	if a_blade_is_shut() and frozen == 0.0:
		var standing := _after(shut_k, blade_count - blades_fed, 0.0, seconds, freezes_k)
		shut_k = standing[0]
		radiated_j += standing[1] - standing[2]
		frozen = float(shut_k <= freezes_k)

## The record some seconds into a step, without taking it.
func part_way(heat_w: float, seconds: float) -> WfHotLoop:
	var look := WfHotLoop.new().setup(heat, blade_count, coldest_k, freezes_k)
	look.put_back(before_step)
	look.pass_time(heat_w, seconds)
	return look

func too_hot_for_the_engine() -> bool:
	return a_blade_is_shut() and loop_k >= float(heat["highest_K"]) - 2.0 * LIMIT_REACHED_WITHIN_K

func stop_a_blade() -> void:
	var standing := blade_count - blades_fed
	shut_k = (shut_k * standing + loop_k) / (standing + 1.0)
	blades_fed -= 1.0

## The two bodies of lithium mix.
func start_all_blades() -> void:
	loop_k = lerpf(shut_k, loop_k, blades_fed / blade_count)
	blades_fed = blade_count
