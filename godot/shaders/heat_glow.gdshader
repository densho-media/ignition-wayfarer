shader_type spatial;
render_mode blend_mix, unshaded, cull_disabled, shadows_disabled;

uniform vec4 glow : source_color = vec4(1.0, 0.5, 0.15, 0.8);
uniform float only_ahead_and_rim = 0.0;
uniform float rim_from_radius_m = 29.0;
uniform float lifted_m = 0.4;
uniform float shown = 0.0;

varying float faces_out;

void vertex() {
	vec3 place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 facing = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	float radius = length(place.yz);
	float on_the_rim = step(rim_from_radius_m, radius) * dot(facing.yz, place.yz / max(radius, 0.001));
	faces_out = mix(1.0, max(facing.x, on_the_rim), only_ahead_and_rim);
	vec3 toward_the_eye = normalize(CAMERA_POSITION_WORLD - place) * lifted_m;
	VERTEX += transpose(mat3(MODEL_MATRIX)) * toward_the_eye;
}

void fragment() {
	ALBEDO = glow.rgb;
	ALPHA = glow.a * shown * smoothstep(0.6, 0.9, faces_out);
}
