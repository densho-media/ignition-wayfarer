extends WfMakingRoom
## The lattice lab: a sample of the ship's lattice, a heater and a bench magnet. Warm, it makes a field that is there many times stronger; it never
## starts one, keeps growing until it is let cool far enough, and too hot it locks up. The law is the one of src/wayfarer/vertex_fiji.py.

const WARM_ENOUGH_TO_ASK_K := 60.0      # past the point where it would grow, before the page speaks of the missing magnet

var kelvin := 0.0
var ordered := 0.0                      # 0 as cold, 1 all it can give
var heats := false
var has_seed := false
var locked := false
var held_s := 0.0
var held_it := false
var was_locked := false
var path: PackedVector2Array = []       # [kelvin, times] travelled with the magnet there

func _init() -> void:
	super()
	id = "lattice"
	name = "Lattice lab"
	icon = "flame"

func begin() -> void:
	kelvin = numbers["room_K"]
	ordered = 0.0
	heats = false
	has_seed = false
	locked = false
	held_s = 0.0
	held_it = false
	was_locked = false
	path.clear()

func warming(at_K: float) -> float:
	return smoothstep(numbers["grows_from_K"], numbers["full_at_K"], at_K)

func cooling(at_K: float) -> float:
	return smoothstep(numbers["lets_go_at_K"], numbers["full_at_K"], at_K)

func times() -> float:
	return 1.0 + (float(numbers["times_at_most"]) - 1.0) * ordered

func field_T() -> float:
	return times() * float(numbers["seed_mT"]) * 0.001 if has_seed else 0.0

func is_held() -> bool:
	return has_seed and not locked and kelvin >= float(numbers["hold_from_K"]) and kelvin <= float(numbers["hold_to_K"])

func runs() -> bool:
	return not locked

func in_ink() -> Color:
	return WfLatticePicture.heat_ink(kelvin, numbers)

func out_ink() -> Color:
	return WfMenuLook.SHUT.lerp(WfMachineLook.GOOD, ordered) if has_seed else WfMenuLook.SHUT

func pass_seconds(dt: float) -> void:
	var goes_to: float = numbers["heater_K"] if heats else numbers["room_K"]
	kelvin = goes_to + (kelvin - goes_to) * exp(-dt / float(numbers["settles_s"]))
	if kelvin >= float(numbers["locks_up_at_K"]):
		locked = true
		was_locked = true
	elif locked and kelvin <= float(numbers["lets_go_at_K"]):
		locked = false
	ordered = 0.0 if locked else clampf(ordered, warming(kelvin), cooling(kelvin))
	held_s = held_s + dt if is_held() else 0.0
	held_it = held_it or held_s >= float(numbers["hold_s"])
	if has_seed and (path.is_empty() or path[-1].distance_to(Vector2(kelvin, times())) > 4.0):
		path.append(Vector2(kelvin, times()))
	tell_if_new([locked, held_it, _misses_the_magnet(), kelvin > float(numbers["hold_from_K"]), kelvin > float(numbers["hold_to_K"])])

func _misses_the_magnet() -> bool:
	return not has_seed and kelvin > float(numbers["grows_from_K"]) + WARM_ENOUGH_TO_ASK_K

func said() -> String:
	if locked:
		return "Too hot. It locks up and gives nothing. Heat off, and wait." if heats else "Locked. It must cool a long way before it works again."
	if _misses_the_magnet():
		return "Warm, but no field. It has nothing to grow from."
	if not has_seed:
		return "A lattice sample. Warm it and see what it does."
	if held_it and is_held():
		return "Held. A small magnet, some warmth: %d times the field." % roundi(times())
	if is_held():
		return "In the green. Hold it there."
	if kelvin > float(numbers["hold_to_K"]):
		return "Hotter does not make it stronger. Heat off."
	if heats:
		return "The warmth makes the magnet's field grow."
	return "It cools, and still holds its field." if ordered > warming(kelvin) + 0.1 else "The field is small. Warm it."

func choices() -> Array:
	var heater := also("Heat off", "cold", turn_the_heater.bind(false)) if heats else also("Heat on", "flame", turn_the_heater.bind(true))
	if locked:
		return [heater] if heats and _as_main(heater) else []
	var magnet := also("Take the magnet away", "part_out", bring_the_magnet.bind(false)) if has_seed else also("Bring the magnet", "part_in", bring_the_magnet.bind(true))
	_as_main(magnet if _misses_the_magnet() else heater)
	return [heater, magnet]

func _as_main(choice: Array) -> bool:
	choice[0].tone = WfMenuPlace.Tone.MAIN
	return true

func turn_the_heater(on: bool) -> void:
	heats = on
	changed.emit()

func bring_the_magnet(there: bool) -> void:
	has_seed = there
	path.clear()
	changed.emit()

func touch_picture() -> WfMenuPicture:
	return WfLatticePicture.new(self)

func rule() -> WfMachinePart:
	return WfMachinePart.make("The lattice only makes more of a field", "atom", "Warm, it strengthens the field it is given. It never starts one, and too hot it stops.", WfMachineLook.GOOD, WfLatticePicture.reason)
