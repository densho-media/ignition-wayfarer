// Relief, bands and light shared by every celestial surface. Detail is made from the body's own axes, so it stays fixed to the ground, and
// each octave leaves before it is finer than two pixels: zooming in adds detail without a visible switch.

float cel_hash(vec3 p) {
	vec3 q = fract(p * vec3(0.1031, 0.1130, 0.0973));
	q += dot(q, q.yxz + vec3(33.33));
	return fract((q.x + q.y) * q.z);
}

// Value noise in -1..1 (x) with its gradient (yzw).
vec4 cel_noise(vec3 p) {
	vec3 cell = floor(p);
	vec3 f = p - cell;
	vec3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	vec3 du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
	float a = cel_hash(cell);
	float b = cel_hash(cell + vec3(1.0, 0.0, 0.0));
	float c = cel_hash(cell + vec3(0.0, 1.0, 0.0));
	float d = cel_hash(cell + vec3(1.0, 1.0, 0.0));
	float e = cel_hash(cell + vec3(0.0, 0.0, 1.0));
	float f1 = cel_hash(cell + vec3(1.0, 0.0, 1.0));
	float g = cel_hash(cell + vec3(0.0, 1.0, 1.0));
	float h = cel_hash(cell + vec3(1.0, 1.0, 1.0));
	float k1 = b - a;
	float k2 = c - a;
	float k3 = e - a;
	float k4 = a - b - c + d;
	float k5 = a - c - e + g;
	float k6 = a - b - e + f1;
	float k7 = -a + b + c - d + e - f1 - g + h;
	float value = a + k1 * u.x + k2 * u.y + k3 * u.z + k4 * u.x * u.y + k5 * u.y * u.z + k6 * u.z * u.x + k7 * u.x * u.y * u.z;
	vec3 slope = du * vec3(k1 + k4 * u.y + k6 * u.z + k7 * u.y * u.z, k2 + k5 * u.z + k4 * u.x + k7 * u.z * u.x, k3 + k6 * u.x + k5 * u.y + k7 * u.x * u.y);
	return vec4(2.0 * value - 1.0, 2.0 * slope);
}

// Octaves from `frequency` up, each fading out while its cells shrink from four pixels to two. `footprint` is one pixel on the unit sphere.
vec4 cel_detail(vec3 p, float frequency, int octaves, float gain, float footprint) {
	vec4 total = vec4(0.0);
	float amplitude = 1.0;
	for (int i = 0; i < octaves; i++) {
		float resolved = 1.0 - smoothstep(0.25, 0.5, frequency * footprint);
		if (resolved <= 0.0) {
			break;
		}
		vec4 n = cel_noise(p * frequency + vec3(17.3 * float(i)));
		total += resolved * amplitude * vec4(n.x, n.yzw * frequency);
		frequency *= 2.17;
		amplitude *= gain;
	}
	return total;
}

// Craters of many sizes: each cell of space may hold one bowl with a raised rim. Returns height (x) and its slope (yzw), octaves fading as above.
vec4 cel_craters(vec3 p, float frequency, int octaves, float footprint) {
	vec4 total = vec4(0.0);
	for (int i = 0; i < octaves; i++) {
		float resolved = 1.0 - smoothstep(0.10, 0.22, frequency * footprint);
		if (resolved <= 0.0) {
			break;
		}
		vec3 at = p * frequency + vec3(31.7 * float(i));
		vec3 cell = floor(at);
		float size = mix(0.16, 0.36, pow(cel_hash(cell + vec3(5.0)), 2.0));
		vec3 middle = cell + vec3(0.5) + (0.5 - size * 1.35) * (2.0 * vec3(cel_hash(cell + vec3(11.0)), cel_hash(cell + vec3(23.0)), cel_hash(cell + vec3(47.0))) - 1.0);
		vec3 from = at - middle;
		float r = length(from) / size;
		if (r < 1.35 && cel_hash(cell + vec3(61.0)) > 0.35) {
			float bowl = r < 1.0 ? r * r - 1.0 : 0.0;
			float bowl_slope = r < 1.0 ? 2.0 * r : 0.0;
			float off_rim = (r - 1.0) / 0.35;
			float rim = max(1.0 - off_rim * off_rim, 0.0);
			float height = 0.7 * bowl + 0.4 * rim * rim;
			float slope = 0.7 * bowl_slope - 0.4 * 4.0 * rim * off_rim / 0.35;
			total += resolved * size * vec4(height, slope * from / max(r * size * size, 1e-5));
		}
		frequency *= 2.3;
	}
	return total;
}

// Sunlight leaving a surface: `dusty` ground scatters like the full Moon, evenly to its edge; clouds follow the plain cosine.
float cel_lit(float sun_height, float eye_height, float dusty, float soft_edge) {
	float lit = max(sun_height, 0.0) * smoothstep(-soft_edge, soft_edge, sun_height);
	float even = 2.0 * lit / max(lit + max(eye_height, 0.0), 0.02);
	return mix(lit, min(even, 1.0) * smoothstep(0.0, 0.12, sun_height + 0.02), dusty);
}
