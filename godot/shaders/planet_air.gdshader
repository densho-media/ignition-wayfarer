shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled;
// The thin air of a planet: a shell a little larger than the ground, brightest at the ground's edge and fading outward, on the day side only.

uniform vec3 to_sun = vec3(1.0, 0.0, 0.0);
uniform vec3 air : source_color = vec3(0.4, 0.6, 1.0);
uniform float strength = 0.8;
uniform float edge_facing = 0.22;   // how far the shell's surface turns to the eye where the ground's edge lies behind it

varying vec3 normal_world;

void vertex() {
	normal_world = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	float facing = max(dot(normalize(NORMAL), VIEW), 0.0);
	float outside = pow(clamp(facing / edge_facing, 0.0, 1.0), 2.5);
	float over_ground = pow(edge_facing / max(facing, edge_facing), 1.8);
	float day = smoothstep(-0.18, 0.35, dot(normalize(normal_world), to_sun));
	ALBEDO = air * strength * outside * over_ground * day;
}
