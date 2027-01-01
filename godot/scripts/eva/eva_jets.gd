class_name WfThrusterJets
extends MultiMeshInstance3D
## The nitrogen that thrusters blow out, drawn at each valve that is open now and as strongly as it blows (docs/EVA_OPERATIONS.md "What shows
## the flight"). Display only. `lay_out` once, then set `open` every step; all jets of one node are one draw call.

const PUFFS := 14
const OPEN_FROM := 0.015              # share of a valve's most thrust
const LOOKS_STRONGER := 0.45          # exponent: a gentle push stays visible
const OPENS_PER_S := 14.0
const CLOSES_PER_S := 4.0
const JET_ROOM_M := 2.1

var open := PackedFloat32Array()      # 0..1 per nozzle: how far its valve is open now, set by whoever flies
var shown := PackedFloat32Array()     # 0..1 per nozzle, as drawn

func _init() -> void:
	name = "ThrusterJets"
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var gas := ShaderMaterial.new()
	gas.shader = preload("res://shaders/thruster_jet.gdshader")
	material_override = gas

func blows() -> bool:
	for strength in shown:
		if strength > 0.0:
			return true
	return false

func _process(dt: float) -> void:
	for nozzle in shown.size():
		var share := open[nozzle]
		var wanted := pow(share, LOOKS_STRONGER) if share > OPEN_FROM else 0.0
		var now := move_toward(shown[nozzle], wanted, (OPENS_PER_S if wanted > shown[nozzle] else CLOSES_PER_S) * dt)
		if now != shown[nozzle]:
			shown[nozzle] = now
			_draw_nozzle(nozzle)

## Nozzle places (m) and the directions their gas leaves in, both in the parent's frame.
func lay_out(places: Array, exhausts: Array) -> void:
	var jets := MultiMesh.new()
	jets.transform_format = MultiMesh.TRANSFORM_3D
	jets.use_custom_data = true
	jets.mesh = QuadMesh.new()
	jets.instance_count = places.size() * PUFFS
	multimesh = jets
	open = PackedFloat32Array()
	open.resize(places.size())
	shown = open.duplicate()
	custom_aabb = AABB(places[0], Vector3.ZERO)
	for nozzle in places.size():
		var exhaust: Vector3 = exhausts[nozzle]
		var beside := Vector3.UP if absf(exhaust.y) < 0.9 else Vector3.RIGHT
		custom_aabb = custom_aabb.expand(places[nozzle])
		var place := Transform3D(Basis.looking_at(exhaust, beside, true), places[nozzle])
		for puff_index in PUFFS:
			jets.set_instance_transform(nozzle * PUFFS + puff_index, place)
		_draw_nozzle(nozzle)
	custom_aabb = custom_aabb.grow(JET_ROOM_M)

func _draw_nozzle(nozzle: int) -> void:
	for puff_index in PUFFS:
		multimesh.set_instance_custom_data(nozzle * PUFFS + puff_index, Color(shown[nozzle], (puff_index + fposmod(nozzle * 0.37, 1.0)) / PUFFS, 0.0))
