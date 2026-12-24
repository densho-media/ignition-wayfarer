shader_type spatial;
render_mode unshaded, shadows_disabled;
// A planet of WfSolarView: its map lit by the real Sun direction, with a soft day-night edge; far away, a point of its own colour.

uniform sampler2D map : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 to_sun = vec3(1.0, 0.0, 0.0);
uniform vec3 tint : source_color = vec3(1.0);
uniform float has_map = 0.0;
uniform float day_light = 1.15;
uniform float night_light = 0.012;
uniform float point = 0.0;
uniform float shine = 0.0;

varying vec3 normal_world;

void vertex() {
	normal_world = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	vec3 n = normalize(normal_world);
	float sun = dot(n, to_sun);
	float lit = max(sun, 0.0) * smoothstep(-0.02, 0.16, sun) * day_light + night_light;
	vec3 ground = mix(tint, texture(map, UV).rgb, has_map);
	vec3 half_way = normalize(to_sun + (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	float sea = clamp((ground.b - ground.r) * 4.0, 0.0, 1.0);
	float glint = pow(max(dot(n, half_way), 0.0), 60.0) * shine * sea;
	ALBEDO = mix(ground * lit + vec3(1.0, 0.93, 0.8) * glint * step(0.0, sun), tint, point);
}
