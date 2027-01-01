class_name WfGameMenu
## The one menu of the games on a phone: the same five lines everywhere. What a scene can do beside its buttons is sorted here to the line or
## the group of settings it belongs to, so a scene only names its actions.

const LINES := [["map", "ship_map", "Map", "Where you are"], ["missions", "tasks", "Missions", "Things to do here"], ["places", "ship", "Other places", "Inside, outside, helm, rooms"],
	["help", "why", "Help", "What the controls do"], ["settings", "settings", "Settings", "Sound, picture, controls"]]
const EXPERT_GROUPS := [["controls", "hands", "Your controls"], ["flying", "flight", "Flying"], ["suit", "outside", "Suit"], ["drone", "drone", "Drone"], ["practice", "flag", "Practice"]]
const MEMBERS := {
	"map": ["exc.map", "evaops.map", "helm.ship_map", "helm.table"],
	"places": ["exc.eva", "exc.helm", "set_view.open", "evaops.exit", "evaops.helm", "helm.outside", "helm.inside"],
	"view": ["exc.view", "evaops.details", "evaops.camera", "evaops.guide", "helm.view", "helm.camera", "helm.map", "helm.clear"],
	"controls": ["touch.right", "evaops.vertical"],
	"flying": ["evaops.assist", "evaops.speed", "evaops.fast", "evaops.att_hold", "evaops.pos_hold"],
	"suit": ["evaops.tether", "evaops.backpack", "evaops.boots", "evaops.grab", "evaops.push"],
	"drone": ["evaops.dock", "evaops.autopilot", "evaops.arms", "evaops.gripper", "evaops.help", "evaops.transport", "evaops.fault"],
	"practice": ["evaops.frame", "evaops.training", "evaops.reset", "evaops.checkpoint"],
}
const WHAT_ELSE := "missions"

static func group_of(id: String) -> String:
	for group in MEMBERS:
		if id in MEMBERS[group]:
			return group
	return WHAT_ELSE

static func of_group(items: Array, group: String) -> Array:
	return items.filter(func(item): return group_of(str(item[0])) == group)
