shader_type spatial;
#define STATE_SIDE 128
uniform sampler2D states : filter_nearest, repeat_disable;
uniform sampler2D prints : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 colours[24];
uniform vec2 plate_m;
uniform float front_m;
const float QUARTER = 1.5708;
varying flat vec4 paint;
varying flat float printed;
varying flat float lamp;
varying flat float lit;
varying flat float number;
varying vec2 at_plate;

vec2 turned(vec2 p, float a) { return vec2(p.x * cos(a) - p.y * sin(a), p.x * sin(a) + p.y * cos(a)); }

void vertex() {
	int role = int(UV2.x + 0.5);
	int slot = int(UV2.y + 0.5);
	int place = int(INSTANCE_CUSTOM.x + 0.5) * 16 + slot;
	float state = texelFetch(states, ivec2(place % STATE_SIDE, place / STATE_SIDE), 0).r;
	paint = colours[int(COLOR.r * 255.0 + 0.5)];
	number = INSTANCE_CUSTOM.x + 1.0;
	at_plate = VERTEX.xy;
	printed = role == 7 ? 1.0 : 0.0;
	lamp = role == 4 || role > 7 ? 1.0 : 0.0;
	lit = role == 4 ? step(0.66, state) : role == 8 ? step(0.33, state) * step(state, 0.66) : role == 9 ? step(state, 0.33) : 0.0;
	if (role == 1) {
		float tilt = (0.5 - state) * 0.9;
		vec2 hinge = vec2(UV.y, front_m + 0.004);
		VERTEX.yz = turned(VERTEX.yz - hinge, tilt) + hinge;
		NORMAL.yz = turned(NORMAL.yz, tilt);
	} else if (role == 2 || role == 3) {
		float angle = role == 2 ? (state - 1.0) * QUARTER : 2.2 - 4.4 * state;
		VERTEX.xy = turned(VERTEX.xy - UV, angle) + UV;
		NORMAL.xy = turned(NORMAL.xy, angle);
	} else if (role == 5) {
		VERTEX.z -= state * 0.002;
	} else if (role == 6) {
		VERTEX.x += state * 0.022;
	}
}

float digit(int d, vec2 g) {
	const int ROWS[10] = int[](31599, 11415, 29671, 29647, 23497, 31183, 31215, 29257, 31727, 31695);
	int x = int(floor(g.x * 4.0));
	int y = 4 - int(floor(g.y * 5.0));
	return x > 2 ? 0.0 : float((ROWS[d] >> (14 - (y * 3 + x))) & 1);
}

void fragment() {
	ALBEDO = paint.rgb;
	ROUGHNESS = paint.a;
	EMISSION = paint.rgb * lit * 2.2;
	if (lamp > 0.5) { ALBEDO *= mix(0.25, 1.0, lit); }
	if (printed > 0.5) {
		ALBEDO = texture(prints, UV).rgb;
		vec2 g = (at_plate - vec2(plate_m.x * 0.5 - 0.036, plate_m.y * 0.5 - 0.0185)) / vec2(0.009, 0.011);
		if (g.x > 0.0 && g.x < 3.0 && g.y > 0.0 && g.y < 1.0 && fwidth(g.x) < 0.7) {
			int n = int(number + 0.5);
			int d = g.x < 1.0 ? (n / 100) % 10 : g.x < 2.0 ? (n / 10) % 10 : n % 10;
			ALBEDO = mix(ALBEDO, vec3(0.8), digit(d, vec2(fract(g.x), g.y)));
		}
	}
}
