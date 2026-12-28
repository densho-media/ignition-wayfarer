"""Scout probes parked in the Bow Shield's rim (issue 92). Pure geometry in the probe frame: origin at the middle of the body, local +X in flight
direction. A parked probe has its dust film folded; flying ahead it opens the film to the front and turns its laser dish back to the ship."""
import math
import forward_shield as fsh
import front_lances

FILM_PETALS = 8


def table(s):
    return s['reconciled']['scouts']


def parked(s):
    """Parking places: index, azimuth, position of the body's middle and the outward direction."""
    import reconciled
    q = table(s); x = reconciled.rim_cover_x(s)+q['gap_to_cover_m']+q['body_length_m']/2; out = []
    for k, az in enumerate(q['azimuths_deg'], 1):
        a = math.radians(az); out.append(dict(index=k, azimuth=a, p=(x, q['r_m']*math.cos(a), q['r_m']*math.sin(a))))
    return out


def bus_mesh(s):
    """Eight-sided body with a stiff ring at each end, side radiators and four small thruster pods."""
    q = table(s); h, r = q['body_length_m']/2, q['body_radius_m']*0.72; body = front_lances.turned_profile([(-h+0.25, 0.0), (-h+0.25, r), (-h+0.33, r+0.03), (-h+0.41, r), (h-0.20, r), (h-0.14, r+0.03), (h-0.06, r), (h-0.06, 0.0)], 8)
    parts = [body]
    for k in range(4):
        a = math.radians(45+90*k); c, sn = math.cos(a), math.sin(a); pod = front_lances.turned_profile([(-h+0.05, 0.0), (-h+0.05, 0.05), (-h+0.17, 0.03), (-h+0.20, 0.06), (-h+0.52, 0.06), (-h+0.56, 0.0)], 10)
        parts.append(([(x, y+(r+0.07)*c, z+(r+0.07)*sn) for x, y, z in pod[0]], pod[1]))
        b = math.radians(90*k); cb, sb = math.cos(b), math.sin(b); vs = [(x, (r+d)*cb-t*sb, (r+d)*sb+t*cb) for t in (-0.012, 0.012) for x, d in ((-h+0.42, -0.03), (-0.20, -0.03), (-0.20, 0.13), (-h+0.42, 0.13))]
        parts.append((vs, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]))
    return fsh.merged(parts)


def dish_mesh(s):
    """The laser dish at the back, which sends the readings to the ship, with its small second mirror on three legs."""
    q = table(s); h, R = q['body_length_m']/2, q['body_radius_m']*0.85; x0 = -h+0.22; depth = 0.14
    bowl = front_lances.turned_profile([(x0, 0.0), *((x0-depth*(f*f), R*f) for f in (0.35, 0.7, 1.0)), *((x0-depth*(f*f)-0.02, R*f) for f in (0.97, 0.7, 0.35)), (x0-0.02, 0.0)], 24)
    small = front_lances.turned_profile([(x0-0.24, 0.0), (x0-0.24, 0.06), (x0-0.27, 0.05), (x0-0.27, 0.0)], 12)
    legs = [front_lances.strut_mesh((x0-0.25, 0.05*math.cos(a), 0.05*math.sin(a)), (x0-depth, 0.95*R*math.cos(a), 0.95*R*math.sin(a)), 0.008, 5) for a in (2*math.pi*k/3 for k in range(3))]
    return fsh.merged([bowl, small, *legs])


def petal_hinge(s):
    q = table(s)
    return q['body_length_m']/2-0.10, q['body_radius_m']*0.72+0.03


def film_petal_mesh(s):
    """One petal of the dust film in its hinge frame, folded back along the body: thin film in a light frame; +X runs from the hinge to the tip."""
    q = table(s); half = math.pi/FILM_PETALS; r0 = petal_hinge(s)[1]; L = q['film_radius_m']-r0; w0, w1 = r0*math.tan(half)*0.94, min(q['film_radius_m']*math.tan(half)*0.94, q['petal_half_width_m']); t = 0.004
    film = [(-x, y, z) for y in (-t, t) for x, z in ((0.0, -w0), (L, -w1), (L, w1), (0.0, w0))]; faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    rim = [(0.0, -w0), (-L, -w1), (-L, w1), (0.0, w0)]; bars = [front_lances.strut_mesh((a[0], 0.0, a[1]), (b[0], 0.0, b[1]), 0.012, 5) for a, b in zip(rim, rim[1:]+rim[:1])]
    return (film, faces), fsh.merged(bars)


def whole_petal(film, frame):
    return fsh.merged([film, frame])


def screen(s):
    """(name, ok, detail) for the parked probes."""
    import reconciled
    q = table(s); out = []; half = q['body_length_m']/2; reach = q['parked_radius_m']
    for p in parked(s):
        x, y, z = p['p']; depth = fsh.truss_aft_at(s, q['r_m']+reach)-(x+half)
        out.append((f"scout {p['index']} fits behind the truss", depth >= 0.2, f'{depth:.2f} m'))
        beam = min(math.hypot(y-by, z-bz)-radius-reach for by, bz, radius in reconciled.beam_openings(s))
        out.append((f"scout {p['index']} clear of the outer beams", beam >= 2.0, f'{beam:.1f} m'))
        rib = min(abs(math.remainder(p['azimuth']-sp['azimuth'], 2*math.pi)) for sp in fsh.truss(s)['spokes'])*q['r_m']-reach
        out.append((f"scout {p['index']} between two ribs", rib >= 0.3, f'{rib:.2f} m'))
    return out
