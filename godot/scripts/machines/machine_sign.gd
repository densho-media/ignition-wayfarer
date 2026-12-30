class_name WfMachineSign
extends Node3D
## See: a lit sign over a machine's bay, readable from across the room. Its icon turns and strokes run through it, in with the colour of what the
## machine takes, out with the colour of what it gives. Standing still and red it does not work. Display only, it rides the ring with the bay.

const WIDE_M := 0.86
const TALL_M := 0.32
const PROUD_M := 0.035
const ICON_M := 0.27
const ICON_SCALE := 10.0
const STROKES := 3
const STROKE_M := Vector2(0.085, 0.04)
const TRAVEL_M_S := 0.12
const TURNS_S := 0.5
const LAYER_M := 0.003

var machine: WfMachine
var _icon := Sprite3D.new()
var _ways := []                         # [node, material, from, to] of the strokes in and out
var _seconds := 0.0

func _init(of: WfMachine) -> void:
	machine = of
	name = "MACHINE_SIGN"
	var plate := _quad(Vector2(WIDE_M, TALL_M), WfMenuLook.SPACE)
	add_child(plate)
	var drawn := (WfMenuIcons.picture(machine.icon) as DPITexture).duplicate() as DPITexture
	drawn.base_scale = ICON_SCALE
	_icon.texture = drawn
	_icon.pixel_size = ICON_M / drawn.get_width()
	_icon.position.z = 2.0 * LAYER_M
	_icon.double_sided = false
	add_child(_icon)
	for side in [-1.0, 1.0]:
		for i in STROKES:
			var stroke := _quad(STROKE_M, WfMenuLook.AIR)
			add_child(stroke)
			_ways.append({"node": stroke, "side": side, "start": float(i) / STROKES})

static func _quad(size: Vector2, ink: Color) -> MeshInstance3D:
	var quad := MeshInstance3D.new()
	quad.mesh = QuadMesh.new()
	quad.mesh.size = size
	var lit := StandardMaterial3D.new()
	lit.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	lit.albedo_color = ink
	quad.material_override = lit
	quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return quad

func hang_on(bay: MeshInstance3D, up: Vector3) -> void:
	bay.add_child(self)
	var face := on_the_face(bay, up, machine.sign_faces_x)
	var box := bay.get_aabb()
	var deck := minf(box.position.dot(up), box.end.dot(up))
	transform = Transform3D(face.basis, face.origin + face.basis.z * PROUD_M + up * (deck + machine.sign_above_deck_m - box.get_center().dot(up)))

## The middle of the part's face towards the room, looking out of it; up is the way to the ring's axis, in the part's own frame.
static func on_the_face(part: MeshInstance3D, up: Vector3, faces_x := 0.0) -> Transform3D:
	var box := part.get_aabb()
	var thin := 0
	for i in 3:
		if absf(up[i]) < 0.5 and (absf(up[thin]) >= 0.5 or box.size[i] < box.size[thin]):
			thin = i
	var out := Vector3.ZERO
	out[thin] = -signf(box.get_center()[thin]) if faces_x == 0.0 else faces_x
	return Transform3D(Basis(up.cross(out).normalized(), up, out), box.get_center() + out * 0.5 * box.size[thin])

func _process(dt: float) -> void:
	var runs := machine.runs()
	if runs and not WfMachineLook.is_calm():
		_seconds += dt
	_icon.rotation.z = -TAU * TURNS_S * _seconds if machine.sign_turns else 0.0
	_icon.modulate = machine.out_ink() if runs else WfMenuLook.WARNING
	var room := (WIDE_M - ICON_M) * 0.5
	for way in _ways:
		var along := fposmod(_seconds * TRAVEL_M_S / room + way["start"], 1.0)
		var stroke: MeshInstance3D = way["node"]
		stroke.position = Vector3(way["side"] * (ICON_M * 0.5 + room * (1.0 - along if way["side"] < 0.0 else along)), 0.0, LAYER_M)
		stroke.scale = Vector3.ONE * maxf(sin(PI * along), 0.02)
		stroke.visible = runs or way["side"] < 0.0
		(stroke.material_override as StandardMaterial3D).albedo_color = machine.in_ink() if way["side"] < 0.0 else machine.out_ink()
