class_name WfRoofHatch
extends RefCounted
## The ship's own cover over the hatch in the ring's roof: it slides along the roof about the ring's axis and carries its hand wheel with it.

const SHUT_POSE := "roof_hatch_shut"

var share := 0.0

var _slides_rad := 0.0
var _parts: Array[Node3D] = []

static func of(spec: Dictionary, by_source: Dictionary) -> WfRoofHatch:
	var hatch := WfRoofHatch.new()
	hatch._slides_rad = float(spec["slides_rad"])
	for name in [spec["cover"], spec["wheel"]]:
		var part: Node3D = by_source.get(name)
		if part == null:
			push_error("RING-EXIT: %s is not in the package" % name)
			continue
		if not part.has_meta(SHUT_POSE):
			part.set_meta(SHUT_POSE, part.transform)
		hatch._parts.append(part)
	hatch.open(0.0)
	return hatch

func open(to: float) -> void:
	share = to
	var slid := Transform3D(Basis(Vector3.RIGHT, _slides_rad * smoothstep(0.0, 1.0, share)), Vector3.ZERO)
	for part in _parts:
		part.transform = slid * (part.get_meta(SHUT_POSE) as Transform3D)
