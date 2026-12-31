class_name WfAtlasPoints
extends WfMachinePoints
## The Atlas beside the learning points and the machines: its table in ring A, and a rule's own place in a bay that has a room and no machine.
## Whatever a visitor opens in the rings marks its bay as explored. Without the Atlas room in the ship (or --with-atlas) nothing of it shows.

const TABLE := "Prod_RA_ATL_Table"
const RING_MAP := "Prod_RA_ATL_Ring_Map"
const TABLE_RING := "RING_A"
const TABLE_BAY_DEG := 45
const TABLE_FORWARD_M := 0.35           # where it stands in for the table while the bay is shut
const TABLE_ABOVE_DECK_M := 0.9
const REACH_M := 1.75
const LEFT_BEHIND_REACHES := 1.5

var atlas: WfAtlas = null
var atlas_sheet: WfAtlasSheet = null
var places: Array = []                  # of {"title", "ring", "mesh" or "stands", "rule": WfAtlasRule or null for the table}

func _init(by_name: Dictionary, layer: CanvasLayer, owner: Node, manifest: Dictionary) -> void:
	super(by_name, layer, owner, manifest)
	var exported := _exported_parts(by_name, manifest)
	if WfExcursion.training_requested() or not (exported.has(TABLE) or WfTrial.on("atlas")):
		return
	atlas = WfAtlas.new(host.stages["circuit"])
	for i in stations.size() + machines.size():
		var ring: String = machine_at(i).ring if is_machine(i) else stations[i]["rec"]["ring"]
		atlas.note_open(ring, atlas.bay_at(ring, centre(i)))
	places.append({"title": "Atlas", "ring": TABLE_RING, "rule": null, "mesh": exported.get(TABLE), "stands": atlas.place_in(TABLE_RING, TABLE_BAY_DEG, TABLE_FORWARD_M,
		float(atlas.circuits[TABLE_RING]["floor_radius_m"]) - TABLE_ABOVE_DECK_M)})
	for rule in atlas.rules:
		if exported.has(rule.stands_at):
			atlas.note_open(rule.ring, rule.bay_deg)
			places.append({"title": rule.name, "ring": rule.ring, "rule": rule, "mesh": exported[rule.stands_at]})
	atlas_sheet = WfAtlasSheet.new(atlas, self)
	atlas_sheet.stand_over(layer)
	atlas_sheet.left.connect(close)
	if exported.has(RING_MAP):
		WfAtlasWall.new(atlas).hang_on(exported[RING_MAP], _up_in(exported[RING_MAP]))
	if WfAtlasCheck.asked():
		_atlas_check = WfAtlasCheck.new()
		_atlas_check.run(owner)

var _atlas_check: WfAtlasCheck = null

static func _exported_parts(by_name: Dictionary, manifest: Dictionary) -> Dictionary:
	var found := {}
	for record in manifest.get("nodes", []):
		var mesh := _mesh(by_name.get(str(record.get("node", ""))))
		if mesh != null:
			found[str(record.get("source_name", ""))] = mesh
	return found

func _first_place() -> int:
	return stations.size() + machines.size()

func is_of_the_atlas(i: int) -> bool:
	return not places.is_empty() and i >= _first_place()

func is_machine(i: int) -> bool:
	return super(i) and not is_of_the_atlas(i)

func _place(i: int) -> Dictionary:
	return places[i - _first_place()]

func centre(i: int) -> Vector3:
	if not is_of_the_atlas(i):
		return super(i)
	return centre_of(_place(i)["mesh"]) if _place(i).get("mesh") != null else _place(i)["stands"]

func in_reach(p: Vector3, zone: String) -> int:
	if is_of_the_atlas(open):
		return open if zone == _place(open)["ring"] and p.distance_to(centre(open)) <= LEFT_BEHIND_REACHES * REACH_M else -1
	var found := super(p, zone)
	if found >= 0 or open >= 0:
		return found
	for i in range(_first_place(), _first_place() + places.size()):
		if zone == _place(i)["ring"] and p.distance_to(centre(i)) < REACH_M:
			return i
	return -1

func all_count() -> int:
	return super() + places.size()

func id_of(i: int) -> String:
	return str(_place(i)["title"]) if is_of_the_atlas(i) else super(i)

func ring_of(i: int) -> String:
	return _place(i)["ring"] if is_of_the_atlas(i) else super(i)

func icon_of(i: int) -> String:
	return "map" if is_of_the_atlas(i) else super(i)

func kind_of(i: int) -> String:
	return "room" if is_of_the_atlas(i) else super(i)

func title(i: int) -> String:
	return _place(i)["title"] if is_of_the_atlas(i) else super(i)

func offer(i: int) -> String:
	return title(i).to_lower() if is_of_the_atlas(i) else super(i)

func short_offer(i: int) -> String:
	return title(i).to_lower() if is_of_the_atlas(i) else super(i)

func next_label() -> String:
	return atlas_sheet.main_name() if is_of_the_atlas(open) else super()

func page() -> Control:
	return atlas_sheet if atlas_sheet != null and atlas_sheet.visible else super()

func advance(i: int) -> String:
	if not is_of_the_atlas(i):
		var shown := super(i)
		if atlas != null and open == i:
			var ring: String = machine_at(i).ring if is_machine(i) else stations[i]["rec"]["ring"]
			atlas.explore(ring, atlas.bay_at(ring, centre(i)))
		return shown
	if open == i:
		atlas_sheet.press_the_main()
		return atlas_sheet.main_name() if atlas_sheet.visible else ""
	close()
	open = i
	var rule: WfAtlasRule = _place(i)["rule"]
	if rule == null:
		atlas.explore(TABLE_RING, TABLE_BAY_DEG)
		atlas_sheet.open_at_the_map()
	else:
		atlas.explore(rule.ring, rule.bay_deg)
		atlas_sheet.open_at_rule(rule)
	return title(i)

func close() -> void:
	if not is_of_the_atlas(open):
		super()
		return
	open = -1
	atlas_sheet.close()

func remote_camera() -> Dictionary:
	return {} if is_of_the_atlas(open) else super()

func showing_outside() -> bool:
	return not is_of_the_atlas(open) and super()

func update(p: Vector3, zone: String, size: Vector2) -> void:
	if not is_of_the_atlas(open):
		super(p, zone, size)
	elif in_reach(p, zone) != open:
		close()
