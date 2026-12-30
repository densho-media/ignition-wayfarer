extends WfMakingRoom
## The fabrication bay: print a sleeve for a pump's shaft, mill its bore, scan it and fit it. The grams of stock, part, chips and worn part
## always add up to the same.

enum Does {NOTHING, PRINT, MILL, SCAN, FIT}
enum Known {NOTHING, TIGHT, SNUG, LOOSE}

const NO_PART := -1
const SECONDS := {Does.MILL: 1.6, Does.SCAN: 1.6, Does.FIT: 1.2}
const SAYS := {Does.PRINT: "Layer on layer. The stock becomes a sleeve.", Does.MILL: "The mill opens the hole. The chips are kept.", Does.SCAN: "The scanner measures the hole.", Does.FIT: "The shaft goes in."}

var hopper_g := 0.0
var worn_g := 0.0
var chips_g := 0.0
var cut := NO_PART                      # how many passes the part has had
var does := Does.NOTHING
var done_share := 0.0
var known := Known.NOTHING              # what the last scan of this bore said
var tried := Known.NOTHING              # how the shaft went in
var refused := false

func _init() -> void:
	super()
	id = "fabrication"
	name = "Fabrication bay"
	icon = "workshop"

func begin() -> void:
	hopper_g = numbers["hopper_g"]
	worn_g = numbers["worn_part_g"]
	chips_g = 0.0
	cut = NO_PART
	does = Does.NOTHING
	known = Known.NOTHING
	tried = Known.NOTHING
	refused = false

func part_g() -> float:
	if cut == NO_PART:
		return 0.0
	return float(numbers["part_g"][cut]) * (done_share if does == Does.PRINT else 1.0)

func stock_g() -> float:
	return hopper_g - (part_g() if does == Does.PRINT else 0.0)

func all_g() -> float:
	return stock_g() + worn_g + chips_g + part_g()

func bore_mm() -> float:
	return numbers["bores_mm"][maxi(cut, 0)]

func how_it_is() -> Known:
	var gap := bore_mm() - float(numbers["shaft_mm"])
	return Known.TIGHT if gap < float(numbers["snug_gap_mm"][0]) else Known.SNUG if gap <= float(numbers["snug_gap_mm"][1]) else Known.LOOSE

func runs() -> bool:
	return not refused

func in_ink() -> Color:
	return WfMakingLook.STOCK

func out_ink() -> Color:
	return WfMenuLook.AIR

func said() -> String:
	if does != Does.NOTHING:
		return SAYS[does]
	if refused:
		return "Not enough stock. The printer cannot make matter."
	if cut == NO_PART:
		return "A pump needs a new sleeve for its shaft." if worn_g > 0.0 else "The worn part is stock again. Print it."
	match tried:
		Known.TIGHT: return "Too tight. The shaft does not go in."
		Known.LOOSE: return "Too loose. It rattles. Make it stock again."
		Known.SNUG: return "It fits. The same metal, a new shape."
	match known:
		Known.TIGHT: return "The hole is %.1f mm, the shaft %.0f mm. Too tight." % [bore_mm(), numbers["shaft_mm"]]
		Known.LOOSE: return "The hole is %.1f mm, the shaft %.0f mm. Too loose." % [bore_mm(), numbers["shaft_mm"]]
		Known.SNUG: return "The hole is %.1f mm, the shaft %.0f mm. Just right." % [bore_mm(), numbers["shaft_mm"]]
	return "A printed hole is rough. Scan it before you trust it." if cut == 0 else "One pass deeper. Scan it again."

func choices() -> Array:
	if does != Does.NOTHING:
		return []
	if cut == NO_PART:
		if refused:
			return [next_step("Put the worn part in", "part_in", load_the_worn_part)]
		return [next_step("Print a sleeve", "workshop", print_it)]
	if tried == Known.SNUG:
		return [next_step("Start again", "again", start_again)]
	if tried == Known.LOOSE or known == Known.LOOSE:
		return [next_step("Make it stock again", "return", melt_it), other_step("Try the shaft", "part_in", fit_it)]
	var steps := [other_step("Scan the hole", "inspect", scan_it), other_step("Mill the hole", "machines", mill_it), other_step("Try the shaft", "part_in", fit_it)]
	var next := 2 if known == Known.SNUG else 1 if known == Known.TIGHT or tried == Known.TIGHT else 0
	steps[next][0].tone = WfMenuPlace.Tone.MAIN
	return steps

func print_it() -> void:
	refused = hopper_g < float(numbers["part_g"][0])
	if refused:
		changed.emit()
		return
	cut = 0
	_begin_to(Does.PRINT)

func load_the_worn_part() -> void:
	hopper_g += worn_g
	worn_g = 0.0
	refused = false
	changed.emit()

func mill_it() -> void:
	if cut + 1 < numbers["bores_mm"].size():
		_begin_to(Does.MILL)

func scan_it() -> void:
	_begin_to(Does.SCAN)

func fit_it() -> void:
	_begin_to(Does.FIT)

func melt_it() -> void:
	hopper_g += part_g() + chips_g
	chips_g = 0.0
	cut = NO_PART
	known = Known.NOTHING
	tried = Known.NOTHING
	changed.emit()

func start_again() -> void:
	begin()
	changed.emit()

func _begin_to(next: Does) -> void:
	does = next
	done_share = 0.0
	tried = Known.NOTHING
	changed.emit()

func pass_seconds(dt: float) -> void:
	if does == Does.NOTHING:
		return
	done_share += dt / float(SECONDS.get(does, numbers["print_s"]))
	if done_share >= 1.0:
		_finish()

func _finish() -> void:
	var finished := does
	does = Does.NOTHING
	match finished:
		Does.PRINT:
			hopper_g -= part_g()
			known = Known.NOTHING
		Does.MILL:
			chips_g += part_g()
			cut += 1
			chips_g -= part_g()
			known = Known.NOTHING
		Does.SCAN:
			known = how_it_is()
		Does.FIT:
			tried = how_it_is()
	changed.emit()

func touch_picture() -> WfMenuPicture:
	return WfFabricationPicture.new(self)

func rule() -> WfMachinePart:
	return WfMachinePart.make("A printer shapes stock", "workshop", "It never makes matter. A new part needs an old one, or stock from the store.", WfMakingLook.STOCK, WfFabricationPicture.reason)
