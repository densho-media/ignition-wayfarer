class_name WfRingTells
extends RefCounted
## What a visitor notices of the live ring while walking in it: lamps that go dark with their load, and a word when it gets too warm or the air goes
## stale. Display only.

const LAMPS_OF := {"LIGHT": ["cabin", "task", "ring", "living"], "GARDEN": ["grow", "daylight"]}     # load -> light classes; the floor's lights stay on
const PIVOT_OF := {"A": "WF.ROTOR.1", "B": "WF.ROTOR.2"}
const ALL_LAYERS := 0xFFFFF

var live: WfLiveRing
var _host: Node
var _lamps := {}                        # ring + load -> [{"mesh", "light"}]
var _dark := {}                         # ring + load -> true
var _told := {}

func _init(of: WfLiveRing, host: Node, manifest: Dictionary) -> void:
	live = of
	_host = host
	var lit_by := {}
	for lamp in host.lamps:
		lit_by[str(lamp.get_parent().name)] = lamp
	for record in manifest.get("nodes", []):
		if not lit_by.has(record["node"]):
			continue
		for ring in PIVOT_OF:
			for load_id in LAMPS_OF:
				if record.get("frame", "") == PIVOT_OF[ring] and record["light"]["class"] in LAMPS_OF[load_id]:
					_lamps.get_or_add(ring + load_id, []).append(lit_by[record["node"]])
	host.tree_exiting.connect(_light_everything)

func lamps_on(ring: String, load_id: String) -> Array:
	return _lamps.get(ring + load_id, [])

func update(zone: String, may_speak: bool) -> void:
	if not live.ready():
		return
	for ring in PIVOT_OF:
		for load_id in LAMPS_OF:
			_set_dark(ring + load_id, not live.has_power(ring, load_id))
	if may_speak and zone.begins_with("RING_"):
		_speak_of(zone.right(1))

func _set_dark(lamps: String, dark: bool) -> void:
	if _dark.get(lamps, false) == dark:
		return
	_dark[lamps] = dark
	for lamp: OmniLight3D in _lamps.get(lamps, []):
		lamp.light_cull_mask = 0 if dark else ALL_LAYERS
		var fixture := lamp.get_parent() as MeshInstance3D
		if fixture.mesh.get_surface_count() == 1:
			fixture.material_override = _unlit(fixture) if dark else null

static func _unlit(fixture: MeshInstance3D) -> BaseMaterial3D:
	var glass := (fixture.get_active_material(0) as BaseMaterial3D).duplicate() as BaseMaterial3D
	glass.emission_enabled = false
	return glass

## The ship's parts are shared with the other views, so they get their light back when this walk leaves.
func _light_everything() -> void:
	for lamps in _dark:
		_set_dark(lamps, false)

func _speak_of(ring: String) -> void:
	var now := {}
	if not live.has_power(ring, "LIGHT"):
		now["lights"] = "The lights of ring %s are out." % ring
	if live.is_too_warm(ring):
		now["heat"] = "It gets warm in here, %.0f °C. The ring keeps its heat." % live.celsius(ring)
	if live.is_stale(ring):
		now["air"] = "The air is stale here. CO₂ gathers."
	var unheard := now.keys().filter(func(tell): return not _told.has(ring + tell)).map(func(tell): return now[tell])
	if not unheard.is_empty():
		_host.say(" ".join(unheard))
	for tell in ["lights", "heat", "air"]:
		if now.has(tell):
			_told[ring + tell] = true
		else:
			_told.erase(ring + tell)

## How the ring fares, while something is wrong with it.
func line(zone: String) -> String:
	if not live.ready() or not zone.begins_with("RING_"):
		return ""
	var ring := zone.right(1)
	var out := []
	if live.is_too_warm(ring):
		out.append("%.0f °C" % live.celsius(ring))
	if live.is_stale(ring):
		out.append("CO₂ %.1f %%" % (100.0 * live.co2_share(ring)))
	if not live.has_power(ring, "LIGHT"):
		out.append("lights out")
	return "" if out.is_empty() else "Ring %s: %s" % [ring, ", ".join(out)]
