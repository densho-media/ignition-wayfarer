shader_type spatial;
render_mode unshaded, shadows_disabled, depth_draw_never, blend_mix, fog_disabled;
// Drawn members of a statistical population (WfCelestialPopulations), as dots of a fixed size on the screen: never discs, because no member
// is a known object. Each vertex carries its orbit, so a date costs one number and no upload.

uniform float range_m = 3000.0;
uniform mat3 to_scene = mat3(1.0);
uniform vec3 eye_au = vec3(0.0);
uniform float days = 0.0;
uniform float dot_px = 2.0;
uniform vec3 colour : source_color = vec3(1.0);
uniform float strength = 1.0;
uniform float clear_au = 0.02;         // nearer than this a dot has left the picture, so none is ever arrived at

varying float light;

void vertex() {
	vec3 place = VERTEX;
	if (CUSTOM0.x > 0.0) {
		float e = CUSTOM0.y;
		float mean_anomaly = mod(CUSTOM0.z + CUSTOM0.w * days + PI, TAU) - PI;
		float turn = mean_anomaly + 0.85 * e * sign(sin(mean_anomaly));
		for (int i = 0; i < 7; i++) {
			turn -= (turn - e * sin(turn) - mean_anomaly) / (1.0 - e * cos(turn));
		}
		place = CUSTOM0.x * ((cos(turn) - e) * CUSTOM1.xyz + sqrt(1.0 - e * e) * sin(turn) * CUSTOM2.xyz);
	}
	vec3 away = place - eye_au;
	float distance_au = length(away);
	light = strength * smoothstep(clear_au, 3.0 * clear_au, distance_au) * (0.55 + 0.45 * fract(CUSTOM1.w * 7.13));
	VERTEX = to_scene * (away / distance_au) * range_m;
	POINT_SIZE = dot_px * (0.8 + 0.5 * CUSTOM1.w);
}

void fragment() {
	ALBEDO = colour;
	ALPHA = light * (1.0 - smoothstep(0.55, 1.0, 2.0 * length(POINT_COORD - vec2(0.5))));
}
