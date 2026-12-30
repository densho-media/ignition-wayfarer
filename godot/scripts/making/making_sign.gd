class_name WfMakingSign
extends WfMachineSign
## The lit sign of a making room: the colours run as on a machine's sign, its picture stands upright.

func _process(dt: float) -> void:
	super(dt)
	_icon.rotation.z = 0.0

## In the frame of the turning ring; `up` leads to the ring's axis, `out` to the reader.
func stand_at(place: Vector3, up: Vector3, out: Vector3) -> void:
	transform = Transform3D(Basis(up.cross(out), up, out), place + out * PROUD_M)
