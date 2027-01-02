class_name WfActionGroups
## What a player can do in each experience, by purpose: the order of the Controls menu, moving first. An action of the experience that no
## group names is listed last, under "More", so a new one is never hidden.

const MENUS := ["Menus", "more", ["ui.confirm", "ui.cancel", "ui.codex", "ui.assignments"]]
const LEFT_OVER := ["More", "more"]
const OF := {
	"interior": [
		["Move", "walk", ["player.move_forward", "player.move_back", "player.move_left", "player.move_right", "exc.run", "exc.jump"]],
		["Do", "hands", ["exc.use", "exc.ops"]],
		["Look and find your way", "look", ["exc.view", "exc.map", "exc.next", "exc.guide"]],
		["Go somewhere else", "leave", ["exc.eva", "exc.helm", "exc.reset"]],
		MENUS],
	"exterior": [
		["Move", "flight", ["evaops.fwd", "evaops.back", "evaops.left", "evaops.right", "evaops.up", "evaops.down", "evaops.brake", "evaops.fine"]],
		["Turn", "attitude", ["evaops.yaw_left", "evaops.yaw_right", "evaops.pitch_up", "evaops.pitch_down", "evaops.roll_left", "evaops.roll_right"]],
		["Hold on and do", "hands", ["evaops.interact", "evaops.grab", "evaops.push", "evaops.boots", "evaops.tether", "evaops.help"]],
		["Travel", "pointer", ["evaops.map", "evaops.go", "evaops.next", "evaops.transport", "evaops.speed", "evaops.fast", "evaops.guide", "evaops.backpack"]],
		["See", "look", ["evaops.camera", "evaops.details"]],
		["Flight help", "stick", ["evaops.assist", "evaops.att_hold", "evaops.pos_hold"]],
		["Drone", "drone", ["evaops.astronaut", "evaops.drone", "evaops.autopilot", "evaops.dock", "evaops.arms", "evaops.gripper"]],
		["Go somewhere else", "leave", ["evaops.exit", "evaops.helm"]],
		["Training", "lessons", ["evaops.scenario", "evaops.reset", "evaops.checkpoint", "evaops.training", "evaops.frame", "evaops.fault"]],
		MENUS],
	"helm": [
		["Steer", "helm", ["helm.throttle_up", "helm.throttle_down", "helm.yaw_left", "helm.yaw_right", "helm.pitch_up", "helm.pitch_down", "helm.guide"]],
		["Choose where to go", "course", ["helm.go", "helm.table", "helm.preview", "helm.berth", "helm.back"]],
		["Time", "clock", ["helm.pause", "helm.warp_up", "helm.warp_down", "helm.skip"]],
		["See", "look", ["helm.view", "helm.camera", "helm.ship_map", "helm.map", "helm.clear"]],
		["Go somewhere else", "leave", ["helm.inside", "helm.outside"]],
		["Practice", "lessons", ["helm.practice", "helm.use", "helm.ops"]],
		["Start again", "again", ["helm.reset", "helm.test"]],
		MENUS],
}

## [name, icon, action ids] for an experience; context is the one its own actions are read in.
static func of(experience: String, context: String, actions: Array) -> Array:
	var groups: Array = OF[experience].duplicate()
	var named: Array = groups.reduce(func(all, group): return all + group[2], [])
	var left_over := actions.filter(func(action): return context in action.ctx and not action.id in named).map(func(action): return action.id)
	if not left_over.is_empty():
		groups.append(LEFT_OVER + [left_over])
	return groups
