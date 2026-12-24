shader_type sky;

#include "res://shaders/hero_sky.gdshaderinc"

uniform vec3 sun_direction = vec3(0.57, 0.76, 0.48);
uniform vec3 fill_direction = vec3(-0.72, -0.31, -0.62);
uniform vec3 fill_color = vec3(0.42, 0.62, 1.0);
uniform vec3 background = vec3(0.001, 0.002, 0.003);
uniform float surround_energy = 0.55;
uniform float star_cells = 90.0;
uniform float star_radius_rad = 0.0011;
uniform float star_energy = 0.9;

void sky() {
	if (AT_CUBEMAP_PASS) {
		COLOR = hero_surround(EYEDIR, sun_direction, fill_direction, fill_color, surround_energy);
	} else {
		COLOR = background + hero_stars(EYEDIR, star_cells, star_radius_rad, star_energy);
	}
}
