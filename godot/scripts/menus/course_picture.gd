class_name WfCoursePicture
extends WfAxisPicture
## The voyage as one line, from the Yard over the last stop and the ship to where it goes: what the helm can do stands where it acts, back
## along the way, on the ship, or ahead. Display of the flight only.

const YARD := 0.07
const LAST_STOP := 0.29
const SHIP := 0.55
const GOAL := 0.93
const SHIP_SHARE := 0.36
const WORLD_SHARE := 0.40
const STANDS_AT := {"yard": YARD, "last": LAST_STOP, "goal": GOAL}
const SPOTS := {"yard": Vector2(YARD, -0.55), "last": Vector2(LAST_STOP, 0.42), "goal": Vector2(GOAL, 0.6), "way": Vector2(0.80, 0.0), "clock": Vector2(0.24, 0.0),
	"bow_up": Vector2(SHIP + SHIP_SHARE * 0.5 + 0.004, 0.16), "bow_down": Vector2(SHIP + SHIP_SHARE * 0.5, -0.16)}
const ON_THE_SHIP := {"blade": "blade", "hull": "RADIATORS", "rings": "ring_a", "seen_from": "EYE"}
const SPOT_OF := {"helm.reset": "yard", "helm.back": "last", "helm.pause": "clock", "helm.practice": "blade", "helm.preview": "goal", "helm.map": "way", "helm.pitch_up": "bow_up",
	"helm.pitch_down": "bow_down", "helm.outside": "hull", "helm.inside": "rings", "helm.view": "seen_from", "helm.camera": "seen_from", "helm.clear": "seen_from", "helm.go": "goal", "helm.warp_up": "clock", "helm.steer": "bow_up"}

var voyage: WfVoyage
var _worlds := {}                       # "yard", "last" or "goal" -> WfWorldDisc

func _init(of: WfVoyage) -> void:
	voyage = of

func attach(backdrop: Control) -> void:
	var last_stop: String = voyage.port if voyage.port != "" else voyage.last_port.get("port", "")
	var stands := {"yard": "LUNA_YARD", "last": last_stop if last_stop != "LUNA_YARD" else "", "goal": voyage.target}
	for at in stands:
		var id: String = stands[at]
		if id == "" or voyage.destinations[id]["body"] == null:
			continue
		_worlds[at] = {"disc": WfWorldDisc.new(), "id": id}
		backdrop.add_child(_worlds[at]["disc"])

func spot_at(name: String) -> Vector2:
	if name == "last" and not _worlds.has("last"):
		return Vector2(YARD, 0.55)
	if ON_THE_SHIP.has(name) and drawing.size.x > 0.0:
		var ship := WfShipDrawing.reach_m()
		var at := WfShipDrawing.spot_m(ON_THE_SHIP[name])
		var long := SHIP_SHARE * (drawing.size.y if upright else drawing.size.x)
		var k := long / ship.size.x
		var half_across := (drawing.size.x if upright else drawing.size.y) * 0.5
		return Vector2(SHIP + (at.x - ship.get_center().x) * k / (long / SHIP_SHARE), at.y * k / half_across)
	return SPOTS.get(name, Vector2(SHIP, 0.0))

func _ship_area() -> Rect2:
	var middle := on_screen(Vector2(SHIP, 0.0))
	var long := SHIP_SHARE * (drawing.size.y if upright else drawing.size.x)
	var across := long * WfShipDrawing.reach_m().size.y / WfShipDrawing.reach_m().size.x
	var ship := Vector2(across, long) if upright else Vector2(long, across)
	return Rect2(middle - ship * 0.5, ship)

func _world_px() -> float:
	return clampf((drawing.size.x if upright else drawing.size.y) * WORLD_SHARE, 14.0, 34.0)

func arrange(places: Array, within: Rect2) -> void:
	super(places, within)
	for at in _worlds:
		var disc: WfWorldDisc = _worlds[at]["disc"]
		var body: String = voyage.destinations[_worlds[at]["id"]]["body"]
		disc.position = on_screen(Vector2(STANDS_AT[at], 0.0))
		disc.show_world(body.trim_suffix("_BARYCENTRE"), _world_px() * (0.7 if at == "last" else 1.0) * (0.75 if body == "SATURN" else 1.0))
		disc.light_from(Vector2(-0.8, -0.6))

func draw_scene(on: CanvasItem) -> void:
	var stern := on_screen(Vector2(SHIP - SHIP_SHARE * 0.5, 0.0))
	var bow := on_screen(Vector2(SHIP + SHIP_SHARE * 0.5, 0.0))
	var world := _world_px()
	var flown_from := on_screen(Vector2(YARD, 0.0)).move_toward(stern, world + 5.0)
	on.draw_line(flown_from, stern, Color(WfMenuLook.HERE, 0.6), 1.8, true)
	if _worlds.has("last"):
		on.draw_circle(on_screen(Vector2(LAST_STOP, 0.0)), world * 0.7 + 3.0, WfMenuLook.SPACE, true, -1.0, true)
	WfMenuLook.dashes(on, WfSolarChart._even(PackedVector2Array([bow, on_screen(Vector2(GOAL, 0.0)).move_toward(bow, world + 5.0)])), WfMenuLook.CHOSEN, 1.8, 6.0)
	WfShipDrawing.put(on, WfShipDrawing.fit(_ship_area(), upright))
	_draw_the_yard(on, on_screen(Vector2(YARD, 0.0)), world)
	if not _worlds.has("goal"):
		on.draw_arc(on_screen(Vector2(GOAL, 0.0)), world * 0.75, 0.0, TAU, 40, Color(WfMenuLook.CHOSEN, 0.8), 1.6, true)
		WfMenuLook.write(on, "?", on_screen(Vector2(GOAL, 0.0)), 20, WfMenuLook.CHOSEN)

func _draw_the_yard(on: CanvasItem, middle: Vector2, world: float) -> void:
	var reach := world * 1.35
	for side in [-1.0, 1.0]:
		var rail := [middle + Vector2(-reach, side * world * 1.12), middle + Vector2(reach, side * world * 1.12)]
		on.draw_line(rail[0], rail[1], WfMenuLook.EDGE, 1.6, true)
		for i in 5:
			var x := lerpf(-reach, reach, i / 4.0)
			on.draw_line(middle + Vector2(x, side * world * 1.12), middle + Vector2(x, side * world * 1.30), WfMenuLook.EDGE, 1.2, true)
