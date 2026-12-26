class_name WfViewCarry
extends RefCounted
## The eye's way from the last picture of one view into the first pictures of the next, where both show the same place in the ship.

const EASES_S := 1.4
const LONGEST_STEP_S := 0.05
const SAME_PLACE_M := 6.0

static var last_eye := Transform3D()
static var last_fov_deg := 0.0

var _from := Transform3D()
var _from_fov_deg := 0.0
var _eased_s := EASES_S

static func leave(cam: Camera3D) -> void:
	last_fov_deg = 0.0 if cam == null else cam.fov
	if cam != null:
		last_eye = cam.global_transform.orthonormalized()

func take_over() -> void:
	if last_fov_deg == 0.0:
		return
	_from = last_eye
	_from_fov_deg = last_fov_deg
	_eased_s = 0.0

func ease(cam: Camera3D, dt: float) -> void:
	if _eased_s >= EASES_S:
		return
	var there := cam.global_transform.orthonormalized()
	if there.origin.distance_to(_from.origin) > SAME_PLACE_M:
		_eased_s = EASES_S
		return
	_eased_s += minf(dt, LONGEST_STEP_S)
	var share := smoothstep(0.0, EASES_S, _eased_s)
	cam.global_transform = _from.interpolate_with(there, share)
	cam.fov = lerpf(_from_fov_deg, cam.fov, share)
