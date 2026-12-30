"""The ignition of the home picture, mixed from the light passes (home_light_passes.py): every source glows as a grey body at its own
temperature, the exhaust edge is integrated along each camera ray, and one camera exposure closes down as the glow builds.

    /snap/bin/blender -b --python src/wayfarer/presentation/home_ignition.py -- --passes runs/ignite/home --out runs/ignite/stills --stills
"""
from pathlib import Path
import argparse
import json
import math
import sys
import numpy as np
import OpenImageIO as oiio
import PyOpenColorIO as ocio
import bpy
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'src/wayfarer')]
import look
import vertex_cluster
import vertex_engine
from spec import load

BLADE_STATIONS = 8
RIM_FULL_K, RIM_EMISSIVITY = 3000.0, 0.85          # fiji_crown rim radiators; the emissivity is PROTOTYPE
ARMOUR_FULL_K, ARMOUR_EMISSIVITY = 1800.0, 0.85    # the loop armour sits on the hot circuit (about 1800 K class)
DARK_K = 700.0                                     # nothing visible below this
HOME_EV = -2.5+3.2                                 # look.exterior exposure_ev + home_picture.EXPOSURE_EV
SHEATH = dict(rgb=(1.0, .113, .431), intensity_cd=94750.0, edge_width_m=.3, half_angle_deg=7.6, radius_m=5.2, start_e_fold_m=3.77, full_e_fold_m=1.13)
GLARE = ((3.0, .010), (12.0, .006), (48.0, .004), (150.0, .0025))   # (sigma at 1080 lines, share of the light scattered in the lens)


def read(path):
    return np.asarray(oiio.ImageBuf(str(path)).get_pixels(oiio.FLOAT))[..., :3]


def emission_rgb(s, kelvin, emissivity):
    """The Cycles emission strength of a grey body beside the picture's sunlit hull (the calibration of look.exterior)."""
    if kelvin <= DARK_K:
        return np.zeros(3)
    x = s['look']['exterior']; colour = np.array(look.kelvin_rgb(max(kelvin, 1000.0)))
    luminance = look.grey_body_luminance(kelvin, emissivity); Y = colour @ (.2126, .7152, .0722)
    return colour*x['sun_strength']*luminance/(x['sun_illuminance_lx']*Y)


def camera_rays(camera, width, height):
    m = np.array(camera['matrix']); sx, sy = camera['shift']; half = camera['sensor']/2/camera['lens']
    u = ((np.arange(width)+.5)/width-.5+sx)*2*half; v = ((.5-(np.arange(height)+.5)/height)*height/width+sy)*2*half
    d = np.stack([np.broadcast_to(u, (height, width)), np.broadcast_to(v[:, None], (height, width)), -np.ones((height, width))], -1)
    return m[:3, 3], d @ m[:3, :3].T


def exhaust_edge(s, camera, depth, e_fold_m):
    """Unit-strength radiance of the thin glowing edge round each invisible jet, hidden where the ship stands in front of it."""
    height, width = depth.shape; origin, rays = camera_rays(camera, width, height); image = np.zeros((height, width))
    engine = vertex_engine.stations(vertex_cluster.engine_spec(s)); q = SHEATH; w = q['edge_width_m']
    volume = 2*math.pi*q['radius_m']*w*math.sqrt(math.pi)*e_fold_m
    x = s['look']['exterior']; Y = float(np.array(q['rgb']) @ (.2126, .7152, .0722))
    strength = x['sun_strength']*q['intensity_cd']/4/volume/(x['sun_illuminance_lx']*Y)
    for p in vertex_cluster.placements(s):
        a, b, c = (np.array(v) for v in p['axes']); exit_point = np.array(p['origin'])+a*engine['exit']
        rel = origin-exit_point; o = np.array([rel @ a, rel @ b, rel @ c]); d = np.stack([rays @ a, rays @ b, rays @ c], -1)
        reach = 6*e_fold_m
        with np.errstate(divide='ignore', invalid='ignore'):
            t0, t1 = -o[0]/d[..., 0], (-reach-o[0])/d[..., 0]
        mid = -(o[1]*d[..., 1]+o[2]*d[..., 2])/(d[..., 1]**2+d[..., 2]**2); span = 25.0
        near = np.maximum(np.minimum(t0, t1), mid-span); far = np.minimum(np.maximum(t0, t1), mid+span); hit = far > near
        if not hit.any():
            continue
        n = 160; dn = d[hit]; a0, a1 = near[hit], far[hit]; step = (a1-a0)/n; total = np.zeros(len(a0)); limit = depth[hit]
        for k in range(n):
            t = a0+(k+.5)*step; back = -(o[0]+dn[:, 0]*t); r = np.hypot(o[1]+dn[:, 1]*t, o[2]+dn[:, 2]*t)
            ring = q['radius_m']+back*math.tan(math.radians(q['half_angle_deg']))
            total += np.where(t < limit, np.exp(-((r-ring)/w)**2-back/e_fold_m), 0)*step
        image[hit] += total*np.linalg.norm(dn, axis=1)*strength
    return image[..., None]*np.array(q['rgb'])


def blurred(image, sigma):
    f = max(1, int(sigma/3)); h, w, _ = image.shape; small = image[:h//f*f, :w//f*f].reshape(h//f, f, w//f, f, 3).mean((1, 3)); sg = sigma/f
    pad = int(4*sg)+1; small = np.pad(small, ((pad, pad), (pad, pad), (0, 0)))
    fy, fx = np.fft.fftfreq(small.shape[0])[:, None], np.fft.rfftfreq(small.shape[1])[None]
    kernel = np.exp(-2*(math.pi*sg)**2*(fx**2+fy**2))[..., None]
    small = np.fft.irfft2(np.fft.rfft2(small, axes=(0, 1))*kernel, s=small.shape[:2], axes=(0, 1))[pad:-pad, pad:-pad]
    y, x = (np.clip((np.arange(n)+.5)/f-.5, 0, m-1) for n, m in ((h, small.shape[0]), (w, small.shape[1])))
    y0, x0 = y.astype(int), x.astype(int); y1, x1 = np.minimum(y0+1, small.shape[0]-1), np.minimum(x0+1, small.shape[1]-1)
    ty, tx = (y-y0)[:, None, None], (x-x0)[None, :, None]
    return (small[y0][:, x0]*(1-tx)+small[y0][:, x1]*tx)*(1-ty)+(small[y1][:, x0]*(1-tx)+small[y1][:, x1]*tx)*ty


class Picture:
    def __init__(self, passes):
        self.s = load(ROOT)[0]; camera = json.loads((passes/'camera.json').read_text())
        self.sun = read(passes/'sun.exr'); self.blade = [read(passes/f'blade_{k}.exr') for k in range(BLADE_STATIONS)]
        self.rim, self.armour = read(passes/'rim.exr'), read(passes/'armour.exr')
        layers = [oiio.ImageBuf(str(passes/'depth.exr'), i, 0) for i in range(oiio.ImageBuf(str(passes/'depth.exr')).nsubimages)]
        depth = np.asarray(next(b for b in layers if 'Depth' in b.spec().channelnames[0]).get_pixels(oiio.FLOAT))[..., 0]
        self.edge_start = exhaust_edge(self.s, camera, depth, SHEATH['start_e_fold_m'])
        self.edge_full = exhaust_edge(self.s, camera, depth, SHEATH['full_e_fold_m'])
        config = ocio.Config.CreateFromFile(str(Path(bpy.utils.resource_path('LOCAL'))/'datafiles/colormanagement/config.ocio'))
        agx = ocio.DisplayViewTransform(src='Linear Rec.709', display='sRGB', view='AgX')
        punchy = ocio.GroupTransform([ocio.LookTransform(src='Linear Rec.709', dst='Linear Rec.709', looks='AgX - Punchy'), agx])
        self.display, self.display_glow = (config.getProcessor(t).getDefaultCPUProcessor() for t in (agx, punchy))

    def frame(self, q):
        glow = np.zeros_like(self.sun)
        for image, kelvin in zip(self.blade, q['blade_K']):
            glow += image*emission_rgb(self.s, kelvin, self.s['radiators']['emissivity']['value'])
        light = self.sun+glow+self.rim*emission_rgb(self.s, q['rim_K'], RIM_EMISSIVITY)+self.armour*emission_rgb(self.s, q['armour_K'], ARMOUR_EMISSIVITY)
        vivid = np.clip(glow.sum(-1, keepdims=True)/np.maximum(light.sum(-1, keepdims=True), 1e-9), 0, 1)
        light += self.edge_start*q['edge_start']+self.edge_full*q['edge_full']
        light *= 2.0**q['ev']; scale = light.shape[0]/1080 if light.shape[1] > light.shape[0] else light.shape[1]/1080
        if q['rim_K'] > DARK_K:
            light = light*(1-sum(w for _, w in GLARE))+sum(blurred(light, sigma*scale)*w for sigma, w in GLARE)
        plain, glowing = (np.ascontiguousarray(light.astype(np.float32)) for _ in range(2))
        self.display.applyRGB(plain); self.display_glow.applyRGB(glowing)
        return np.clip(plain*(1-vivid)+glowing*vivid, 0, 1)


STILLS = {
    'dark': dict(blade_K=[300]*8, rim_K=300, armour_K=300, edge_start=0, edge_full=0, ev=HOME_EV),
    'ignition': dict(blade_K=[1510, 1440, 1330, 1180, 950, 300, 300, 300], rim_K=2520, armour_K=1510, edge_start=1, edge_full=0, ev=.3),
    'full': dict(blade_K=[1800]*8, rim_K=3000, armour_K=1800, edge_start=0, edge_full=1, ev=-2.0),
}


FPS, LIT_S, SHUTDOWN_S, END_S = 24, 1.0, 11.6, 20.6     # time is compressed; the real ramp and cooling times are OPEN


def moment(t):
    """The sources and the exposure t seconds into the film: power ramps up, the hot lithium runs forward along the panels, the picture
    can stand still from 11 s (web/index.html HOLD_S) to SHUTDOWN_S, then every surface radiates its heat away (T falls as (1 + t/tau)^(-1/3))."""
    burning = min(t, SHUTDOWN_S); since = max(burning-LIT_S, 0.0); off = max(t-SHUTDOWN_S, 0.0)
    power = min(1.0, .3*min(1.0, since/.4)+.7*(1-math.cos(math.pi*min(1.0, max(0.0, since-1.0)/6.0)))/2)

    def heated(full_K, delay_s, tau_s):
        return 300+(full_K*power**.25-300)*(1-math.exp(-max(0.0, since-delay_s)/tau_s))

    def cooled(kelvin, tau_s):
        return kelvin*(1+off/tau_s)**(-1/3)
    blade = [cooled(heated(1800.0, .6+.75*k, 1.0), 2.2) for k in range(BLADE_STATIONS)]
    rim, armour = cooled(heated(RIM_FULL_K, 0.0, .45), .3), cooled(heated(ARMOUR_FULL_K, .2, .8), .6)
    jet = min(1.0, since/.25)*max(0.0, 1-off/.3); steady = max(0.0, (power-.3)/.7)
    glow = float(np.mean([visible_glow(k)/visible_glow(1800.0) for k in blade]))
    ev = HOME_EV-2.7*math.log2(1+6.7*glow)/math.log2(7.7)-.35*min(1.0, (max(rim, 300)/RIM_FULL_K)**8)*(1-glow)
    return dict(blade_K=blade, rim_K=rim, armour_K=armour, edge_start=jet*(1-steady), edge_full=jet*steady, ev=ev)


def visible_glow(kelvin):
    return look.grey_body_luminance(max(kelvin, 300.0), .9)


def film(picture, path, part, parts):
    """One slice of the film as a lossless file; tools/home_ignition_film.sh joins the slices."""
    import subprocess
    frames = range(round(END_S*FPS))[part*round(END_S*FPS)//parts:(part+1)*round(END_S*FPS)//parts]; height, width = picture.sun.shape[:2]
    encoder = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{width}x{height}', '-r', str(FPS),
                                '-i', '-', '-c:v', 'ffv1', str(path)], stdin=subprocess.PIPE)
    for n in frames:
        dither = np.random.default_rng(n).random((height, width, 1))
        encoder.stdin.write((picture.frame(moment(n/FPS))*255+dither).clip(0, 255).astype(np.uint8).tobytes())
    encoder.stdin.close(); encoder.wait()


def save(path, image):
    from_float = (image*255+.5).astype(np.uint8); buf = oiio.ImageBuf(oiio.ImageSpec(image.shape[1], image.shape[0], 3, oiio.UINT8))
    buf.set_pixels(oiio.ROI(), from_float); buf.write(str(path))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--passes', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--stills', action='store_true'); ap.add_argument('--film', type=int, nargs=2, metavar=('PART', 'PARTS'))
    a = ap.parse_args(sys.argv[sys.argv.index('--')+1:]); a.out.mkdir(parents=True, exist_ok=True)
    picture = Picture(a.passes)
    if a.film:
        film(picture, a.out/f'part_{a.film[0]}.mkv', *a.film)
    for name, q in STILLS.items() if a.stills else ():
        save(a.out/f'{name}.png', picture.frame(q)); print('WF_STILL', name, flush=True)
