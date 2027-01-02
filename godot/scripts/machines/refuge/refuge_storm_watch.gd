class_name WfRefugeStormWatch
extends WfRefugeMachine
## The storm watch: the light of a flare has arrived, and the particles are still on their way. Farther from the Sun there is more time. Then the
## storm runs its course, and two people are compared: one outside, one in here.

enum Beat {QUIET, FLASH, STORM, OVER}

const STORM := "1972-08"
const PLACES := ["earth", "mars", "ceres", "jupiter"]
const WAIT_LASTS_S := 10.0
const STORM_LASTS_S := 14.0
const OVER_AT_SHARE := 0.99
const OUTSIDE := "outside"
const INSIDE := "refuge"

var place: String = PLACES[0]
var _doses := {}                        # a WfRadiationStorm for each of the two people
var _began := false

func _init() -> void:
	super()
	name = "Storm watch"
	icon = "sunlight"
	bay = "Prod_SPINE_REFUGE_Dose_Meter"

func prepare() -> bool:
	for who in [OUTSIDE, INSIDE]:
		_doses[who] = WfRadiationStorm.load_package(STORM, place)
	return not null in _doses.values()

func let_go() -> void:
	super()
	_start_at(PLACES[0])

func _start_at(where: String) -> void:
	place = where
	_began = false
	for who in _doses:
		_doses[who].where = _doses[who].p["distance"]["places"][where]
		_doses[who].begin()

func here() -> Dictionary:
	return _doses[OUTSIDE].where

func hours() -> float:
	return _doses[OUTSIDE].hours_after_light

func first_particles_h() -> float:
	return here()["first_protons_after_light_h"]

func got_msv(who: String) -> Array:
	return _doses[who].got_msv["marrow"]

func allowed_msv() -> float:
	return _doses[OUTSIDE].p["limits"]["one_storm_msv"]

func worst_msv() -> float:
	return _doses[OUTSIDE].storm["msv"][OUTSIDE]["marrow"].reduce(func(sum, burst): return sum + burst[1], 0.0)

func arrived() -> float:
	return _doses[OUTSIDE].dose_share(_doses[OUTSIDE].storm["bursts"][0], hours())

## How long the storm lasts, turned round from the model's course.
func over_after_h() -> float:
	var burst: Dictionary = _doses[OUTSIDE].storm["bursts"][0]
	var low := first_particles_h()
	var high := 1000.0
	for i in 40:
		var middle := 0.5 * (low + high)
		if _doses[OUTSIDE].dose_share(burst, middle) < OVER_AT_SHARE:
			low = middle
		else:
			high = middle
	return high

## The share of their way from the Sun that the first particles have behind them: they left with the light.
func on_their_way() -> float:
	return clampf((here()["light_h"] + hours()) / (here()["light_h"] + first_particles_h()), 0.0, 1.0)

func beat() -> Beat:
	if not _began:
		return Beat.QUIET
	return Beat.FLASH if hours() < first_particles_h() else Beat.STORM if arrived() < OVER_AT_SHARE else Beat.OVER

func runs() -> bool:
	return not is_loaded() or beat() in [Beat.QUIET, Beat.OVER]

func throw_the_lever() -> void:
	if beat() == Beat.QUIET:
		_began = true
	else:
		_start_at(place)

func pace_h_s() -> float:
	return first_particles_h() / WAIT_LASTS_S if beat() == Beat.FLASH else (over_after_h() - first_particles_h()) / STORM_LASTS_S

func pass_frame(frame_s: float) -> void:
	if beat() in [Beat.QUIET, Beat.OVER]:
		return
	var passing_h := frame_s * pace_h_s()
	if beat() == Beat.FLASH:
		passing_h = minf(passing_h, first_particles_h() - hours() + 1e-6)
	for who in _doses:
		_doses[who].stay(who, passing_h)

func levers() -> Array:
	var main := WfMenuPlace.make("A flare lights up" if beat() == Beat.QUIET else "Start again", "sunlight" if beat() == Beat.QUIET else "again", "", "", WfMenuPlace.Tone.MAIN)
	return [[main, throw_the_lever]] + PLACES.map(func(where):
		var named: String = _doses[OUTSIDE].p["distance"]["places"][where]["name"]
		return [WfMenuPlace.make(named, "ship" if where == place else "position", where, "", WfMenuPlace.Tone.ON if where == place else WfMenuPlace.Tone.PLAIN), _start_at.bind(where)])

func state_now() -> String:
	return str([beat(), place])

func people_feel() -> float:
	return feels(INSIDE)

func feels(who: String) -> float:
	return clampf((got_msv(who)[1] - allowed_msv()) / (_doses[who].p["limits"]["career_msv"] - allowed_msv()), 0.0, 1.0)

static func in_time(hours_long: float) -> String:
	return "%d minutes" % roundi(hours_long * 60.0) if hours_long < 2.0 else "%.1f hours" % hours_long

func said() -> String:
	match beat():
		Beat.QUIET:
			return "The Sun is quiet. Its light takes %s to get here." % in_time(here()["light_h"])
		Beat.FLASH:
			return "The flash is here. The particles are slower: at least %s are left to get inside." % in_time(first_particles_h() - hours())
		Beat.STORM:
			return "Particles arrive, hour %d. They cannot be seen or felt. Behind the water little gets through." % int(hours())
	if over_after_h() <= stay.planned_h():
		return "Over after %d hours. The stores in here last %d." % [roundi(over_after_h()), int(stay.planned_h())]
	return "Out here the storm is weak but long: %d hours. The stores last %d." % [roundi(over_after_h()), int(stay.planned_h())]

func in_ink() -> Color:
	return WfMenuLook.SUN

func out_ink() -> Color:
	return WfMachineLook.GOOD

func touch_picture() -> WfMenuPicture:
	return WfRefugeStormPicture.new(self)

func opened_says() -> String:
	return "The storm of August 1972, as strong as published numbers allow. Cosmic rays and a running engine are OPEN and not counted."

func parts() -> Array:
	return [
		WfMachinePart.make("X-ray eye", "look", "It sees the flare at once, also while everybody sleeps.", WfMenuLook.SUN, WfRefugeReasons.xray_eye),
		WfMachinePart.make("Alarm", "sound", "It rings in every room and in every suit.", WfMenuLook.CHOSEN, WfRefugeReasons.alarm),
		WfMachinePart.make("Particle counter", "inspect", "It tells when the storm is over. Nobody can feel that.", WfRefugeLook.PARTICLE, WfRefugeReasons.counter),
		WfMachinePart.make("Dose meter", "people", "Everyone wears one. It adds up what each has got.", WfMachineLook.GOOD, WfRefugeReasons.dose_meter),
	]
