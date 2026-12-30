class_name WfSenseStage
extends Node3D
## The place of a room in the turning ring, for what the walk itself adds to it: x to the bow, y up from the deck, z to the right of somebody who
## looks to the bow. It hangs on one of the room's exported parts and rides the ring with it.

const MARK_INK := Color(1.0, 0.72, 0.16)
const TRAIL_INK := Color(0.45, 0.80, 1.0)
const LETTER_M := 0.0016

var host: WfExcursion
var floor_radius_m := 0.0
var part_of := Callable()               # family -> MeshInstance3D, or null

func _init(of: WfExcursion, bay: MeshInstance3D, finds_part: Callable) -> void:
	name = "SENSE_STAGE"
	host = of
	part_of = finds_part
	floor_radius_m = float(host.dyn["rings"][1]["floor_radius_m"])
	bay.add_child(self)
	basis = Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN)

## Above the curved deck: u along the ship, height, and metres along the floor from the bay's middle.
func at(u: float, height_m: float, along_m: float) -> Vector3:
	var angle := along_m / floor_radius_m
	var radius := floor_radius_m - height_m
	return Vector3(u, floor_radius_m - radius * cos(angle), -radius * sin(angle))

func along_of(place: Vector3) -> float:
	return -atan2(place.z, floor_radius_m - place.y) * floor_radius_m

func height_of(place: Vector3) -> float:
	return floor_radius_m - Vector2(floor_radius_m - place.y, place.z).length()

func on_the_axis() -> Vector3:
	return Vector3(0.0, floor_radius_m, 0.0)

## The ring's turning in this frame.
func spin_rad_s() -> Vector3:
	var frame: Dictionary = host.frames[host.ring_ids[1]]
	return Vector3.RIGHT * float(frame["rate"]) * signf((frame["axis"] as Vector3).x)

func middle_of(part: MeshInstance3D) -> Vector3:
	return global_transform.affine_inverse() * (part.global_transform * part.get_aabb().get_center())

## A place of this frame in the frame of the walking body, which stays with the ring's rest position.
func for_the_eye(place: Vector3) -> Vector3:
	var frame: Dictionary = host.frames[host.ring_ids[1]]
	var hub: Node3D = frame["node"]
	return hub.get_parent().global_transform * (frame["rest"] + hub.global_transform.affine_inverse() * (global_transform * place))

func look_at_place(place: Vector3) -> void:
	host.view_out = false
	host.draw_the_eye_to(for_the_eye(place))

func eye_in_the_room() -> Vector3:
	var frame: Dictionary = host.frames[host.ring_ids[1]]
	var hub: Node3D = frame["node"]
	var body := host.actor.global_position + host.ref_basis().y * host.EYE_UP
	var in_the_hub: Vector3 = hub.get_parent().global_transform.affine_inverse() * body - frame["rest"]
	return global_transform.affine_inverse() * (hub.global_transform * in_the_hub)

func shape(mesh: Mesh, ink: Color, place := Vector3.ZERO) -> MeshInstance3D:
	var made := MeshInstance3D.new()
	made.mesh = mesh
	made.material_override = lit(ink)
	made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	made.position = place
	add_child(made)
	return made

func words(place: Vector3, ink: Color) -> Label3D:
	var made := Label3D.new()
	made.font_size = 64
	made.outline_size = 18
	made.pixel_size = LETTER_M
	made.modulate = ink
	made.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	made.no_depth_test = true
	made.position = place
	add_child(made)
	return made

static func lit(ink: Color) -> StandardMaterial3D:
	var made := StandardMaterial3D.new()
	made.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	made.albedo_color = ink
	return made

static func ball(radius_m: float) -> SphereMesh:
	var made := SphereMesh.new()
	made.radius = radius_m
	made.height = 2.0 * radius_m
	made.radial_segments = 20
	made.rings = 10
	return made
