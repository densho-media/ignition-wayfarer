// The surface of the ship's materials ([production.exterior.skins], docs/MATERIALS.md): blankets with stitched seams, creased foil, brushed
// plates with their joints, woven cloth and heat-tinted metal. One text for Godot (ship_skin.gdshader), the three.js pages (web/viewer/skin.js)
// and Blender's Cycles (presentation/ship_skin.py), so it uses floats and vec3 only. The host defines SK_GRAIN(u, v, footprint): the shared
// tile textures/ship_grain.png, sampled in repeats of the tile. Presentation only: no geometry and no spacecraft fact.

float sk_hash(float a, float b) {
	float x = fract(a * 0.1031 + 0.137);
	float y = fract(b * 0.1130 + 0.419);
	float d = x * (y + 33.33) + y * (x + 33.33);
	return fract((x + y + d) * (y + d));
}

// Share of a pixel of the size `footprint` that a line `width` wide covers at the distance `d` from its middle.
float sk_line(float d, float width, float footprint) {
	float drawn = max(width, footprint);
	return clamp(0.5 + (drawn * 0.5 - d) / footprint, 0.0, 1.0) * (width / drawn);
}

// Colours of the oxide on bare metal by its hottest past temperature: bare, straw, bronze, purple, blue, grey.
vec3 sk_heat_tint(float heat) {
	vec3 bare = vec3(1.0, 1.0, 1.0);
	vec3 straw = vec3(1.12, 0.86, 0.46);
	vec3 bronze = vec3(0.88, 0.50, 0.26);
	vec3 purple = vec3(0.54, 0.34, 0.50);
	vec3 blue = vec3(0.32, 0.46, 0.78);
	vec3 grey = vec3(0.44, 0.44, 0.46);
	vec3 tint = mix(bare, straw, smoothstep(0.05, 0.25, heat));
	tint = mix(tint, bronze, smoothstep(0.25, 0.45, heat));
	tint = mix(tint, purple, smoothstep(0.45, 0.60, heat));
	tint = mix(tint, blue, smoothstep(0.60, 0.75, heat));
	return mix(tint, grey, smoothstep(0.80, 1.0, heat));
}

// Scratches left by contact: in each square of the side sk_scrape up to one straight line, at its own angle.
float sk_scratch(float u, float v, float footprint) {
	float column = floor(u / sk_scrape);
	float row = floor(v / sk_scrape);
	float angle = 3.1415927 * sk_hash(column + 3.0, row + 5.0);
	float off = 0.5 * sk_scrape * (sk_hash(row + 11.0, column) - 0.5);
	float a = u - (column + 0.5) * sk_scrape;
	float b = v - (row + 0.5) * sk_scrape;
	float beside = abs(a * sin(angle) - b * cos(angle) - off);
	float end = 1.0 - smoothstep(0.30 * sk_scrape, 0.45 * sk_scrape, length(vec3(a, b, 0.0)));
	return end * sk_line(beside, 0.03 * sk_scrape * sk_hash(column, row + 23.0), footprint);
}

// p, n: place and outward normal in the ship's frame (runtime axes: +X bow, +Y dorsal), m; footprint: metres per pixel there.
// tint multiplies the colour, rougher adds to the roughness, lean is what the relief adds to the normal.
void sk_skin(vec3 p, vec3 n, float footprint, out vec3 tint, out float rougher, out vec3 lean) {
	vec3 along = vec3(1.0, 0.0, 0.0);
	vec3 across = vec3(0.0, 1.0, 0.0);
	float u = p.x;
	float v = p.y;
	float cell_v = sk_cell_v;
	float n_x = abs(n.x);
	if (sk_map > 0.5) {
		float radius = sk_radius;
		float angle = 0.0;
		if (sk_map < 1.5) {
			angle = atan(n.z, n.y);
		} else {
			radius = max(length(vec3(0.0, p.y, p.z)), 0.5);
			angle = atan(p.z, p.y);
			if (n_x > 0.7) {
				u = radius;
				along = vec3(0.0, p.y, p.z) / radius;
				radius = max(sk_radius, 0.5);
			}
		}
		float turn = 6.2831853;
		float count = 2.0 * max(floor(0.5 * turn * radius / cell_v + 0.5), 2.0);
		cell_v = turn * radius / count;
		v = angle * radius;
		across = vec3(0.0, -sin(angle), cos(angle));
	} else if (n_x > abs(n.y) && n_x > abs(n.z)) {
		u = p.z;
		along = vec3(0.0, 0.0, 1.0);
	} else if (abs(n.y) > abs(n.z)) {
		v = p.z;
		across = vec3(0.0, 0.0, 1.0);
	}

	float column = floor(u / sk_cell_u);
	float row = floor(v / cell_v);
	float in_u = u / sk_cell_u - column;
	float in_v = v / cell_v - row;
	float lot = sk_hash(column, row);
	float to_u = min(in_u, 1.0 - in_u) * sk_cell_u;
	float to_v = min(in_v, 1.0 - in_v) * cell_v;
	float seam = sk_seam > 0.0 ? max(sk_line(to_u, sk_seam, footprint), sk_line(to_v, sk_seam, footprint)) : 0.0;
	float strap = 0.0;
	if (sk_strap_width > 0.0) {
		strap = sk_line(abs(u / sk_strap - floor(u / sk_strap + 0.5)) * sk_strap, sk_strap_width, footprint);
	}

	vec3 fine = vec3(0.0, 0.0, 0.0);
	vec3 broad = vec3(0.0, 0.0, 0.0);
	if (sk_crease + sk_streak > 0.0) {
		broad = SK_GRAIN(u / (7.3 * sk_grain_m) + 0.37 * lot, v / (7.3 * sk_grain_m), footprint / (7.3 * sk_grain_m));
		if (footprint < 0.4 * sk_grain_m) {
			fine = SK_GRAIN(u / sk_grain_m, v / sk_grain_m, footprint / sk_grain_m);
		}
	}
	float slope_u = sk_crease * (fine.x + broad.x) + sk_warp * (lot - 0.5);
	float slope_v = sk_crease * (fine.y + broad.y);
	if (sk_warp > 0.0) {
		slope_v += sk_warp * (sk_hash(row + 17.0, column) - 0.5);
	}
	float near_cells = 1.0 - smoothstep(0.08, 0.35, footprint / min(sk_cell_u, cell_v));
	if (sk_pillow * near_cells > 0.0) {
		slope_u += sk_pillow * near_cells * (2.0 * in_u - 1.0) * (1.0 - 4.0 * (in_v - 0.5) * (in_v - 0.5));
		slope_v += sk_pillow * near_cells * (2.0 * in_v - 1.0) * (1.0 - 4.0 * (in_u - 0.5) * (in_u - 0.5));
	}
	float thread = 0.0;
	if (footprint < 0.45 * sk_weave) {
		thread = (1.0 - smoothstep(0.15, 0.45, footprint / sk_weave)) * sin(6.2831853 * u / sk_weave) * sin(6.2831853 * v / sk_weave);
	}

	float flat_part = 1.0 - max(seam, strap);
	lean = (along * slope_u + across * slope_v) * flat_part;
	float value = 1.0 + sk_tone * (2.0 * lot - 1.0) + sk_streak * (fine.z + 0.6 * broad.z) + 0.10 * thread;
	if (sk_scrape > 0.0) {
		value += 0.45 * max(sk_scratch(u, v, footprint), sk_scratch(0.8 * u + 0.6 * v + 7.0, 0.8 * v - 0.6 * u, footprint));
	}
	value = mix(mix(value, sk_strap_value, strap), sk_seam_value, seam);
	tint = vec3(value, value, value);
	float heat = 0.0;
	if (abs(sk_heat_to - sk_heat_from) > 0.0 && sk_heat_reach > 0.0) {
		float off_axis = length(vec3(0.0, abs(p.y) - sk_engine_m, abs(p.z) - sk_engine_m));
		heat = clamp((p.x - sk_heat_from) / (sk_heat_to - sk_heat_from), 0.0, 1.0) * (1.0 - smoothstep(0.35 * sk_heat_reach, sk_heat_reach, off_axis));
		if (heat > 0.0) {
			heat = clamp(heat + 0.12 * (lot - 0.5) + 0.10 * broad.z, 0.0, 1.0);
			tint = sk_heat_tint(heat) * value;
		}
	}
	rougher = 0.25 * max(seam, strap) + 0.5 * sk_streak * fine.z + 0.10 * heat;
}
