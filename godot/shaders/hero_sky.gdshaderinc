// The hero look's sky ([look.hero]), one text for Godot (hero_sky.gdshader) and the three.js pages (web/viewer/hero-look.js).
// hero_stars is what the eye sees behind the ship; hero_surround is the soft light its metal and shaded sides take. Its bow side is
// bright because the radiator bulkhead's foil faces the sunlit tanks, which a real-time renderer does not reflect.

float hero_hash(vec3 p) {
	vec3 q = fract(p * vec3(0.1031, 0.1130, 0.1379));
	q += dot(q, q.yzx + vec3(33.33));
	return fract((q.x + q.y) * q.z);
}

vec3 hero_stars(vec3 direction, float cells, float radius_rad, float energy) {
	vec3 cell = floor(direction * cells);
	float presence = hero_hash(cell + vec3(7.0));
	if (presence < 0.55) {
		return vec3(0.0);
	}
	vec3 offset = vec3(hero_hash(cell + vec3(19.0)), hero_hash(cell + vec3(43.0)), hero_hash(cell + vec3(71.0)));
	vec3 star = normalize(cell + vec3(0.25) + 0.5 * offset);
	float magnitude = pow(hero_hash(cell + vec3(101.0)), 5.0);
	float size = radius_rad * (0.7 + 0.9 * magnitude);
	float glow = 1.0 - smoothstep(0.25 * size, size, length(direction - star));
	vec3 tint = mix(vec3(1.0, 0.82, 0.66), vec3(0.72, 0.84, 1.0), hero_hash(cell + vec3(131.0)));
	return tint * (glow * energy * (0.10 + 0.90 * magnitude));
}

vec3 hero_surround(vec3 direction, vec3 sun, vec3 fill, vec3 fill_color, float energy) {
	float above = 0.5 + 0.5 * direction.y;
	float toward_sun = pow(max(dot(direction, sun), 0.0), 10.0);
	float toward_fill = pow(max(dot(direction, fill), 0.0), 3.0);
	vec3 dome = mix(vec3(0.05, 0.055, 0.065), vec3(0.13, 0.14, 0.165), smoothstep(0.1, 0.9, above));
	float toward_bow = pow(max(direction.x, 0.0), 2.0);
	return energy * (dome + vec3(0.4) * toward_bow + vec3(4.2, 3.9, 3.5) * toward_sun + 0.6 * fill_color * toward_fill);
}
