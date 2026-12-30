class_name WfComingBay
extends MeshInstance3D
## A plain front on the corridor's forward wall of ring A, where a bay is still to be built. A machine's panel stands at it while it is tried
## (-- --with-coming-bays); without that nothing of it is in the ship. PROTOTYPE sizes.

const FRONT_M := Vector3(0.06, 1.9, 0.9)        # along the axle, up, round the ring
const PASSAGE_M := 0.9
const MIDDLE_DOOR := "CIRC.AC2"
const MIDDLE_DOOR_DEG := 180.0

static func stand(host: Node, at_deg: float) -> WfComingBay:
	var frame: Dictionary = host.frames[host.ring_ids[0]]
	var door: Dictionary = host.circ_doors[MIDDLE_DOOR]["rec"]
	var from_axle := WfLine.g(door["centre_m"]) - (frame["rest"] as Vector3)
	var on_deck := from_axle.rotated(Vector3.RIGHT, deg_to_rad(at_deg - MIDDLE_DOOR_DEG))
	var up := -Vector3(0.0, on_deck.y, on_deck.z).normalized()
	var bay := WfComingBay.new()
	bay.name = "COMING_BAY_%d" % roundi(at_deg)
	bay.mesh = BoxMesh.new()
	(bay.mesh as BoxMesh).size = FRONT_M
	var painted := StandardMaterial3D.new()
	painted.albedo_color = WfMenuLook.LIFTED
	bay.material_override = painted
	var sinks := float(door["half_m"][1]) - FRONT_M.y * 0.5
	bay.transform = Transform3D(Basis(Vector3.RIGHT, up, Vector3.RIGHT.cross(up)), on_deck - up * sinks + Vector3.RIGHT * (PASSAGE_M - FRONT_M.x) * 0.5)
	frame["node"].add_child(bay)
	return bay
