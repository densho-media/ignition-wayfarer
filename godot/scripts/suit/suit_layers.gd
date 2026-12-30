class_name WfSuitLayers
extends RefCounted
## The six layers of the suit in the order in which they come off (WfSuitView): which exported parts belong to each, one sentence with it and
## one without it, and what the suit's owners have not released (OPEN in data/eva_suit.toml [telemetry], held to it by tests/test_suit_view.py).

const JETS := "jets"
const BACKPACK := "backpack"
const SHELL := "shell"
const BLADDER := "bladder"
const COOLING := "cooling"
const BODY := "body"

const ALL := [
	{"id": JETS, "icon": "flight", "name": "Gas jets", "seen_from_behind": true,
		"with": "Let go of the ship and only a puff of gas brings you back. There is nothing to swim against.",
		"without": "You keep the speed at which you let go, away from the ship, and nothing ever slows you down."},
	{"id": BACKPACK, "icon": "backpack", "name": "Backpack", "seen_from_behind": true,
		"with": "It gives you oxygen, takes away the carbon dioxide you breathe out and throws your heat into space.",
		"without": "You breathe the same air again and again. Carbon dioxide makes you pass out while there is still oxygen left.",
		"open": [["o2_primary_reserve", "How much oxygen"], ["co2_removal_capacity", "How long it cleans the air"], ["heat_rejection_w", "How much heat it sheds"]]},
	{"id": SHELL, "icon": "clear", "name": "Outer shell",
		"with": "It stops dust, and keeps out the glare of the Sun and the cold of the shade.",
		"without": "A fast grain, small as sand, goes through the air bladder. The air leaves through the hole.",
		"open": [["debris_condition", "How much dust is safe"], ["radiation_dose_budget", "How much radiation is safe"]]},
	{"id": BLADDER, "icon": "bag", "name": "Air bladder",
		"with": "It is a tight bag of air. The air presses on you from all sides, and you breathe it.",
		"without": "The air is gone at once. In 10 to 15 seconds you pass out, and water under your skin turns to vapour.",
		"open": [["suit_pressure_kpa", "The pressure inside"], ["leak_rate", "How much leaks out"]]},
	{"id": COOLING, "icon": "cooler", "name": "Cooling garment",
		"with": "Water in thin tubes picks up your heat and carries it to the backpack.",
		"without": "Empty space does not cool you. Your heat stays in the suit, and your own work gives you a fever."},
	{"id": BODY, "icon": "people", "name": "Body",
		"with": "You give off heat, breath and water all the time. Every other layer is there because of that.",
		"without": "Without anybody in it the suit has nothing to do. It hangs on its stand and waits."},
]

const ASSEMBLIES := {"PROPULSION": JETS, "PLSS": BACKPACK, "DOCK": BACKPACK, "PRESSURE": BLADDER, "HELMET": BLADDER, "COOLING": COOLING}
const WEARER := "wearer head"
const WORN_ON_THE_CLOTH := "CTRL_"
const ON_THE_BACKPACK := ["LS_", "N2_"]

static func count() -> int:
	return ALL.size()

static func at(id: String) -> int:
	for i in ALL.size():
		if ALL[i]["id"] == id:
			return i
	return -1

## The layer of an exported part, from its record in eva_characters.json.
static func of_part(part: String, record: Dictionary) -> String:
	if str(record.get("job", "")).begins_with(WEARER):
		return BODY
	if part.begins_with(WORN_ON_THE_CLOTH):
		return SHELL
	if record.get("assembly", "") == "MARKINGS" and ON_THE_BACKPACK.any(func(made_for): return part.begins_with(made_for)):
		return BACKPACK
	return ASSEMBLIES.get(record.get("assembly", ""), SHELL)
