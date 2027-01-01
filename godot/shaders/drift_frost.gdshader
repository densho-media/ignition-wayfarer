shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, skip_vertex_transform;
// Flecks of frost that hang still beside the ship. Each instance fills space again every `spacing_m`, so they are always round the eye.

uniform vec3 color : source_color = vec3(0.9, 0.95, 1.0);
uniform float amount = 0.0;
uniform float spacing_m = 20.0;
uniform vec3 eye_moves_m_s = vec3(0.0);
uniform float exposure_s = 0.11;
uniform float radius_m = 0.007;
uniform float least_radius_rad = 0.0016;
uniform float brightness = 1.1;

varying float glow;

void vertex() {
	vec3 from_eye = mod(MODEL_MATRIX[3].xyz - CAMERA_POSITION_WORLD, vec3(spacing_m)) - vec3(0.5 * spacing_m);
	float distance_m = length(from_eye);
	float radius = max(radius_m, distance_m * least_radius_rad) * (amount > 0.0 ? 1.0 : 0.0);
	vec3 middle = mat3(VIEW_MATRIX) * from_eye;
	vec3 half_streak = mat3(VIEW_MATRIX) * eye_moves_m_s * exposure_s * 0.5;
	vec2 across_sight = half_streak.xy * -middle.z + middle.xy * half_streak.z;
	vec2 along = length(across_sight) > 1e-5 ? normalize(across_sight) : vec2(1.0, 0.0);
	vec2 across = vec2(-along.y, along.x);
	VERTEX = middle + half_streak * sign(VERTEX.x) * (amount > 0.0 ? 1.0 : 0.0) + vec3((along * sign(VERTEX.x) + across * sign(VERTEX.y)) * radius, 0.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
	glow = amount * brightness * smoothstep(0.6, 1.6, distance_m) * (1.0 - smoothstep(0.3, 0.5, distance_m / spacing_m));
}

void fragment() {
	vec2 from_middle = abs(UV - vec2(0.5)) * 2.0;
	ALBEDO = color * glow * (1.0 - from_middle.y * from_middle.y) * (1.0 - pow(from_middle.x, 4.0));
}
