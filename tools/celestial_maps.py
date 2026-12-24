"""The surface maps of the celestial renderer: godot/solar/maps/<body>.jpg, equirectangular, north up, longitude 0 centred, east to the right.

    python3 tools/celestial_maps.py <folder of stellarium_23.4.orig.tar.gz unpacked>

Shrinks the maps Stellarium 23.4 ships whose licences allow reuse with credit (godot/solar/maps/CREDITS.md) and prints each map's mean
colour, the tint WfCelestialLooks shows before a body is large enough for its map. Needs Pillow; the build never runs it.
"""
from pathlib import Path
import sys

from PIL import Image

OUT = Path(__file__).resolve().parents[1]/'godot/solar/maps'
JPEG_QUALITY = 84
SIZE = (512, 256)
LARGE_SIZE = (1024, 512)
LARGE = ('moon',)
BODIES = ('mercury', 'venus', 'moon', 'jupiter', 'saturn', 'neptune', 'io', 'europa', 'ganymede', 'enceladus', 'tethys', 'dione', 'rhea',
          'miranda', 'ariel', 'umbriel', 'titania', 'oberon', 'triton', 'pluto', 'charon', 'ceres', 'vesta')


def main(argv):
    textures = Path(argv[0])/'textures'
    OUT.mkdir(parents=True, exist_ok=True)
    for body in BODIES:
        image = Image.open(textures/f'{body}.png').convert('RGB').resize(LARGE_SIZE if body in LARGE else SIZE, Image.LANCZOS)
        target = OUT/f'{body}.jpg'
        image.save(target, quality=JPEG_QUALITY, optimize=True)
        equator = image.crop((0, image.height//4, image.width, image.height*3//4)).resize((1, 1), Image.BOX)
        print(f'{body}: {target.stat().st_size} bytes, mean #%02x%02x%02x' % equator.getpixel((0, 0)))


if __name__ == '__main__':
    main(sys.argv[1:])
