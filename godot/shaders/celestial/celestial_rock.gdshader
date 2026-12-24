shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
// A small body near enough to show its shape: a shared sphere pushed into the body's lumps. `lumps` grows from 0, where the shape is the
// ellipsoid celestial_body.gdshader draws, so the change between the two is not seen. The three axes are published; the lumps are not.

#include "res://shaders/celestial/celestial_surface.gdshaderinc"

uniform vec3 half_axes = vec3(1.0);
uniform float lumps = 1.0;
uniform float seed = 1.0;
uniform float two_lobes = 0.0;
uniform vec3 to_sun = vec3(1.0, 0.0, 0.0);      // in body axes
uniform vec3 eye_body = vec3(0.0);              // in body axes, body radii
uniform float sunlight = 1.0;
uniform vec3 tint : source_color = vec3(0.5);

varying vec3 ground;
varying vec3 up_body;

float lobe(vec3 way, float at, float radius) {
	float along = way.x * at;
	return along + sqrt(max(along * along - at * at + radius * radius, 0.0));
}

vec3 shape(vec3 way) {
	float round_part = 1.0 + lumps * (0.17 * cel_noise(way * 1.7 + vec3(seed)).x + 0.06 * cel_noise(way * 4.1 + vec3(2.0 * seed)).x
			+ 0.015 * cel_noise(way * 9.7 + vec3(3.0 * seed)).x);
	float pair = max(lobe(way, 0.44, 0.60), lobe(way, -0.56, 0.62) * step(0.0, 0.62 - 0.56 * length(way.yz)));
	return way * (half_axes * round_part * mix(1.0, pair * 1.05, two_lobes * lumps));
}

void vertex() {
	vec3 way = normalize(vec3(VERTEX.x, -VERTEX.z, VERTEX.y));
	vec3 side = normalize(cross(way, abs(way.z) < 0.9 ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0)));
	vec3 other = cross(way, side);
	const float STEP_RAD = 0.02;
	vec3 here = shape(way);
	up_body = normalize(cross(shape(normalize(way + STEP_RAD * side)) - here, shape(normalize(way + STEP_RAD * other)) - here));
	up_body *= sign(dot(up_body, way));
	ground = here;
	VERTEX = here;
}

void fragment() {
	vec3 up = normalize(up_body);
	float footprint = max(length(fwidth(ground)), 1e-6);
	vec4 detail = cel_detail(ground + vec3(seed), 6.0, 7, 0.6, footprint);
	vec3 slope = 0.012 * detail.yzw + 0.38 * cel_craters(ground + vec3(seed), 1.6, 7, footprint).yzw;
	vec3 rough = normalize(up - lumps * (slope - up * dot(slope, up)));
	float lit = cel_lit(dot(rough, to_sun), dot(up, normalize(eye_body - ground)), 0.8, 0.02) * smoothstep(-0.02, 0.06, dot(up, to_sun));
	ALBEDO = tint * (1.0 + 0.12 * detail.x) * (1.25 * lit * sunlight + 0.0035);
}
