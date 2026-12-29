shader_type canvas_item;
// A world on a drawn chart (WfWorldDisc): its map on a ball, lit from where the chart's Sun stands.

uniform sampler2D map : source_color, filter_linear_mipmap, repeat_enable;
uniform float has_map = 0.0;
uniform vec3 tint : source_color = vec3(0.6);
uniform vec2 to_sun = vec2(-1.0, 0.0);
uniform float turn = 0.0;
uniform float night_light = 0.16;

void fragment() {
	vec2 p = (UV * 2.0 - 1.0) * vec2(1.0, -1.0);
	float r = length(p);
	float edge = fwidth(r);
	vec3 n = vec3(p, sqrt(max(1.0 - r * r, 0.0)));
	vec2 at = vec2(atan(n.x, n.z) / TAU + 0.5 + turn, 0.5 - asin(clamp(n.y, -1.0, 1.0)) / PI);
	vec3 ground = mix(tint, textureLod(map, at, 0.0).rgb * 1.25, has_map);
	float day = smoothstep(-0.15, 0.75, dot(n, normalize(vec3(to_sun.x, -to_sun.y, 0.55))));
	COLOR = vec4(ground * mix(night_light, 1.1, day), (1.0 - smoothstep(1.0 - edge * 1.5, 1.0, r)) * COLOR.a);
}
