extends SceneTree
## Check of the celestial renderer's pictures (#197), on a display:
##   xvfb-run godot --path godot --rendering-driver opengl3 --fixed-fps 60 --script res://scripts/celestial/check_celestial_frames.gd
## Measures the rendered pixels: disc sizes, the horizon beside a surface, steadiness far from the Sun, approaches without a jump, and the
## place of drawn members.

const SIDE := 640
const FIELD_DEG := 45.0
const J2035 := 2464571.5
const LIT := 0.02

var failures := 0
var figures := {}
var view
var camera: Camera3D
var pixel_rad := 2.0 * tan(deg_to_rad(FIELD_DEG) / 2.0) / SIDE

func _init() -> void:
	_run.call_deferred()

func _run() -> void:
	root.size = Vector2i(SIDE, SIDE)
	camera = Camera3D.new()
	camera.fov = FIELD_DEG
	camera.far = 5000.0
	camera.environment = Environment.new()
	camera.environment.background_mode = Environment.BG_COLOR
	camera.environment.background_color = Color.BLACK
	root.add_child(camera)
	view = load("res://scripts/celestial/celestial_view.gd").new().setup(load("res://scripts/solar/solar_catalogue.gd").from_file())
	view.guide_strength = 0.0
	root.add_child(view)
	await _disc_sizes()
	await _horizon()
	await _steadiness()
	await _approaches()
	await _member_places()
	print("celestial pictures: ", JSON.stringify(figures))
	print("celestial frames: %s" % ("PASS" if failures == 0 else "FAIL, %d problems" % failures))
	quit(1 if failures else 0)

func _expect(condition: bool, what: String) -> void:
	if not condition:
		failures += 1
		print("FAIL ", what)

func _picture(eye: PackedFloat64Array, to_scene: Basis, jd := J2035) -> Image:
	view.place(eye, jd, to_scene, pixel_rad)
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()

## The eye on the Sun's side of a body, so its whole disc is lit.
func _sunward(id: String, distance_m: float, jd := J2035) -> PackedFloat64Array:
	var at: PackedFloat64Array = view.states.place(id, jd)
	var out: float = WfCelestialStates.length(at)
	return PackedFloat64Array([at[0] * (1.0 - distance_m / out), at[1] * (1.0 - distance_m / out), at[2] * (1.0 - distance_m / out)])

func _towards(eye: PackedFloat64Array, id: String, jd := J2035) -> Basis:
	return WfCelestialView.facing(WfCelestialStates.between(eye, view.states.place(id, jd)))

func _radius_m(id: String) -> float:
	return WfCelestialLooks.radius(id, view.states.catalogue.bodies[id])["radius_m"]

## {"light", "area", "centre"} of a picture, or of the part within `around` pixels of its middle.
static func _measure(picture: Image, around := SIDE) -> Dictionary:
	picture.convert(Image.FORMAT_L8)
	var data := picture.get_data()
	var light := 0.0
	var area := 0
	var centre := Vector2.ZERO
	var from := maxi(SIDE / 2 - around, 0)
	var to := mini(SIDE / 2 + around, SIDE)
	for y in range(from, to):
		for x in range(from, to):
			var value := data[y * SIDE + x] / 255.0
			if value > 0.0:
				light += value
				centre += value * Vector2(x + 0.5, y + 0.5)
				area += 1 if value > LIT else 0
	return {"light": light, "area": area, "centre": centre / maxf(light, 1e-9)}

func _disc_sizes() -> void:
	var worst_px := 0.0
	for id in ["CALLISTO", "TITANIA", "SEDNA"]:
		for wanted_px in [4.0, 15.0, 60.0, 180.0, 290.0]:
			var distance: float = _radius_m(id) / sin(atan(wanted_px * pixel_rad))
			var eye := _sunward(id, distance)
			await _picture(eye, _towards(eye, id))
			var got := _measure(await _picture(eye, _towards(eye, id)))
			worst_px = maxf(worst_px, absf(sqrt(got["area"] / PI) - wanted_px))
	figures["disc_radius_error_px"] = worst_px
	_expect(worst_px < 1.0, "a disc has its true size to a pixel, from 4 to 290 pixels (%.2f px off)" % worst_px)

## The horizon stands where geometry puts it, from two radii up to a millionth of a radius above the ground.
func _horizon() -> void:
	var worst_px := 0.0
	for id in ["CALLISTO", "SEDNA"]:
		for height_share in [1.0, 0.1, 0.01, 1e-4, 1e-6]:
			var radius := _radius_m(id)
			var eye := _sunward(id, radius * (1.0 + height_share))
			var down := WfCelestialView._vector(WfCelestialStates._unit(WfCelestialStates.between(eye, view.states.place(id, J2035))))
			var below := asin(1.0 / (1.0 + height_share))
			var side := down.cross(Vector3(0, 0, 1)).normalized()
			var ahead := down.rotated(side, below)
			var right := ahead.cross(-down).normalized()
			var up := right.cross(ahead)
			var picture := await _picture(eye, Basis(right, up, -ahead).transposed())
			picture.convert(Image.FORMAT_L8)
			var column := 0.0
			for y in SIDE:
				column += 1.0 if picture.get_pixel(SIDE / 2, y).r > 0.02 else 0.0
			var off := absf(SIDE - column - SIDE / 2.0)
			worst_px = maxf(worst_px, off)
			if off > 1.5:
				print("  horizon of %s from %s radii up: %.1f px off" % [id, height_share, off])
	figures["horizon_error_px"] = worst_px
	_expect(worst_px <= 1.5, "the horizon stands where geometry puts it (%.1f px off)" % worst_px)

## A disc 80 AU from the Sun follows an eye that moves by an eighth of a pixel a frame.
func _steadiness() -> void:
	var worst_px := 0.0
	for id in ["SEDNA", "ERIS"]:
		var distance := _radius_m(id) / sin(12.0 * pixel_rad)
		var start := _sunward(id, distance)
		var facing := _towards(start, id)
		var across := facing.transposed() * Vector3.RIGHT
		var first := Vector2.ZERO
		for step in 24:
			var by := distance * pixel_rad * step / 8.0
			var eye := PackedFloat64Array([start[0] + across.x * by, start[1] + across.y * by, start[2] + across.z * by])
			if step == 0:
				await _picture(eye, facing)
			var centre: Vector2 = _measure(await _picture(eye, facing), 40)["centre"]
			if step == 0:
				first = centre
			worst_px = maxf(worst_px, (centre - first - Vector2(-step / 8.0, 0.0)).length())
	figures["steadiness_px"] = worst_px
	_expect(worst_px < 0.12, "a far disc moves smoothly under a slow eye (%.3f px off)" % worst_px)

## Closing in by 3 % a frame, a body's light must follow its size with no jump where a point becomes a disc, a map or a shape.
func _approaches() -> void:
	for id in ["MOON", "EROS", "SATURN", "PLUTO"]:
		var before := {}
		var last_ratio := 0.0
		var worst := 0.0
		var worst_at := 0.0
		var forms := {}
		var px := 0.3
		while px < 150.0:
			var eye := _sunward(id, _radius_m(id) / sin(atan(px * pixel_rad)))
			var got := _measure(await _picture(eye, _towards(eye, id)), int(px * 2.6) + 5)
			if not before.is_empty() and px > 1.0:
				var ratio: float = log(maxf(got["light"], 1e-3) / maxf(before["light"], 1e-3))
				if last_ratio != 0.0 and absf(ratio - last_ratio) > worst:
					worst = absf(ratio - last_ratio)
					worst_at = px
				last_ratio = ratio
			before = got
			if view.shown.has(id):
				forms[view.shown[id]["form"]] = true
			px *= 1.03
		figures["approach_%s" % id.to_lower()] = {"largest_jump_share": worst, "at_px": worst_at, "forms": forms.keys()}
		_expect(worst < 0.08, "%s grows without a jump (%.1f %% of its light, at %.1f px)" % [id, 100.0 * worst, worst_at])

## Drawn members of the main belt light the pixels where the catalogue puts them.
func _member_places() -> void:
	view.guide_strength = 1.0
	var eye := PackedFloat64Array([0.0, -5.0 * WfSolarCatalogue.AU_M, 6.0 * WfSolarCatalogue.AU_M])
	var facing := WfCelestialView.facing(WfCelestialStates.between(eye, PackedFloat64Array([0.0, 0.0, 0.0])))
	view.guides.visible = false
	var picture: Image
	for frame in 400:
		picture = await _picture(eye, facing)
		if frame > 5 and view.populations.members_drawn() >= 3000:
			break
	var asked := 0
	var found := 0
	var by_chance := 0
	for index in 400:
		var member: PackedFloat64Array = view.states.catalogue.population_sample("MAIN_BELT", index, J2035)["position_m"]
		var way := facing * WfCelestialView._vector(WfCelestialStates._unit(WfCelestialStates.between(eye, member)))
		if way.z > -0.1:
			continue
		var at := Vector2(way.x, -way.y) / -way.z / pixel_rad + Vector2.ONE * SIDE / 2.0
		if not Rect2(20, 20, SIDE - 40, SIDE - 40).has_point(at):
			continue
		asked += 1
		found += 1 if _lit_near(picture, at) else 0
		by_chance += 1 if _lit_near(picture, at + Vector2(9.0, 7.0)) else 0
	figures["members_found"] = {"asked": asked, "found": found, "found_beside": by_chance}
	_expect(asked > 100 and found == asked and by_chance < 0.6 * asked, "dots stand at the catalogue's places (%d of %d, %d by chance)" % [found, asked, by_chance])

static func _lit_near(picture: Image, at: Vector2) -> bool:
	for dy in [-1, 0, 1]:
		for dx in [-1, 0, 1]:
			if picture.get_pixel(int(at.x) + dx, int(at.y) + dy).get_luminance() > 0.05:
				return true
	return false
