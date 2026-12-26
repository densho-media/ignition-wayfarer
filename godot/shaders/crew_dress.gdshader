shader_type spatial;
render_mode cull_disabled;

// The crew's shared outfit with its blue cloth in the colour of a role; skin, grey cloth, trim and labels keep theirs.
uniform sampler2D outfit : source_color, filter_linear_mipmap;
uniform sampler2D surface : hint_default_white, filter_linear_mipmap;
uniform vec3 role_colour : source_color;

const float VEST_BLUE = 0.314;

void fragment() {
	vec3 cloth = texture(outfit, UV).rgb;
	float blueness = (cloth.b - max(cloth.r, cloth.g)) / max(cloth.b, 0.01);
	ALBEDO = mix(cloth, role_colour * cloth.b / VEST_BLUE, smoothstep(0.1, 0.28, blueness));
	vec3 finish = texture(surface, UV).rgb;
	ROUGHNESS = finish.g;
	METALLIC = finish.b;
}
