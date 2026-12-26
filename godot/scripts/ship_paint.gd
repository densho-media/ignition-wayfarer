class_name WfShipPaint
extends RefCounted
## Paint for solids made in scripts, two-sided like every imported ship part: Godot then draws them with the ship's own shaders instead
## of building a second set of programs for the same look.

static func matt(colour: Color, roughness := 1.0, metallic := 0.0) -> StandardMaterial3D:
	var paint := StandardMaterial3D.new()
	paint.albedo_color = colour
	paint.roughness = roughness
	paint.metallic = metallic
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	return paint

static func glowing(colour: Color, strength: float, roughness := 1.0, metallic := 0.0) -> StandardMaterial3D:
	var paint := matt(colour, roughness, metallic)
	paint.emission_enabled = true
	paint.emission = colour
	paint.emission_energy_multiplier = strength
	return paint
