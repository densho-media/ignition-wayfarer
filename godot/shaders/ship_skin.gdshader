// The ship's materials outside (ship_skin.gd): the exported colour, roughness and metalness with the surface of ship_skin.gdshaderinc.
shader_type spatial;
render_mode cull_disabled;           // the exported glTF materials are double-sided (Blender's default)

uniform vec4 albedo : source_color = vec4(0.7, 0.7, 0.7, 1.0);
uniform float rough = 0.5;
uniform float metal = 0.0;
uniform float turned = 0.0;          // angle of the ring that carries the part, so its pattern turns with it
uniform sampler2D sk_grain : filter_linear_mipmap, repeat_enable;
uniform float sk_map;
uniform float sk_radius;
uniform float sk_cell_u;
uniform float sk_cell_v;
uniform float sk_seam;
uniform float sk_seam_value;
uniform float sk_strap;
uniform float sk_strap_width;
uniform float sk_strap_value;
uniform float sk_tone;
uniform float sk_warp;
uniform float sk_pillow;
uniform float sk_crease;
uniform float sk_grain_m;
uniform float sk_streak;
uniform float sk_weave;
uniform float sk_scrape;
uniform float sk_heat_from;
uniform float sk_heat_to;
uniform float sk_heat_reach;
uniform float sk_engine_m;

#define SK_GRAIN(u, v, footprint) (2.0 * textureLod(sk_grain, vec2(u, v), log2(max((footprint) * 256.0, 1.0))).rgb - vec3(1.0))
#include "res://shaders/ship_skin.gdshaderinc"

varying vec3 place;
varying vec3 facing;

vec3 turn_about_bow(vec3 v, float angle) {
	return vec3(v.x, cos(angle) * v.y - sin(angle) * v.z, sin(angle) * v.y + cos(angle) * v.z);
}

void vertex() {
	place = turn_about_bow((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz, -turned);
	facing = turn_about_bow(MODEL_NORMAL_MATRIX * NORMAL, -turned);
}

void fragment() {
	vec3 tint;
	float rougher;
	vec3 lean;
	float footprint = max(max(length(dFdx(place)), length(dFdy(place))), 0.00001);
	sk_skin(place, normalize(facing) * (FRONT_FACING ? 1.0 : -1.0), footprint, tint, rougher, lean);
	ALBEDO = albedo.rgb * tint;
	ROUGHNESS = clamp(rough + rougher, 0.05, 1.0);
	METALLIC = metal;
	SPECULAR = 0.5 * (1.0 - smoothstep(0.85, 0.95, rough));   // a matt black radiator stays black under the sky
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(turn_about_bow(lean, turned), 0.0)).xyz);
}
