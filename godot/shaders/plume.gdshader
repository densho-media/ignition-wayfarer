shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// Engine exhaust: soft at its edge, brightest at the nozzle, gone at its end. UV.y runs from the engine (0) to the end (1).

uniform vec3 color : source_color = vec3(1.0);
uniform float power = 1.0;
uniform float edge_softness = 1.6;

void fragment() {
	float across = pow(abs(dot(normalize(NORMAL), VIEW)), edge_softness);
	float along = pow(1.0 - UV.y, 1.7);
	ALBEDO = color * power * across * along;
}
