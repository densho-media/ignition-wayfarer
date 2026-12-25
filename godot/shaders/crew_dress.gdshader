shader_type spatial;
render_mode cull_disabled;

// The crew's shared outfit with its blue cloth in the colour of a role; skin, grey cloth, trim and labels keep theirs.
uniform sampler2D outfit : source_color, filter_linear_mipmap;
uniform sampler2D surface : hint_default_white, filter_linear_mipmap;
uniform vec3 role_colour : source_color;
uniform float gone_m;
uniform float whole_m;

const float VEST_BLUE = 0.314;
const vec3 DITHER = vec3(0.06711056, 0.00583715, 52.9829189);

void fragment() {
	float near_fade = smoothstep(gone_m, whole_m, length(VERTEX));
	if (near_fade < 0.001 || near_fade < fract(DITHER.z * fract(dot(FRAGCOORD.xy, DITHER.xy)))) {
		discard;
	}
	vec3 cloth = texture(outfit, UV).rgb;
	float blueness = (cloth.b - max(cloth.r, cloth.g)) / max(cloth.b, 0.01);
	ALBEDO = mix(cloth, role_colour * cloth.b / VEST_BLUE, smoothstep(0.1, 0.28, blueness));
	vec3 finish = texture(surface, UV).rgb;
	ROUGHNESS = finish.g;
	METALLIC = finish.b;
}
