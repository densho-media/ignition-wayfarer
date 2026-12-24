shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

uniform vec4 tint : source_color = vec4(0.3, 0.6, 0.85, 1.0);
uniform float strength = 0.5;

void fragment() {
	float facing = abs(dot(normalize(NORMAL), normalize(VIEW)));
	ALBEDO = tint.rgb * strength * mix(0.32, 0.05, facing);
}
