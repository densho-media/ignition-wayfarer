shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, skip_vertex_transform;
// Cold nitrogen leaving a nozzle, drawn as soft puffs along the instance's +Z. INSTANCE_CUSTOM: strength and place along the jet.

uniform vec3 color : source_color = vec3(0.86, 0.93, 1.0);
uniform float brightness = 1.0;
uniform float reach_m = 1.7;
uniform float reach_when_weak = 0.45;
uniform float radius_at_nozzle_m = 0.05;
uniform float radius_at_end_m = 0.42;
uniform float puffs_flow_per_s = 5.0;

varying float glow;

void vertex() {
	float strength = INSTANCE_CUSTOM.x;
	float along = pow(fract(INSTANCE_CUSTOM.y + TIME * puffs_flow_per_s), 1.4);
	float reach = reach_m * mix(reach_when_weak, 1.0, strength);
	float radius = strength > 0.0 ? mix(radius_at_nozzle_m, radius_at_end_m, along) * mix(0.6, 1.0, strength) : 0.0;
	vec3 centre = (MODELVIEW_MATRIX * vec4(0.0, 0.0, along * reach, 1.0)).xyz;
	VERTEX = centre + vec3(VERTEX.xy * 2.0 * radius, 0.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
	glow = strength * brightness * pow(1.0 - along, 1.3) * smoothstep(0.0, 0.06, along);
}

void fragment() {
	float from_middle = length(UV - vec2(0.5)) * 2.0;
	float soft = max(0.0, 1.0 - from_middle * from_middle);
	ALBEDO = color * glow * soft * soft;
}
