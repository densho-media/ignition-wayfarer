class_name WfDronePicture
extends WfMenuPicture
## The drone on its bench, drawn from the shapes of the ship's own one: its lid lifts, its arm comes off. Under it the way to the job, with the
## drone and the person on it.

const BENCH_SHARE := 0.72
const GAP_PX := 8.0
const ROOM_FOR_THE_LID := 1.45          # of the shut drone's height
const PART_ICONS := {"battery": "battery", "drives": "machines", "avionics": "atom"}
const PART_NAMES := {"battery": "battery", "drives": "drives", "avionics": "brain"}
const PART_INKS := {"battery": WfMenuLook.CHOSEN, "drives": WfMenuLook.COOLANT, "avionics": WfMachineLook.GOOD}
const ARM_AWAY_M := Vector2(0.30, -0.02)
const ROOM_FOR_THE_ARM_M := 0.24
const DISC_PX := 15.0

var room

func _init(of: WfMakingRoom) -> void:
	room = of

func draw(on: CanvasItem) -> void:
	var tall := area.size.y - GAP_PX
	_draw_the_bench(on, Rect2(area.position, Vector2(area.size.x, tall * BENCH_SHARE)))
	_draw_the_errand(on, Rect2(area.position + Vector2(0, tall * BENCH_SHARE + GAP_PX), Vector2(area.size.x, tall * (1.0 - BENCH_SHARE))))

func _draw_the_bench(on: CanvasItem, within: Rect2) -> void:
	var shapes: Dictionary = room.numbers
	var seen := outline_of(shapes)
	var px_a_metre := minf(within.size.y / (seen.size.y * ROOM_FOR_THE_LID), within.size.x / (seen.size.x + ROOM_FOR_THE_ARM_M))
	var middle := Vector2(within.get_center().x - (seen.get_center().x + ROOM_FOR_THE_ARM_M * 0.35) * px_a_metre, within.end.y - seen.end.y * px_a_metre - 4.0)
	if room.trip in [room.Trip.OUT, room.Trip.WORKS, room.Trip.HOME]:
		_draw_faces(on, shapes["body"], middle, px_a_metre, Vector2.ZERO, 0.22)
		return
	_draw_faces(on, shapes["body"], middle, px_a_metre)
	if room.lid > 0.05:
		for part in shapes["inside"]:
			_draw_the_part(on, part, middle, px_a_metre)
	_draw_faces(on, shapes["lid"], middle, px_a_metre, Vector2(0, -float(shapes["lid_lift_m"]) * room.lid))
	_draw_faces(on, shapes["arm"], middle, px_a_metre, _arm_at(shapes), 1.0, WfMenuLook.WARNING if room.arm == room.Arm.WORN or (room.arm == room.Arm.OFF and room.arm_away < 1.0) else WfMachineLook.GOOD)

func _arm_at(shapes: Dictionary) -> Vector2:
	return Vector2(0, -float(shapes["lid_lift_m"]) * room.lid).lerp(ARM_AWAY_M, room.arm_away)

static func outline_of(shapes: Dictionary) -> Rect2:
	var box := Rect2()
	for group in ["body", "lid", "arm"]:
		for face in shapes[group]:
			for p in face["at"]:
				box = box.expand(Vector2(p[0], p[1])) if box.has_area() or box.position != Vector2.ZERO else Rect2(p[0], p[1], 0.0001, 0.0001)
	return box

static func _draw_faces(on: CanvasItem, faces: Array, middle: Vector2, px_a_metre: float, by := Vector2.ZERO, solid := 1.0, tint := Color.WHITE) -> void:
	for face in faces:
		var outline := WfMakingLook.moved(face["at"], middle, px_a_metre, by)
		if Geometry2D.triangulate_polygon(outline).is_empty():
			continue
		var ink := Color(face["ink"][0], face["ink"][1], face["ink"][2]).lerp(tint, 0.0 if tint == Color.WHITE else 0.45)
		on.draw_colored_polygon(outline, Color(ink, solid))

func _draw_the_part(on: CanvasItem, part: Dictionary, middle: Vector2, px_a_metre: float) -> void:
	var outline := WfMakingLook.moved(part["at"], middle, px_a_metre)
	var ink: Color = PART_INKS[part["name"]]
	var centre := (outline[0] + outline[2]) * 0.5
	on.draw_colored_polygon(outline, Color(ink.darkened(0.35), room.lid))
	WfMenuIcons.put(on, PART_ICONS[part["name"]], centre, 20.0, Color(WfMenuLook.INK, room.lid))

func _draw_the_errand(on: CanvasItem, within: Rect2) -> void:
	var y := within.get_center().y - 6.0
	var home := Vector2(within.position.x + within.size.x * 0.2, y)
	var job := Vector2(within.end.x - within.size.x * 0.14, y)
	on.draw_line(home, job, WfMenuLook.LINE, 2.0, true)
	var is_door: bool = room.job == room.Job.DOOR
	var done: bool = room.finished_all() or room.trip == room.Trip.PERSON_HOME or (room.trip == room.Trip.HOME and not room.slipped and not room.looked)
	draw_disc(on, job, "shut" if is_door else "filter", WfMachineLook.GOOD if done else WfMenuLook.WARNING)
	WfMenuLook.write(on, "stuck door" if is_door else "filter", job + Vector2(0, DISC_PX + 9.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	var person := home - Vector2(within.size.x * 0.12, 0)
	var drone := home
	match room.trip:
		room.Trip.OUT: drone = home.lerp(job, room.trip_share * 0.88)
		room.Trip.WORKS: drone = home.lerp(job, 0.88)
		room.Trip.HOME: drone = home.lerp(job, 0.88 * (1.0 - room.trip_share))
		room.Trip.PERSON_OUT: person = person.lerp(job, room.trip_share * 0.88)
		room.Trip.PERSON_HOME: person = person.lerp(job, 0.88 * (1.0 - room.trip_share))
	draw_disc(on, person, "walk", WfMenuLook.CHOSEN)
	draw_disc(on, drone, "drone", WfMenuLook.INK)
	WfMenuLook.write(on, "dock", home + Vector2(0, DISC_PX + 9.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)

static func draw_disc(on: CanvasItem, at: Vector2, icon: String, ink: Color) -> void:
	on.draw_circle(at, DISC_PX, WfMenuLook.RAISED, true, -1.0, true)
	on.draw_arc(at, DISC_PX, 0.0, TAU, 32, ink, 1.6, true)
	WfMenuIcons.put(on, icon, at, 19.0, ink)

static func reason(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var y := within.get_center().y
	var home := Vector2(within.position.x + within.size.x * 0.16, y)
	var job := Vector2(within.end.x - within.size.x * 0.14, y)
	var goes := home.lerp(job, 0.4 + 0.3 * sin(now_s * 0.8))
	on.draw_line(home, job, WfMenuLook.LINE, 2.0, true)
	draw_disc(on, job, "alert", WfMenuLook.WARNING)
	if with_it:
		draw_disc(on, goes, "drone", WfMachineLook.GOOD)
		WfMachineLook.person(on, home - Vector2(0, 12.0), minf(within.size.y * 0.13, 20.0), 0.0)
	else:
		WfMachineLook.person(on, goes - Vector2(0, 12.0), minf(within.size.y * 0.13, 20.0), 0.9)
