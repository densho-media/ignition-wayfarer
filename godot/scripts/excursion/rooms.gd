class_name WfRooms
extends RefCounted
## The rooms' plain names in the walk's texts, signs and maps, taken from each compartment's function in the rig's circulation stage.

const NAMES := {"HABITATION": "Berths", "WORK_MEDICAL_OPS": "Workshop and medical", "LIFE_SUPPORT_GARDEN_COMMON": "Garden and mess"}
const SHORT_NAMES := {"HABITATION": "Berths", "WORK_MEDICAL_OPS": "Workshop", "LIFE_SUPPORT_GARDEN_COMMON": "Garden"}
const PURPOSES := {"HABITATION": "where the crew sleeps", "WORK_MEDICAL_OPS": "repairs, treatment and ship operations",
	"LIFE_SUPPORT_GARDEN_COMMON": "plants, air recycling and the shared table"}
const SECTORS := 3

static func _function_of(circuit: Dictionary, sector_id: String) -> String:
	for q in circuit["compartments"]:
		if str(q["id"]) == sector_id:
			return str(q.get("function", ""))
	return ""

static func name_of(circuit: Dictionary, sector_id: String) -> String:
	return NAMES.get(_function_of(circuit, sector_id), sector_id)

static func short_name_of(circuit: Dictionary, sector_id: String) -> String:
	return SHORT_NAMES.get(_function_of(circuit, sector_id), sector_id)

static func purpose_of(circuit: Dictionary, sector_id: String) -> String:
	return PURPOSES.get(_function_of(circuit, sector_id), "")

static func with_ring(room: String, ring: int) -> String:
	return "%s, ring %s" % [room, "AB"[ring]]

## Where a circulation door leads for someone who goes through it toward `between[side]` (between is in ring order).
static func beyond(circuit: Dictionary, between: Array, side: int) -> String:
	var next_id := str(between[side])
	for q in circuit["compartments"]:
		if str(q["id"]) == next_id and q["kind"] == "corridor":
			var after := int(q["fill"]) % SECTORS + 1 if side == 1 else int(q["fill"])
			return "To " + name_of(circuit, "%s%d" % [next_id.left(1), after])
	return name_of(circuit, next_id)
