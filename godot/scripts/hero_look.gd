class_name WfHeroLook
## The hero look's light for every scene that shows the ship from outside (manifest look.hero, data/wayfarer_3d.toml [look.hero]): key light,
## fill light, starry sky and tone mapping. The web pages read the same record (web/viewer/hero-look.js). Presentation only.

const SKY := preload("res://shaders/hero_sky.gdshader")

static func record() -> Dictionary:
	return WfSession.manifest().get("look", {}).get("hero", {})

static func environment(hero: Dictionary) -> Environment:
	var sky_material := ShaderMaterial.new()
	sky_material.shader = SKY
	for pair in [["sun_direction", "sun_runtime"], ["fill_direction", "fill_runtime"], ["fill_color", "fill_color"], ["background", "background"]]:
		sky_material.set_shader_parameter(pair[0], vector(hero.get(pair[1], [0, 1, 0])))
	for pair in [["surround_energy", "sky_energy"], ["star_cells", "star_cells"], ["star_radius_rad", "star_radius_rad"], ["star_energy", "star_energy"]]:
		sky_material.set_shader_parameter(pair[0], float(hero.get(pair[1], 1.0)))
	var env := Environment.new()
	env.sky = Sky.new()
	env.sky.sky_material = sky_material
	env.sky.radiance_size = Sky.RADIANCE_SIZE_128
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = float(hero.get("exposure", 1.0))
	return env

static func key_light(hero: Dictionary) -> DirectionalLight3D:
	return _light("HeroSun", hero.get("sun_runtime", [0, 1, 0]), hero.get("sun_color", [1, 1, 1]), hero.get("sun_energy", 1.0))

static func fill_light(hero: Dictionary) -> DirectionalLight3D:
	return _light("HeroFill", hero.get("fill_runtime", [0, -1, 0]), hero.get("fill_color", [1, 1, 1]), hero.get("fill_energy", 0.0))

## Turns the key light and the bright side of the surround toward a sun direction the scene knows better than the record.
static func aim_sun(env: Environment, light: DirectionalLight3D, toward_sun: Vector3) -> void:
	aim(light, toward_sun)
	(env.sky.sky_material as ShaderMaterial).set_shader_parameter("sun_direction", toward_sun)

static func aim(light: DirectionalLight3D, toward_light: Vector3) -> void:
	light.basis = Basis.looking_at(-toward_light, Vector3.UP if absf(toward_light.y) < 0.99 else Vector3.RIGHT)

static func vector(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])

static func _light(node_name: String, toward_light: Array, linear_color: Array, energy: float) -> DirectionalLight3D:
	var light := DirectionalLight3D.new()
	light.name = node_name
	light.light_color = Color(linear_color[0], linear_color[1], linear_color[2]).linear_to_srgb()
	light.light_energy = energy
	aim(light, vector(toward_light))
	return light
