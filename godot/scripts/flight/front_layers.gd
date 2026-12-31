class_name WfFrontLayers
extends RefCounted
## The two layers ahead of the Bow Shield with their lances (forward_shield.front_layers): pulled in at a berth and for a spacewalk, pushed
## out under way. The package holds them pulled in; its manifest says how far each carrier goes (look.front_layers).

const TAKES_S := 6.0

var out := 0.0
var _parts: Array = []

func _init(ship: Node3D, manifest: Dictionary) -> void:
	var travel_m: Dictionary = manifest.get("look", {}).get("front_layers", {}).get("travel_m", {})
	if ship == null or travel_m.is_empty():
		return
	var carried := {}
	for record in manifest["nodes"]:
		for carrier in record["lineage"]:
			if travel_m.has(carrier):
				carried[str(record["node"])] = float(travel_m[carrier])
	for part: Node3D in ship.find_children("WF_*", "Node3D", true, false):
		var goes_m: float = carried.get(str(part.name), 0.0)
		if goes_m != 0.0:
			_parts.append([part, part.position, part.get_parent_node_3d().global_basis.inverse() * ship.global_basis * Vector3.RIGHT * goes_m])

func move_to(share: float) -> void:
	if share == out:
		return
	out = share
	for moved in _parts:
		moved[0].position = moved[1] + moved[2] * smoothstep(0.0, 1.0, share)

func go_toward(pushed_out: bool, dt: float) -> void:
	move_to(move_toward(out, 1.0 if pushed_out else 0.0, dt / TAKES_S))
