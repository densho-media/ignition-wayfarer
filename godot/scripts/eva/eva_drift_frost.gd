class_name WfDriftFrost
extends MultiMeshInstance3D
## Flecks of frost that drift along with the ship: they stand still beside it, so whoever flies sees them pass and knows which way and how fast
## (docs/EVA_OPERATIONS.md "What shows the flight"). PROTOTYPE, display only; at rest there are none, and none with reduced motion.

const FLECKS := 420
const SPACING_M := 20.0
const SEED := 155
const SEEN_FROM_M_S := 0.03
const FULL_AT_M_S := 1.2
const COMES_AND_GOES_PER_S := 1.5

var ops                              # WfEvaOps
var amount := 0.0
var _calm := WfWebPage.reduced_motion()

func _init(o) -> void:
	ops = o
	name = "DriftFrost"
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3.ONE * -1e4, Vector3.ONE * 2e4)
	var frost := ShaderMaterial.new()
	frost.shader = preload("res://shaders/drift_frost.gdshader")
	frost.set_shader_parameter("spacing_m", SPACING_M)
	material_override = frost
	var flecks := MultiMesh.new()
	flecks.transform_format = MultiMesh.TRANSFORM_3D
	flecks.mesh = QuadMesh.new()
	flecks.instance_count = FLECKS
	var dice := RandomNumberGenerator.new()
	dice.seed = SEED
	for i in FLECKS:
		flecks.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(dice.randf(), dice.randf(), dice.randf()) * SPACING_M))
	multimesh = flecks

func _wanted(speed_m_s: float) -> float:
	if _calm or ops.airlock.inside() or ops.ring_exit.on() or ops.opening.is_on() or speed_m_s < SEEN_FROM_M_S:
		return 0.0
	return minf(1.0, sqrt(speed_m_s / FULL_AT_M_S))

func _process(dt: float) -> void:
	var flies: WfEvaBody = ops.suit if ops.active == "suit" or ops.docked else ops.drone
	var velocity := flies.linear_velocity
	amount = move_toward(amount, _wanted(velocity.length()), COMES_AND_GOES_PER_S * dt / maxf(Engine.time_scale, 1.0))
	material_override.set_shader_parameter("amount", amount)
	material_override.set_shader_parameter("eye_moves_m_s", velocity * Engine.time_scale)
