extends WfFoodMachine
## The mushroom bay of ring A: a bag of dead leaves goes from the bin to dinner, or to waste when the steam is left out. How much the bay bears is
## open, so the panel shows the way and names no yield.

enum Stage {LEAVES, STEAMED, THREADS, FRUIT, DINNER, MOULD}

const NEXT_STEP := {
	Stage.LEAVES: ["Steam the leaves", "flame", Stage.STEAMED], Stage.STEAMED: ["Mix in white threads", "plus", Stage.THREADS],
	Stage.THREADS: ["Give fresh air", "fan", Stage.FRUIT], Stage.FRUIT: ["Pick and cook", "pot", Stage.DINNER],
	Stage.DINNER: ["Fill the next bag", "again", Stage.LEAVES], Stage.MOULD: ["Fill a new bag", "again", Stage.LEAVES]}
const SAYS := {
	Stage.STEAMED: "Steam has killed the mould. The bag is clean.", Stage.THREADS: "White threads run through the dark bag and eat the leaves.",
	Stage.FRUIT: "Fresh air tells them to fruit. Mushrooms break out.", Stage.DINNER: "Dinner from what nobody could eat. The rest feeds the soil.",
	Stage.MOULD: "Mould was faster. This bag is waste."}

var stage := Stage.LEAVES

func _init() -> void:
	name = "Mushroom bay"
	icon = "mushroom"
	bay = "Prod_RA_MUSH_Steam_Drum"
	stands_in = "Ring_1_Circ_Light_3_07"

func prepare() -> bool:
	WfFoodBeds.join(live)
	return true

func throw_the_lever() -> void:
	stage = NEXT_STEP[stage][2]

func skip_the_steam() -> void:
	stage = Stage.MOULD

func more_places() -> Array:
	return [[WfMenuPlace.make("Skip the steam", "next", WfFoodMushroomPicture.SKIP), skip_the_steam]] if stage == Stage.LEAVES else []

func lever_name() -> String:
	return NEXT_STEP[stage][0]

func lever_icon() -> String:
	return NEXT_STEP[stage][1]

func tells() -> String:
	if stage == Stage.LEAVES:
		return "The farms leave about %.1f kg of dry stalks and leaves a day." % WfFoodBeds.leftovers_kg_a_day(live)
	return SAYS[stage]

func touch_picture() -> WfMenuPicture:
	return WfFoodMushroomPicture.new(self)

func in_ink() -> Color:
	return WfFoodLook.DEAD_LEAF

func out_ink() -> Color:
	return WfFoodLook.CAP

func parts() -> Array:
	return [
		WfMachinePart.make("Leaf bin", "leaf", "People cannot eat stalks. Mushrooms can.", WfFoodLook.DEAD_LEAF, WfFoodReasons.leaf_bin),
		WfMachinePart.make("Steam drum", "flame", "Steam kills mould that would eat the leaves first.", WfMenuLook.INK, WfFoodReasons.steam),
		WfMachinePart.make("Dark shelf", "shelf", "Threads need no lamps. This food costs little power.", WfFoodLook.THREAD, WfFoodReasons.dark_shelf),
		WfMachinePart.make("Fresh air", "fan", "Mushrooms breathe out CO₂. In stale air they grow thin.", WfFoodLook.CAP, WfFoodReasons.fresh_air),
	]

func opened_says() -> String:
	return "Press a part to see why it is there. How much this bay yields is open."
