"""The planet maps of the helm and the spacewalk sky: godot/textures/planets/{earth,mars}.jpg, equirectangular, north up, longitude 0 centred.

    python3 tools/planet_textures.py mars
    python3 tools/planet_textures.py earth <earth-blue-marble.jpg> <clouds.png>

Earth joins NASA's Blue Marble (public domain) and a public-domain cloud map, both as shipped in the npm package three-globe 2.45.7
(example/img, example/clouds). Mars is drawn here: noise plus the large dark and bright regions at their mapped positions, an ILLUSTRATIVE
map, not an image of the planet. Needs numpy and Pillow; the build never runs it.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[1]/'godot/textures/planets'
MARS_SIZE = (1536, 768)
EARTH_SIZE = (2048, 1024)
JPEG_QUALITY = 86

# name: (longitude east deg, latitude deg, half width deg, half height deg, darkness; negative is brighter)
MARS_REGIONS = {
    'Syrtis Major': (70, 9, 9, 15, 0.95), 'Tyrrhena': (95, -18, 26, 9, 0.62), 'Cimmeria': (150, -24, 30, 9, 0.66), 'Sirenum': (-150, -32, 30, 9, 0.60),
    'Sabaeus': (20, -9, 24, 5, 0.80), 'Meridiani': (-3, -4, 9, 6, 0.80), 'Margaritifer': (-25, -12, 14, 12, 0.60), 'Erythraeum': (-40, -26, 26, 12, 0.62),
    'Solis': (-88, -26, 9, 6, 0.55), 'Acidalia': (-30, 46, 24, 13, 0.82), 'Utopia': (105, 48, 34, 10, 0.50), 'Boreal dunes': (0, 75, 180, 6, 0.45),
    'Hellas': (70, -43, 14, 10, -0.70), 'Argyre': (-43, -50, 9, 7, -0.45), 'Arabia': (22, 22, 30, 16, -0.35), 'Tharsis': (-108, 8, 32, 26, -0.38),
    'Elysium': (147, 24, 18, 14, -0.30), 'Amazonis': (-160, 14, 22, 18, -0.32)}
VALLES_MARINERIS = ((-95, -7), (-85, -7.5), (-75, -11), (-65, -13), (-55, -14), (-42, -10), (-35, 0))
VOLCANOES = ((-134, 18.5, 5.0), (-104, 11, 3.2), (-113, 1, 3.2), (-121, -9, 3.2), (147, 25, 3.0))


def sphere(size):
    w, h = size; lon = (np.arange(w)+0.5)/w*2*np.pi-np.pi; lat = np.pi/2-(np.arange(h)+0.5)/h*np.pi
    lon, lat = np.meshgrid(lon, lat)
    return lon, lat, np.stack([np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat)], -1)


def value_noise(p, seed):
    table = np.random.default_rng(seed).random(4096); cell = np.floor(p).astype(np.int64); f = p-cell; f = f*f*(3-2*f); out = 0.0
    for corner in np.ndindex(2, 2, 2):
        c = cell+np.array(corner); key = (c[..., 0]*73856093 ^ c[..., 1]*19349663 ^ c[..., 2]*83492791) & 4095
        weight = np.prod(np.where(np.array(corner) == 1, f, 1-f), axis=-1); out = out+weight*table[key]
    return out


def fractal(p, seed, octaves, start):
    total = sum(0.55**k for k in range(octaves))
    return sum(0.55**k*value_noise(p*start*2**k, seed+k) for k in range(octaves))/total


def blob(lon_deg, lat_deg, region):
    x, y, w, h, _ = region; dx = (lon_deg-x+180) % 360-180
    return np.exp(-((dx/w)**2+((lat_deg-y)/h)**2)**1.5)


def mars():
    lon, lat, p = sphere(MARS_SIZE); warp = np.stack([fractal(p, s, 5, 3.0) for s in (11, 31, 51)], -1)-0.5
    ragged = np.stack([fractal(p, s, 6, 11.0) for s in (131, 151)], -1)-0.5
    lon_deg = np.degrees(lon)+warp[..., 0]*46+ragged[..., 0]*30; lat_deg = np.degrees(lat)+warp[..., 1]*30+ragged[..., 1]*22
    detail = fractal(p+warp*0.25, 71, 7, 5.0); fine = fractal(p, 91, 5, 40.0)
    dark = sum(r[4]*blob(lon_deg, lat_deg, r) for r in MARS_REGIONS.values())
    dark = np.clip(dark*(0.75+2.2*(detail-0.42)), -0.8, 0.95)
    ochre, sand, basalt = np.array([176, 98, 58.0]), np.array([214, 146, 98.0]), np.array([74, 50, 42.0])
    shade = np.clip((detail-0.5)*3.6+0.5, 0, 1)[..., None]
    rgb = ochre*(1-shade)+(0.55*sand+0.45*ochre)*shade
    d = dark[..., None]; rgb = np.where(d > 0, rgb*(1-d)+basalt*d, rgb*(1+d*0.9)-sand*d*0.9)
    true_lon, true_lat = np.degrees(lon), np.degrees(lat)
    for k, ((x0, y0), (x1, y1)) in enumerate(zip(VALLES_MARINERIS, VALLES_MARINERIS[1:])):
        t = np.clip(((true_lon-x0)*(x1-x0)+(true_lat-y0)*(y1-y0))/((x1-x0)**2+(y1-y0)**2), 0, 1)
        gap = np.hypot(true_lon-(x0+t*(x1-x0)), true_lat-(y0+t*(y1-y0)))+(fine-0.5)*4.5
        rgb *= (1-0.38*np.exp(-(gap/(0.7+1.6*np.clip(1-abs(t+k-3)/3, 0, 1)))**2))[..., None]
    for x, y, r in VOLCANOES:
        gap = np.hypot((true_lon-x)*np.cos(lat), true_lat-y)
        rgb *= (1-0.16*np.exp(-((gap+(fine-0.5)*5)/r)**2))[..., None]
    rgb *= (0.86+0.28*fine)[..., None]
    drift = (detail-0.5)*22
    for edge, sign in ((80.0, 1), (83.0, -1)):
        ice = 1/(1+np.exp(-(sign*true_lat+drift-edge)/0.8)); rgb = rgb*(1-ice[..., None])+np.array([232, 226, 218.0])*ice[..., None]
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


def earth(ground, clouds):
    land = np.asarray(Image.open(ground).convert('RGB').resize(EARTH_SIZE, Image.LANCZOS), float)
    cover = np.asarray(Image.open(clouds).convert('RGBA').resize(EARTH_SIZE, Image.LANCZOS), float)
    alpha = cover[..., 3:]/255*(cover[..., :3].mean(-1, keepdims=True)/255)*0.9
    return Image.fromarray(np.clip(np.clip(land*1.25+4, 0, 255)*(1-alpha)+248*alpha, 0, 255).astype(np.uint8))


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True); name = sys.argv[1]
    image = mars() if name == 'mars' else earth(*sys.argv[2:4])
    image.save(OUT/f'{name}.jpg', quality=JPEG_QUALITY, optimize=True); print(name, image.size, (OUT/f'{name}.jpg').stat().st_size, 'bytes')
