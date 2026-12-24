shader_type spatial;
render_mode unshaded, shadows_disabled, depth_draw_never, blend_mix, cull_disabled, fog_disabled;
// One world as an exact ellipsoid, solved per pixel (WfCelestialView): no polygon edge at any distance, from a surface filling the view to
// a point of light. All geometry is in "eye axes" of the space where the ellipsoid is a unit sphere: z toward its centre. The eye's height
// enters as `gap` (distance squared less one), formed in float64, so nothing large is subtracted here.

#include "res://shaders/celestial/celestial_surface.gdshaderinc"

uniform float range_m = 3000.0;
uniform float pixel_rad = 0.001;
uniform float spread_rad = 0.1;       // half angle of the drawn cap
uniform float centre = 10.0;          // eye to centre, in body radii
uniform float gap = 99.0;             // centre * centre - 1
uniform mat3 eye_to_body = mat3(1.0);
uniform mat3 body_to_scene = mat3(1.0);
uniform vec3 half_axes = vec3(1.0);
uniform vec3 to_sun = vec3(1.0, 0.0, 0.0);      // in body axes
uniform vec3 to_sun_round = vec3(1.0, 0.0, 0.0); // the same, in the unit sphere's space
uniform vec3 eye_round = vec3(0.0);             // the eye, in the unit sphere's space
uniform float sunlight = 1.0;
uniform float disc = 1.0;             // 1 a true-size disc, 0 a point of light
uniform float point_light = 1.0;
uniform vec3 tint : source_color = vec3(1.0);
uniform sampler2D surface_map : source_color, filter_linear_mipmap, repeat_enable;
uniform float map_share = 0.0;
uniform float map_texel = 0.0123;    // the size of the map's pixels on the unit sphere: made-up detail starts where they end
uniform float dusty = 1.0;
uniform float relief = 0.0;
uniform float cratered = 1.0;
uniform float grain = 0.12;
uniform float banded = 0.0;
uniform float dark_side = 0.0;
uniform float sea_shine = 0.0;
uniform vec3 air : source_color = vec3(0.4, 0.6, 1.0);
uniform float air_strength = 0.0;
uniform float air_height = 0.02;
uniform bool ringed = false;
uniform bool star = false;
uniform float glare_rad = 0.05;

varying vec3 ray_eye;

const float RING_INNER = 1.11;
const float RING_OUTER = 2.327;

void vertex() {
	float off_axis = UV.x * spread_rad;
	vec3 ray = vec3(sin(off_axis) * cos(UV.y * TAU), sin(off_axis) * sin(UV.y * TAU), cos(off_axis));
	vec3 out_there = body_to_scene * (half_axes * (eye_to_body * ray));
	float stretch = 1.0 / length(out_there);
	ray_eye = ray * stretch;
	VERTEX = out_there * stretch * range_m;
}

// Saturn's rings by distance from the centre in planet radii: how much of the light they stop (D, C, B, Cassini division, A, Encke gap, F).
float ring_cover(float r, float blur) {
	float b = max(blur, 0.0015);
	float cover = 0.03 * smoothstep(1.11 - b, 1.11 + b, r);
	cover = mix(cover, 0.16 + 0.10 * smoothstep(1.24, 1.52, r), smoothstep(1.239 - b, 1.239 + b, r));
	cover = mix(cover, 0.86, smoothstep(1.527 - b, 1.527 + b, r));
	cover = mix(cover, 0.12, smoothstep(1.951 - b, 1.951 + b, r));
	cover = mix(cover, 0.62, smoothstep(2.027 - b, 2.027 + b, r));
	cover *= 1.0 - (1.0 - smoothstep(0.0, 0.0027 + b, abs(r - 2.214))) * 0.0027 / (0.0027 + b);
	cover = mix(cover, 0.0, smoothstep(2.269 - b, 2.269 + b, r));
	cover += 0.25 * (1.0 - smoothstep(0.0, 0.002 + b, abs(r - 2.326))) * 0.002 / (0.002 + b);
	float fine = 0.0;
	float frequency = 28.0;
	for (int i = 0; i < 4; i++) {
		fine += (cel_noise(vec3(r * frequency, 3.7 * float(i), 0.5)).x) * (1.0 - smoothstep(0.2, 0.5, frequency * blur)) * 0.5;
		frequency *= 2.6;
	}
	return clamp(cover * (1.0 + 0.26 * fine), 0.0, 1.0);
}

vec4 over(vec4 front, vec4 back) {
	return front + back * (1.0 - front.a);
}

void fragment() {
	vec3 ray = normalize(ray_eye);
	vec2 off = ray.xy;
	float miss = centre * length(off);               // how far from the centre the line of sight passes, in radii
	float ahead = step(0.0, ray.z);
	float blur = max(centre * ray.z * pixel_rad, 1e-7);          // one pixel, in radii: exact, where neighbours' differences are not
	float inside = clamp((1.0 - miss) / blur + 0.5, 0.0, 1.0) * ahead;
	float edge = 1.0 - 0.45 * min(blur, 1.4);        // a pixel cut by the edge takes its light from the part of the disc it covers
	float within = min(miss, edge);
	float root = sqrt(1.0 - within * within);
	float reach = gap / max(centre * ray.z + root, 1e-9);        // along the sight line to the near surface
	vec3 face = vec3(reach * off * min(edge / max(miss, 1e-9), 1.0), 0.0);
	face.z = -sqrt(max(1.0 - dot(face.xy, face.xy), 0.0));
	vec3 ground = normalize(eye_to_body * face);                 // the point seen, on the unit sphere, in body axes
	vec3 up = normalize(ground / half_axes);
	vec3 sight = normalize(half_axes * (eye_to_body * ray));
	float eye_height = dot(up, -sight);
	float footprint = max(length(fwidth(ground)), 1e-7);
	vec4 seen = vec4(0.0);
	float shown = min(3.0 * disc, 1.0);              // the true disc comes in under the point before the point leaves

	if (star) {
		vec4 cells = cel_detail(ground, 9.0, 5, 0.62, footprint);
		vec3 fire = tint * (0.45 + 0.55 * root) * (1.0 + 0.16 * cells.x) * vec3(1.0, 0.90 + 0.10 * root, 0.74 + 0.26 * root) * 1.9;
		seen = vec4(fire, 1.0) * inside * shown;
		float beyond = max(asin(clamp(length(off), 0.0, 1.0)) - asin(clamp(1.0 / centre, 0.0, 1.0)), 0.0) * ahead + (1.0 - ahead) * 9.0;
		float halo = pow(max(1.0 - beyond / glare_rad, 0.0), 2.0) * 0.32 / (1.0 + 60.0 * beyond / glare_rad) * mix(3.0, 1.6, disc);
		float core = exp(-pow(beyond / (2.2 * pixel_rad), 2.0));
		seen = over(seen, vec4(tint * mix(2.6, 1.6, disc), 1.0) * clamp(halo + core * (1.0 - disc), 0.0, 1.0));
	} else {
		if (shown > 0.0 && inside > 0.0) {
			float longitude = atan(ground.y, ground.x) / TAU + 0.5;
			float wrapped = fract(longitude + 0.5) - 0.5;
			vec2 at_map = vec2(fwidth(longitude) < fwidth(wrapped) + 1e-5 ? longitude : wrapped, acos(clamp(ground.z, -1.0, 1.0)) / PI);
			float past_map = map_share * (1.0 - smoothstep(0.25 * map_texel, map_texel, footprint));
			float map_detail_from = 0.42 / map_texel;
			vec3 grain_place = ground * mix(vec3(1.0), vec3(0.45, 0.45, 3.0), banded);
			float grain_from = mix(mix(9.0, 5.0, banded), map_detail_from, map_share);
			vec4 detail = cel_detail(grain_place, grain_from, 6, 0.62, footprint * mix(1.0, 3.0, banded));
			if (past_map > 0.0) {
				vec4 swirl = cel_detail(grain_place + vec3(7.7), 0.6 * map_detail_from, 4, 0.55, footprint * mix(1.0, 3.0, banded));
				at_map += past_map * map_texel * (0.9 + 0.8 * banded) * vec2(0.10 * swirl.x + 0.06 * detail.x, 0.10 * swirl.x - 0.12 * detail.x);
			}
			vec3 colour = mix(tint, texture(surface_map, at_map).rgb, map_share);
			colour *= 1.0 + grain * detail.x * mix(1.0, 0.25 + 1.75 * past_map, map_share);
			colour *= mix(1.0, mix(0.22, 1.5, smoothstep(-0.35, 0.35, ground.y + 0.12 * detail.x)), dark_side);
			vec3 slope = vec3(0.0);
			if (relief > 0.0) {
				slope = 0.12 * detail.yzw / grain_from + cratered * cel_craters(ground, mix(3.0, 1.2 * map_detail_from, map_share), 6, footprint).yzw;
			}
			vec3 rough = normalize(up - relief * mix(1.0, 0.25 + 0.75 * past_map, map_share) * (slope - ground * dot(slope, ground)));
			float sun_height = dot(up, to_sun);
			float lit = cel_lit(mix(sun_height, dot(rough, to_sun), step(0.0, relief)), eye_height, dusty, 0.02);
			lit *= smoothstep(-0.02, 0.06, sun_height);
			if (ringed && to_sun_round.z != 0.0) {
				float up_to_ring = -ground.z / to_sun_round.z;
				vec3 crossing = ground + up_to_ring * to_sun_round;
				lit *= 1.0 - 0.85 * step(0.0, up_to_ring) * ring_cover(length(crossing.xy), 0.006 + footprint);
			}
			vec3 half_way = normalize(to_sun - sight);
			float sea = clamp((colour.b - colour.r) * 4.0, 0.0, 1.0);
			float glint = pow(max(dot(up, half_way), 0.0), 60.0) * sea_shine * sea * step(0.0, sun_height);
			vec3 ground_light = colour * (1.25 * lit * sunlight + 0.0035) + vec3(1.0, 0.93, 0.8) * glint * sunlight;
			float haze = pow(1.0 - max(eye_height, 0.0), 3.5) * smoothstep(-0.12, 0.3, sun_height) * air_strength;
			ground_light = mix(ground_light, air * sunlight, clamp(haze, 0.0, 0.85));
			seen = vec4(ground_light, 1.0) * inside * shown;
		}
		if (air_strength > 0.0 && shown > 0.0 && ahead > 0.0) {
			vec3 limb_up = normalize(eye_to_body * vec3(off, -max(length(off), 1e-9) / max(centre, 1.0)));
			float day = smoothstep(-0.16, 0.3, dot(limb_up, to_sun));
			float thin = exp(-max(miss - 1.0, 0.0) / air_height * 3.0) * (1.0 - smoothstep(0.7, 1.0, (miss - 1.0) / (2.2 * air_height)));
			seen = over(seen, vec4(air, 1.0) * thin * day * air_strength * (1.0 - inside) * sunlight * shown);
		}
		if (ringed && shown > 0.0) {
			vec3 way = eye_to_body * ray;
			float to_plane = -eye_round.z / (abs(way.z) < 1e-7 ? 1e-7 : way.z);
			vec3 place = eye_round + to_plane * way;
			float r = length(place.xy);
			float ring_blur = fwidth(r);
			if (to_plane > 0.0 && r > RING_INNER - ring_blur && r < RING_OUTER + 0.02 + ring_blur) {
				float cover = ring_cover(r, ring_blur);
				float toward = dot(place, to_sun_round);
				float shade = toward > 0.0 ? 1.0 : smoothstep(0.985, 1.015, length(place - toward * to_sun_round));
				bool sunny_side = eye_round.z * to_sun_round.z > 0.0;
				float brightness = sunny_side ? 0.92 : 0.75 * (1.0 - cover) + 0.05;
				vec3 ice = mix(vec3(0.42, 0.36, 0.30), vec3(0.86, 0.77, 0.64), smoothstep(0.1, 0.8, cover));
				vec4 ring = vec4(ice * (brightness * shade + 0.003) * sunlight, 1.0) * cover * shown;
				bool behind = inside > 0.0 && to_plane > reach;
				seen = behind ? over(seen, ring) : over(ring, seen);
			}
		}
		float spot = exp(-pow(length(off) / (1.15 * pixel_rad), 2.0)) * point_light * ahead;
		seen = over(seen, vec4(mix(tint, vec3(1.0), 0.35) * 1.4, 1.0) * spot * (1.0 - disc));
	}
	ALBEDO = seen.a > 1e-5 ? seen.rgb / seen.a : vec3(0.0);
	ALPHA = clamp(seen.a, 0.0, 1.0);
}
