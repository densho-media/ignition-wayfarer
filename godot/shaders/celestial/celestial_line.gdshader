shader_type spatial;
render_mode unshaded, shadows_disabled, depth_draw_never, blend_mix, cull_disabled, fog_disabled;
// Orbits (a drawn guide, nothing is there to see) and comet tails: places in AU, moved to the sky around the eye.

uniform float range_m = 3000.0;
uniform mat3 to_scene = mat3(1.0);
uniform vec3 from_au = vec3(0.0);      // added to every vertex: minus the eye for an orbit, the nucleus from the eye for a tail
uniform vec3 colour : source_color = vec3(1.0);
uniform float strength = 1.0;
uniform bool tail = false;
uniform vec3 tail_along = vec3(1.0, 0.0, 0.0);
uniform vec3 tail_across = vec3(0.0, 1.0, 0.0);
uniform float tail_au = 0.1;
uniform float head_au = 0.0001;

varying vec2 at_tail;

void vertex() {
	vec3 place = from_au + VERTEX;
	if (tail) {
		float along = UV.x * UV.x;
		place = from_au + tail_along * (along * tail_au - head_au) + tail_across * UV.y * (head_au * 2.0 + along * tail_au * 0.09);
		at_tail = vec2(UV.x, UV.y);
	}
	VERTEX = to_scene * normalize(place) * range_m;
}

void fragment() {
	ALBEDO = colour;
	ALPHA = strength;
	if (tail) {
		float across = 1.0 - at_tail.y * at_tail.y;
		ALPHA = strength * across * across * pow(1.0 - at_tail.x, 1.6);
	}
}
