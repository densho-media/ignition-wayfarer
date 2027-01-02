extends WfSenseRoom
## Ship brain: feel along the ship for a strained place, then along that part for its crack, and see that feeling it does not mend it. The crack is
## made up for practice; the readings only grow and fall with how near the visitor feels.

const PARTS := [["Bow", "bow"], ["Ring A", "ring_a"], ["Ring B", "ring_b"], ["Radiator", "blade"], ["Engines", "stern"]]
const SPOTS_ACROSS := 4
const SPOTS_DOWN := 2
const QUIET_BELOW := 0.3
const STRAINS_FROM := 0.95
const HIDES_IN := [[3, 6], [1, 1], [4, 3], [0, 4], [2, 7]]   # part and spot of one crack after the other
const CRACK_GROWS_S := 4.0
const CRAWL_S := 3.0

var round_now := 0
var felt := {}                          # what was pressed on this page -> reading
var crack := 0.25                       # its length as a share of the part
var mended := 0.0

func _init() -> void:
	super()
	name = "Ship brain"
	icon = "inspect"
	pack = "RB_BRAIN_MACHINE"
	stands_at = "Thinker_2"
	reach_m = 2.3
	steps_back_m = 1.6

func first_beat() -> String:
	felt.clear()
	return "part"

func hidden_part() -> int:
	return HIDES_IN[round_now % HIDES_IN.size()][0]

func hidden_spot() -> int:
	return HIDES_IN[round_now % HIDES_IN.size()][1]

func part_reading(i: int) -> float:
	return maxf(1.0 - absf(i - hidden_part()) * 0.4, 0.1)

func spot_reading(i: int) -> float:
	return maxf(1.0 - Vector2(_cell(i) - _cell(hidden_spot())).length() * 0.4, 0.1)

static func _cell(i: int) -> Vector2i:
	return Vector2i(i % SPOTS_ACROSS, i / SPOTS_ACROSS)

static func in_words(reading: float) -> String:
	return "strains" if reading >= STRAINS_FROM else "quiet" if reading < QUIET_BELOW else "stirs"

func shown() -> Dictionary:
	match beat:
		"part":
			return {"head": name, "said": "It feels the whole ship. Something strains. Where?", "picture": WfSenseShipPicture.new(self), "choices": range(PARTS.size()).map(func(i): return _feel(PARTS[i][0], PARTS[i][1], i, part_reading(i))) + _the_whole_ship()}
		"spot":
			return {"head": PARTS[hidden_part()][0], "said": "Here. Now feel for the crack.", "picture": WfSensePlatePicture.new(self), "choices": range(SPOTS_ACROSS * SPOTS_DOWN).map(func(i): return _feel("Fibre %d" % (i + 1), str(i), i, spot_reading(i)))}
		"crack":
			return {"head": "A crack, found by feel", "said": "The brain knows it. What now?", "picture": WfSensePlatePicture.new(self), "choices": [
				choice("Only watch", "watch", watch), main_choice("Send a crawler", "workshop", send)]}
		"watched":
			return {"head": "It grew", "said": "The brain felt every bit of it. Feeling is not mending.", "picture": WfSensePlatePicture.new(self), "choices": [main_choice("Send a crawler", "workshop", send)]}
		"sent":
			return {"head": "The crawler mends", "said": "Layer on layer, on the spot.", "picture": WfSensePlatePicture.new(self), "choices": [main_choice("Skip ahead", "speed", func(): mended = 1.0)]}
	return {"head": "Mended", "said": "The brain felt it. The crawler mended it. Practice: a made-up crack.", "picture": WfSensePlatePicture.new(self), "choices": [main_choice("Find another", "again", another)]}

func _feel(name_of: String, spot: String, i: int, reading: float) -> Array:
	var tone := WfMenuPlace.Tone.ON if i == _first_unfelt() else WfMenuPlace.Tone.PLAIN
	return choice(name_of, "ear", feel.bind(i, reading), tone, spot, in_words(reading) if felt.has(i) else "feel")

func _the_whole_ship() -> Array:
	return [choice(WfGlanceMenu.NAME, WfGlanceMenu.ICON, WfInput.touch.open_glance.bind(leaves.emit))] if WfInput.touch.glance_fits_here() else []

func _first_unfelt() -> int:
	return range(SPOTS_ACROSS * SPOTS_DOWN).filter(func(i): return not felt.has(i))[0]

func feel(i: int, reading: float) -> void:
	felt[i] = reading
	if reading < STRAINS_FROM:
		turned.emit()
		return
	felt.clear()
	crack = 0.25
	mended = 0.0
	go_to("spot" if beat == "part" else "crack")

func watch() -> void:
	go_to("watched")

func send() -> void:
	go_to("sent")

func another() -> void:
	round_now += 1
	go_to(first_beat())

func strain() -> float:
	return clampf(0.5 + crack, 0.0, 1.0) * (1.0 - mended)

func step(dt: float) -> void:
	if beat == "watched":
		crack = minf(crack + dt * 0.5 / CRACK_GROWS_S, 0.75)
	elif beat == "sent":
		mended = minf(mended + dt / CRAWL_S, 1.0)
		if mended >= 1.0:
			go_to("mended")
