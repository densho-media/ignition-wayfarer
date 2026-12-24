"""Rebuild the Solar System catalogue (#192) from its published sources; tools/solar_catalogue.py evaluates and checks the result.

    python3 -m venv <env> && <env>/bin/pip install numpy scipy jplephem
    <env>/bin/python tools/solar_catalogue_build.py [--cache DIR]      # two to three minutes after the downloads (1 GB, kept in the cache)

Every source is a pinned file checked by SHA-256. Planets and the Moon are fitted to JPL DE440. Asteroids, comets and Kuiper objects start
from JPL Small-Body Database elements, are integrated here under the Sun and the DE440 planets, and are fitted to that path. Moons are
fitted to their published analytical theories. Each body's error is the largest miss against its own reference on dates the fit never saw.
Needs a C compiler (the moon theories are C sources). The site build never runs this.
"""
import argparse
import ctypes
import gzip
import hashlib
import io
import json
import math
from multiprocessing import Pool
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tomllib
import urllib.request
import zipfile

import numpy as np
from jplephem.spk import SPK
from scipy.integrate import solve_ivp
from scipy.interpolate import CubicHermiteSpline
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solar_catalogue as sc

VALID = ('2020-01-01', '2060-01-01')
NARROWER_WINDOWS = (('2022-01-01', '2050-01-01'), ('2025-01-01', '2045-01-01'), ('2030-01-01', '2040-01-01'))
SMALL_BODY_ERROR_LIMIT = 0.01           # largest miss accepted, as a share of the distance from the Sun
OBLIQUITY_J2000_RAD = math.radians(84381.448/3600)
SEED = 192
DRIFT_DEGREES = (1, 3)
FIT_DATES, HELD_OUT_DATES = 1500, 4001
KM = 1000.0
SMALLEST_CLAIMED_ERROR_M = 1000.0
DISAGREEMENT_WITH_A_SECOND_SOURCE_M = {'TRITON': 500e3, 'CHARON': 700e3}
DAY_S = 86400.0
C_KM_S = 299792.458
GRAVITATIONAL_CONSTANT = 6.67430e-11  # CODATA 2018

FILES = {
    'DE440': ('naif_de440-2020.12.21.1-py3-none-any.whl', 'naif-de440', None),
    'SB441': ('jpl_small_bodies_de441_n16-2021.3.31.1-py3-none-any.whl', 'jpl-small-bodies-de441-n16', None),
    'KSTARS': ('kstars-data_3.6.2-2ubuntu5_all.deb', None, 'http://archive.ubuntu.com/ubuntu/pool/universe/k/kstars/kstars-data_3.6.2-2ubuntu5_all.deb'),
    'STELLARIUM': ('stellarium_23.4.orig.tar.gz', None, 'http://archive.ubuntu.com/ubuntu/pool/universe/s/stellarium/stellarium_23.4.orig.tar.gz'),
}
SHA256 = {
    'DE440': '527193373382b157b4aa6820c9a90dd211df5fd2cb62725a18931183f47a91c4',
    'SB441': '43b7083bb1786a5dbf7a669b306b17d257dbd49694899f52be059d9ba3e34cfb',
    'KSTARS': '9d4f97c2e1fe981463ade8dd5c85174081335d1844334366ec5d082026969af2',
    'STELLARIUM': 'db4db9f205cc13fb68e3f3c4c895754d16868e4d25a14da44db6d0d809e39943',
}
SOURCES = {
    'JPL_DE440': {
        'title': 'JPL Planetary and Lunar Ephemeris DE440 (Park, Folkner, Williams, Boggs 2021, AJ 161:105)', 'url': 'https://doi.org/10.3847/1538-3881/abd414',
        'gives': 'positions of the Sun, planets, Moon and Pluto system; mass parameters', 'obtained_from': 'PyPI naif-de440 2020.12.21.1 (NAIF de440.bsp)'},
    'JPL_SBDB': {
        'title': 'NASA/JPL Small-Body Database, Query API 1.0', 'url': 'https://ssd-api.jpl.nasa.gov/doc/sbdb_query.html',
        'gives': 'osculating elements, orbit solution numbers and diameters of asteroids, comets and Kuiper objects',
        'obtained_from': 'the JPL query results shipped unchanged in Ubuntu kstars-data 5:3.6.2-2ubuntu5 (asteroids.dat, comets.dat; 2022)'},
    'JPL_SB441': {
        'title': 'JPL small-body perturber ephemeris SB441-N16', 'url': 'https://ssd.jpl.nasa.gov/doc/Park.2021.AJ.DE440.pdf',
        'gives': 'an independent path of the largest asteroids, used only to check this catalogue', 'obtained_from': 'PyPI jpl-small-bodies-de441-n16 2021.3.31.1'},
    'NASA_FACT_SHEETS': {
        'title': 'NASA planetary and Sun fact sheets', 'url': 'https://nssdc.gsfc.nasa.gov/planetary/factsheet/',
        'gives': 'radii of the Sun and planets', 'obtained_from': 'data/space_navigator.toml'},
    'IAU_WGCCRE': {
        'title': 'IAU Working Group on Cartographic Coordinates and Rotational Elements, 2015 report (Archinal et al. 2018)', 'url': 'https://doi.org/10.1007/s10569-017-9805-5',
        'gives': 'poles, prime meridians and radii of moons; the direction of Charon, which always faces Pluto',
        'obtained_from': 'Stellarium 23.4 source (ssystem_major.ini, RotationElements.cpp)'},
    'IMCCE_MARSSAT': {
        'title': 'Ephemerides of the Martian satellites, version 1.0 (Lainey, Dehant, Paetzold 2007)', 'url': 'https://doi.org/10.1051/0004-6361:20065466',
        'gives': 'positions of Phobos and Deimos', 'obtained_from': 'Stellarium 23.4 source (marssat.c)'},
    'IMCCE_L12': {
        'title': 'L1.2 theory of the Galilean satellites (Lainey, Duriez, Vienne 2006)', 'url': 'https://doi.org/10.1051/0004-6361:20064941',
        'gives': 'positions of Io, Europa, Ganymede and Callisto', 'obtained_from': 'Stellarium 23.4 source (l12.c)'},
    'IMCCE_TASS17': {
        'title': 'TASS 1.7 theory of the Saturnian satellites (Vienne, Duriez 1995, A&A 297, 588)', 'url': 'https://ui.adsabs.harvard.edu/abs/1995A%26A...297..588V',
        'gives': 'positions of Enceladus, Tethys, Dione, Rhea, Titan and Iapetus', 'obtained_from': 'Stellarium 23.4 source (tass17.c)'},
    'IMCCE_GUST86': {
        'title': 'GUST86 theory of the Uranian satellites (Laskar, Jacobson 1987, A&A 188, 212)', 'url': 'https://ui.adsabs.harvard.edu/abs/1987A%26A...188..212L',
        'gives': 'positions of Miranda, Ariel, Umbriel, Titania and Oberon', 'obtained_from': 'Stellarium 23.4 source (gust86.c)'},
    'JACOBSON_1990': {
        'title': 'The orbits of the satellites of Neptune (Jacobson 1990, A&A 231, 241)', 'url': 'https://ui.adsabs.harvard.edu/abs/1990A%26A...231..241J',
        'gives': 'the orbit of Triton', 'obtained_from': 'xplanet 1.3.1 source (src/libephemeris/libmoons/neptune.cpp)'},
    'NASA_OORT_CLOUD': {
        'title': 'NASA Science, Oort Cloud: Facts', 'url': 'https://science.nasa.gov/solar-system/oort-cloud/facts/',
        'gives': 'extent and estimated number of Oort Cloud bodies', 'obtained_from': 'web search summary of the page, 2026-12-24'},
    'DQT_1987': {
        'title': 'The formation and extent of the solar system comet cloud (Duncan, Quinn, Tremaine 1987, AJ 94, 1330)', 'url': 'https://articles.adsabs.harvard.edu/pdf/1987AJ.....94.1330D',
        'gives': 'the simulated density of the Oort Cloud, falling as distance to the power -3.5 between 3,000 and 50,000 AU', 'obtained_from': 'web search summary of papers citing it, 2026-12-24'},
}
EVIDENCE = {
    'EPHEMERIS': 'a position from an ephemeris or theory fitted to observations, reduced here to a compact form',
    'INTEGRATED': 'a measured orbit carried forward here under the gravity of the Sun and planets',
    'SAMPLE_STATISTICS': 'drawn from the spread of known orbits; favours large and near objects, which are easier to find',
    'INFERRED': 'drawn from a theoretical model; no member has ever been observed in place',
}
PLANETS = [('MERCURY', 'Mercury', 1), ('VENUS', 'Venus', 2), ('MARS', 'Mars', 4), ('JUPITER', 'Jupiter', 5), ('SATURN', 'Saturn', 6), ('URANUS', 'Uranus', 7),
           ('NEPTUNE', 'Neptune', 8)]
MOONS = [
    ('PHOBOS', 'MARS', 'IMCCE_MARSSAT', 0), ('DEIMOS', 'MARS', 'IMCCE_MARSSAT', 1),
    ('IO', 'JUPITER', 'IMCCE_L12', 0), ('EUROPA', 'JUPITER', 'IMCCE_L12', 1), ('GANYMEDE', 'JUPITER', 'IMCCE_L12', 2), ('CALLISTO', 'JUPITER', 'IMCCE_L12', 3),
    ('ENCELADUS', 'SATURN', 'IMCCE_TASS17', 1), ('TETHYS', 'SATURN', 'IMCCE_TASS17', 2), ('DIONE', 'SATURN', 'IMCCE_TASS17', 3), ('RHEA', 'SATURN', 'IMCCE_TASS17', 4),
    ('TITAN', 'SATURN', 'IMCCE_TASS17', 5), ('IAPETUS', 'SATURN', 'IMCCE_TASS17', 6),
    ('MIRANDA', 'URANUS', 'IMCCE_GUST86', 0), ('ARIEL', 'URANUS', 'IMCCE_GUST86', 1), ('UMBRIEL', 'URANUS', 'IMCCE_GUST86', 2), ('TITANIA', 'URANUS', 'IMCCE_GUST86', 3),
    ('OBERON', 'URANUS', 'IMCCE_GUST86', 4),
    ('TRITON', 'NEPTUNE', 'JACOBSON_1990', None), ('CHARON', 'PLUTO', 'IAU_WGCCRE', None)]
THEORY = {'IMCCE_MARSSAT': 'GetMarsSatCoor', 'IMCCE_L12': 'GetL12Coor', 'IMCCE_TASS17': 'GetTass17Coor', 'IMCCE_GUST86': 'GetGust86Coor'}
ASTEROIDS = ['1 Ceres', '2 Pallas', '4 Vesta', '10 Hygiea', '16 Psyche', '243 Ida', '253 Mathilde', '433 Eros', '624 Hektor', '951 Gaspra', '2060 Chiron',
             '10199 Chariklo']
KUIPER = ['15760 Albion', '20000 Varuna', '28978 Ixion', '50000 Quaoar', '90377 Sedna', '90482 Orcus', '136108 Haumea', '136199 Eris', '136472 Makemake',
          '225088 Gonggong', '486958 Arrokoth']
COMETS = {'1P/Halley': 'Halley', '2P/Encke': 'Encke', '55P/Tempel-Tuttle': 'Tempel-Tuttle', '67P/Churyumov-Gerasimenko': 'Churyumov-Gerasimenko', '109P/Swift-Tuttle': 'Swift-Tuttle',
          'C/1995 O1 (Hale-Bopp)': 'Hale-Bopp'}
SB441_IDS = {'1 Ceres': 2000001, '2 Pallas': 2000002, '4 Vesta': 2000004, '10 Hygiea': 2000010, '16 Psyche': 2000016}

ECLIPTIC_FROM_EQUATOR = np.array([[1, 0, 0], [0, math.cos(OBLIQUITY_J2000_RAD), math.sin(OBLIQUITY_J2000_RAD)],
                                  [0, -math.sin(OBLIQUITY_J2000_RAD), math.cos(OBLIQUITY_J2000_RAD)]])


# ---------------------------------------------------------------------------------------------------------------------------- sources
def fetch(key, cache):
    name, package, url = FILES[key]
    path = cache/name
    if not path.exists():
        if package:
            release = json.load(urllib.request.urlopen(f'https://pypi.org/pypi/{package}/json'))
            url = next(u['url'] for files in release['releases'].values() for u in files if u['filename'] == name)
        print('download', url, flush=True)
        urllib.request.urlretrieve(url, path)
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        while block := handle.read(1 << 22):
            digest.update(block)
    if digest.hexdigest() != SHA256[key]:
        raise SystemExit(f'{path}: SHA-256 {digest.hexdigest()} is not the pinned {SHA256[key]}')
    return path


def unpack(cache):
    """The files the build reads, once per cache."""
    out = cache/'unpacked'
    out.mkdir(parents=True, exist_ok=True)
    paths = {'de440': out/'de440.bsp', 'sb441': out/'sb441-n16.bsp', 'asteroids': out/'asteroids.dat', 'comets': out/'comets.dat',
             'theory': out/'theory.so', 'ini': out/'ssystem_major.ini'}
    archives = {key: fetch(key, cache) for key in FILES}
    for key, archive in (('de440', 'DE440'), ('sb441', 'SB441')):
        if not paths[key].exists():
            with zipfile.ZipFile(archives[archive]) as wheel:
                paths[key].write_bytes(wheel.read(next(n for n in wheel.namelist() if n.endswith(paths[key].name))))
    if not paths['comets'].exists():
        members = subprocess.run(['dpkg-deb', '--fsys-tarfile', archives['KSTARS']], check=True, capture_output=True).stdout
        with tarfile.open(fileobj=io.BytesIO(members)) as package:
            for key in ('asteroids', 'comets'):
                paths[key].write_bytes(package.extractfile(f'./usr/share/kstars/{key}.dat').read())
    if not paths['theory'].exists():
        sources = out/'theory'
        sources.mkdir(exist_ok=True)
        with tarfile.open(archives['STELLARIUM']) as package:
            for member in package:
                name = Path(member.name).name
                if name == 'ssystem_major.ini':
                    paths['ini'].write_bytes(package.extractfile(member).read())
                elif re.fullmatch(r'(marssat|l12|tass17|gust86|calc_interpolated_elements|elliptic_to_rectangular)\.[ch]', name):
                    (sources/name).write_bytes(package.extractfile(member).read())
        subprocess.run(['cc', '-O2', '-shared', '-fPIC', '-o', paths['theory'], *sorted(sources.glob('*.c')), '-lm'], check=True)
    return paths


def ini_sections(path):
    sections, current = {}, None
    for line in path.read_text().splitlines():
        line = line.split('#')[0].strip()
        if line.startswith('['):
            current = sections.setdefault(line[1:-1].upper(), {})
        elif '=' in line and not line.startswith(';') and current is not None:
            key, value = line.split('=', 1)
            current[key.strip()] = value.strip()
    return sections


def kernel_mass_parameters(path):
    """GM in km3/s2 from the comment area of DE440 itself."""
    text = SPK.open(str(path)).comments()
    row = r'{}\s+[\d.e+-]+\s+[\d.e+-]+\s+(\d+\.\d+)'
    def gm(name):
        return float(re.search(row.format(name), text).group(1))
    return {**{i: gm(f'GM{i}') for i in range(1, 10)}, 3: gm('GMB'), 10: gm('GMS'), 301: gm('GMM')}


# ---------------------------------------------------------------------------------------------------------------------- fitted orbits
def dates(window, count, held_out=False):
    first, last = (sc.jd_tdb(d) for d in window)
    if held_out:
        return np.linspace(first, last, count)
    return first + (last - first)*np.sort(np.random.default_rng(SEED).beta(0.7, 0.7, count))


def vector_positions(record, jd):
    """solar_catalogue.ellipse_position over an array of dates."""
    t = (np.asarray(jd) - sc.JD_J2000)/sc.DAYS_PER_CENTURY
    poly = lambda c: np.polynomial.polynomial.polyval(t, c)
    def vector(r):
        turn = np.radians(r['turn_deg'][0] + r['turn_deg'][1]*t)
        return poly(r['x']) + r['turning']*np.cos(turn), poly(r['y']) + r['turning']*np.sin(turn)
    a = poly(record['a_m'])
    k, h = vector(record['eccentricity'])
    q, p = vector(record['tilt'])
    e, perihelion = np.minimum(np.hypot(k, h), 0.99999), np.arctan2(h, k)
    m = np.remainder(np.radians(np.fmod(poly(record['mean_longitude_deg']), 360.0)) - perihelion + np.pi, 2*np.pi) - np.pi
    low, high, anomaly = m - e, m + e, m + 0.85*e*np.sign(np.sin(m))
    for _ in range(40):
        excess = anomaly - e*np.sin(anomaly) - m
        high, low = np.where(excess > 0, anomaly, high), np.where(excess > 0, low, anomaly)
        following = anomaly - excess/(1 - e*np.cos(anomaly))
        following = np.where((following < low) | (following > high), (low + high)/2, following)
        done = np.max(np.abs(following - anomaly)) < 1e-14
        anomaly = following
        if done:
            break
    along, across = a*(np.cos(anomaly) - e), a*np.sqrt(1 - e*e)*np.sin(anomaly)
    x, y = along*np.cos(perihelion) - across*np.sin(perihelion), along*np.sin(perihelion) + across*np.cos(perihelion)
    s = 1 + p*p + q*q
    out = np.stack([((1 - p*p + q*q)*x + 2*p*q*y)/s, (2*p*q*x + (1 + p*p - q*q)*y)/s, (-2*p*x + 2*q*y)/s], -1)
    return out if 'plane_axes' not in record else out @ np.array(record['plane_axes'])


def drifting_record(x, unit_m):
    a, turns, k, h, q, p = np.reshape(x, (6, -1)).tolist()
    vector = lambda x_part, y_part: {'x': x_part, 'y': y_part, 'turning': 0.0, 'turn_deg': [0.0, 0.0]}
    return {'form': 'ELLIPSE', 'a_m': [c*unit_m for c in a], 'mean_longitude_deg': [c*360 for c in turns], 'eccentricity': vector(k, h), 'tilt': vector(q, p)}


def equinoctial(r, v, gm):
    """a, mean longitude (rad), k, h, q, p of an osculating orbit; km and km/s."""
    distance, h_vec = np.linalg.norm(r), np.cross(r, v)
    w = h_vec/np.linalg.norm(h_vec)
    p, q = w[0]/(1 + w[2]), -w[1]/(1 + w[2])
    s = 1 + p*p + q*q
    f = np.array([1 - p*p + q*q, 2*p*q, -2*p])/s
    g = np.array([2*p*q, 1 + p*p - q*q, 2*q])/s
    e_vec = np.cross(v, h_vec)/gm - r/distance
    k, h = e_vec @ f, e_vec @ g
    a = 1/(2/distance - v @ v/gm)
    e, perihelion = math.hypot(k, h), math.atan2(h, k)
    nu = math.atan2(r @ g, r @ f) - perihelion
    anomaly = 2*math.atan2(math.sqrt(1 - e)*math.sin(nu/2), math.sqrt(1 + e)*math.cos(nu/2))
    return a, anomaly - e*math.sin(anomaly) + perihelion, k, h, q, p


def fit_drifting_ellipse(jd, target_m, velocity_m_s, gm):
    """Slowly drifting elements (a line or a cubic in time, whichever fits better), fitted to a heliocentric path."""
    unit = np.median(np.linalg.norm(target_m, axis=1))
    elements = np.array([equinoctial(r/KM, v/KM, gm) for r, v in zip(target_m, velocity_m_s)])
    elements[:, 1] = np.unwrap(elements[:, 1]) if len(jd) > 2 else elements[:, 1]
    t = (jd - sc.JD_J2000)/sc.DAYS_PER_CENTURY
    period_centuries = 2*math.pi*math.sqrt(np.median(elements[:, 0])**3/gm)/DAY_S/sc.DAYS_PER_CENTURY
    turns = elements[:, 1]/(2*math.pi)
    reference = t[len(t)//2]
    turns = turns + np.round((t - reference)/period_centuries + turns[len(t)//2] - turns)
    columns = [elements[:, 0]*KM/unit, turns, *elements[:, 2:].T]
    distance = np.linalg.norm(target_m, axis=1)[:, None]
    miss = lambda x: ((vector_positions(drifting_record(x, unit), jd) - target_m)/distance).ravel()
    attempts = [least_squares(miss, np.concatenate([np.polynomial.polynomial.polyfit(t, y, degree) for y in columns]), x_scale='jac', max_nfev=60)
                for degree in DRIFT_DEGREES]
    return drifting_record(min(attempts, key=lambda s: s.cost).x, unit)


def largest_miss(record, jd, target_m):
    miss = np.linalg.norm(vector_positions(record, jd) - target_m, axis=1)
    return miss.max(), (miss/np.linalg.norm(target_m, axis=1)).max()


# ------------------------------------------------------------------------------------------------------------------------- the planets
class Kernel:
    def __init__(self, path):
        self.spk = SPK.open(str(path))

    def path(self, target, jd, centre=0):
        position, velocity = self.spk[centre, target].compute_and_differentiate(np.asarray(jd))
        return (ECLIPTIC_FROM_EQUATOR @ position).T, (ECLIPTIC_FROM_EQUATOR @ velocity).T/DAY_S

    def heliocentric(self, target, jd):
        (r, v), (r_sun, v_sun) = self.path(target, jd), self.path(10, jd)
        return (r - r_sun)*KM, (v - v_sun)*KM


def fit_planet(kernel, gm, target):
    fit, check = dates(VALID, FIT_DATES), dates(VALID, HELD_OUT_DATES, True)
    record = fit_drifting_ellipse(fit, *kernel.heliocentric(target, fit), gm[10] + gm[target])
    return record, largest_miss(record, check, kernel.heliocentric(target, check)[0])[0]


# --------------------------------------------------------------------------------------------------------------------------- the Moon
LUNAR_ARGUMENTS_DEG = {'D': (297.8501921, 445267.1114034), 'M': (357.5291092, 35999.0502909), 'P': (134.9633964, 477198.8675055), 'F': (93.2720950, 483202.0175233)}
LUNAR_TERM_FLOOR = {'longitude_deg': 0.0008, 'latitude_deg': 0.0008, 'distance_m': 12000.0}


def lunar_combinations(odd_latitude):
    for d in range(-4, 5):
        for m in range(-2, 3):
            for p in range(-4, 5):
                for f in range(-3, 4):
                    leading = next((c for c in (d, p, f, m) if c), 0)
                    if leading > 0 and (f % 2 == 1) == odd_latitude and abs(d) + abs(m) + abs(p) + abs(f) <= 7:
                        yield d, m, p, f


def fit_moon(kernel):
    def spherical(jd):
        moon, earth = kernel.path(301, jd, 3)[0], kernel.path(399, jd, 3)[0]
        r = (moon - earth)*KM
        distance = np.linalg.norm(r, axis=1)
        return r, np.degrees(np.unwrap(np.arctan2(r[:, 1], r[:, 0]))), np.degrees(np.arcsin(r[:, 2]/distance)), distance
    fit = np.arange(*(sc.jd_tdb(d) for d in VALID), 1.9)
    r, longitude, latitude, distance = spherical(fit)
    t = (fit - sc.JD_J2000)/sc.DAYS_PER_CENTURY
    phase, rate = (np.array([LUNAR_ARGUMENTS_DEG[k][i] for k in 'DMPF']) for i in (0, 1))
    longitude += 360*round((218.3 + 481267.88*t[0] - longitude[0])/360)
    record = {'form': 'SERIES'}
    for name, values, odd, order in (('longitude_deg', longitude, False, 2), ('latitude_deg', latitude, True, 1), ('distance_m', distance, False, 0)):
        combinations = np.array(list(lunar_combinations(odd)))
        powers = [t**i for i in range(order + 1)]
        for _ in range(2):
            angles = np.radians(np.outer(t, combinations @ rate) + combinations @ phase)
            basis = np.column_stack([*powers, np.cos(angles), np.sin(angles)])
            scale = np.linalg.norm(basis, axis=0)
            solution = np.linalg.lstsq(basis/scale, values, rcond=1e-10)[0]/scale
            n = len(combinations)
            cosine, sine = solution[order + 1:order + 1 + n], solution[order + 1 + n:]
            amplitude = np.hypot(cosine, sine)
            keep = amplitude > LUNAR_TERM_FLOOR[name]
            terms = sorted(([a, float(np.degrees(np.arctan2(-s, c)) + combo @ phase) % 360, float(combo @ rate)]
                            for a, s, c, combo, k in zip(amplitude, sine, cosine, combinations, keep) if k), key=lambda row: -row[0])
            combinations = combinations[keep]
        record[name] = {'polynomial': list(solution[:order + 1]), 'cosines': terms}
    check = dates(VALID, HELD_OUT_DATES, True)
    miss = max(math.dist(sc.series_position(record, sc.centuries(jd)), target) for jd, target in zip(check, spherical(check)[0]))
    return record, miss


# --------------------------------------------------------------------------------------------------------------------------- the moons
def unit_vector(ra_deg, dec_deg):
    ra, dec = np.radians(ra_deg), np.radians(dec_deg)
    return np.stack([np.cos(dec)*np.cos(ra), np.cos(dec)*np.sin(ra), np.sin(dec)*np.ones_like(ra)], -1)


def facing_moon(jd, pole_ra, pole_dec, meridian_deg, distance_m):
    """A moon whose prime meridian always faces its planet: it stands opposite to that meridian, seen from the planet."""
    pole = unit_vector(pole_ra, pole_dec)
    node = np.stack([-np.sin(np.radians(pole_ra)), np.cos(np.radians(pole_ra)), np.zeros_like(pole_ra)], -1)
    across = np.cross(pole, node)
    w = np.radians(meridian_deg)[:, None]
    return -distance_m*((np.cos(w)*node + np.sin(w)*across) @ ECLIPTIC_FROM_EQUATOR.T)


def turned(axis, angle_deg):
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]] if axis == 'x' else [[c, -s, 0], [s, c, 0], [0, 0, 1]])


J2000_FROM_B1950 = np.array([[0.9999256791774783, -0.0111815116768724, -0.0048590038154553], [0.0111815116959975, 0.9999374845751042, -0.0000271625775175],
                             [0.0048590037714450, -0.0000271704492210, 0.9999881946023742]])
TRITON_1990 = {'epoch_jd': 2433282.5, 'a_m': 354611.773*KM, 'longitude_deg': (49.85334766, 61.25726751), 'node_deg': (151.7973992, 0.5430763965/365.25),
               'tilt_deg': 157.6852321, 'plane_pole_b1950_deg': (298.3065940, 42.51071244)}


def triton(jd):
    """Jacobson's precessing circle; his eccentricity of 0.0004 is left out."""
    orbit = TRITON_1990
    days = np.asarray(jd) - orbit['epoch_jd']
    node, longitude = (first + rate*days for first, rate in (orbit['node_deg'], orbit['longitude_deg']))
    ra, dec = orbit['plane_pole_b1950_deg']
    frame = ECLIPTIC_FROM_EQUATOR @ J2000_FROM_B1950 @ turned('z', 90 + ra) @ turned('x', 90 - dec)
    from_node = np.radians(longitude + node)
    circle = orbit['a_m']*np.stack([np.cos(from_node), np.sin(from_node), 0*from_node], -1)
    return np.array([frame @ turned('z', o) @ turned('x', orbit['tilt_deg']) @ r for o, r in zip(node, circle)])


def moon_positions(moon, source, index, theory, ini, jd):
    if source == 'JACOBSON_1990':
        return triton(jd)
    if source != 'IAU_WGCCRE':
        point, speed = (ctypes.c_double*3)(), (ctypes.c_double*3)()
        function = getattr(theory, THEORY[source])
        function.argtypes = [ctypes.c_double, ctypes.c_int, ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double)]
        function.restype = None
        out = np.empty((len(jd), 3))
        for i, when in enumerate(jd):
            function(when, index, point, speed)
            out[i] = point[:]
        return out*sc.AU_M
    axis = {k: float(ini[moon][f'rot_pole_{k}']) for k in ('ra', 'de', 'w0', 'w1')}
    days = np.asarray(jd) - sc.JD_J2000
    ra, dec, w = axis['ra'] + 0*days, axis['de'] + 0*days, axis['w0'] + axis['w1']*days
    return facing_moon(jd, ra, dec, w, float(ini[moon]['orbit_SemiMajorAxis'])*KM)


def plane_axes(normal):
    normal = normal/np.linalg.norm(normal)
    x = np.cross([0.0, 0.0, 1.0], normal)
    x = x/np.linalg.norm(x) if np.linalg.norm(x) > 1e-6 else np.array([1.0, 0, 0])
    return np.array([x, np.cross(normal, x), normal])


def precessing_record(x, unit_m):
    still = [0.0, 0.0]
    return {'form': 'ELLIPSE', 'a_m': [x[0]*unit_m], 'mean_longitude_deg': [x[1], x[2], x[3]],
            'eccentricity': {'x': still, 'y': still, 'turning': x[4], 'turn_deg': [x[5], x[6]]},
            'tilt': {'x': still, 'y': still, 'turning': x[7], 'turn_deg': [x[8], x[9]]},
            'plane_axes': plane_axes(np.array([x[10], x[11], x[12]])).tolist()}


def strongest_turn(signal, t, step, reach):
    """Amplitude, phase and rate (deg per century) of the strongest slow rotation in a complex signal."""
    rates = np.arange(-reach, reach, step)
    power = np.array([abs(np.mean(signal*np.exp(-1j*np.radians(rate*t)))) for rate in rates])
    rate = rates[np.argmax(power)]
    level = np.mean(signal*np.exp(-1j*np.radians(rate*t)))
    return abs(level), math.degrees(np.angle(level)), rate


def fit_moon_of(positions, spin_deg_per_day):
    """An ellipse with turning perihelion and node about the best of its candidate planes."""
    jd = dates(VALID, FIT_DATES)
    target = positions(jd)
    t = (jd - sc.JD_J2000)/sc.DAYS_PER_CENTURY
    ahead = positions(jd + 1e-3)
    normals = np.cross(target, ahead)
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    centre = least_squares(lambda n: np.std(normals @ (n/np.linalg.norm(n)))*np.ones(3), normals.mean(0)).x
    unit = np.linalg.norm(target, axis=1).mean()
    solutions = []
    for normal in (normals.mean(0), centre):
        axes = plane_axes(normal)
        local = target @ axes.T
        angle = np.degrees(np.arctan2(local[:, 1], local[:, 0]))
        rate = abs(spin_deg_per_day)*sc.DAYS_PER_CENTURY
        for _ in range(3):
            offset = np.degrees(np.unwrap(np.radians(np.remainder(angle - rate*t + 180, 360) - 180)))
            rate += np.polynomial.polynomial.polyfit(t, offset, 1)[1]
        line = np.polynomial.polynomial.polyfit(t, offset, 2)
        longitude = np.polynomial.polynomial.polyval(t, [line[0], line[1] + rate, line[2]])
        swing = np.radians(offset - np.polynomial.polynomial.polyval(t, line))
        turning = np.exp(1j*np.radians(longitude))
        e, perihelion, perihelion_rate = strongest_turn(1j*swing*np.conj(turning)*-1, t, 100.0, 40000)
        tilt, node, node_rate = strongest_turn(1j*local[:, 2]/np.linalg.norm(local, axis=1)*np.conj(turning)*-1, t, 100.0, 40000)
        start = np.array([1.0, line[0], line[1] + rate, line[2], e, -perihelion, -perihelion_rate, tilt, -node, -node_rate, *axes[2]])
        scale = np.array([1.0, 60, 60, 60, 1, 60, 60, 1, 60, 60, 1, 1, 1])
        solved = least_squares(lambda x: ((vector_positions(precessing_record(x, unit), jd) - target)/unit).ravel(), start, x_scale=scale, max_nfev=80)
        solutions.append((solved.cost, solved.x))
    record = precessing_record(min(solutions, key=lambda s: s[0])[1], unit)
    check = dates(VALID, HELD_OUT_DATES, True)
    return record, largest_miss(record, check, positions(check))[0]


def fit_moon_job(job):
    name, source, index, library, ini, sample_dates = job
    theory = ctypes.CDLL(library)
    positions = lambda jd: moon_positions(name, source, index, theory, ini, jd)
    return *fit_moon_of(positions, float(ini[name]['rot_pole_w1'])), positions(sample_dates)


# -------------------------------------------------------------------------------------------------------------------- the small bodies
PERTURBERS = (1, 2, 3, 4, 5, 6, 7, 8, 9)
_shared = {}


def prepare_perturbers(kernel_path, gm, first, last):
    """Heliocentric perturber paths as splines, dense enough for metres."""
    kernel = Kernel(kernel_path)
    _shared.update(gm=gm, paths={})
    for target in PERTURBERS:
        step = {1: 0.5, 2: 1.0, 3: 1.0, 4: 2.0}.get(target, 8.0)
        jd = np.arange(first - 2*step, last + 3*step, step)
        r, v = kernel.heliocentric(target, jd)
        _shared['paths'][target] = CubicHermiteSpline(jd, r/KM, v/KM*DAY_S)


def acceleration(jd, state):
    r, v = state[:3], state[3:]
    gm, distance = _shared['gm'], math.sqrt(state[0]**2 + state[1]**2 + state[2]**2)
    sun = gm[10]
    total = -sun*r/distance**3
    total = total + sun/(C_KM_S**2*distance**3)*((4*sun/distance - v @ v)*r + 4*(r @ v)*v)
    for target, path in _shared['paths'].items():
        planet = path(jd)
        gap = planet - r
        total = total + gm[target]*(gap/math.sqrt(gap @ gap)**3 - planet/math.sqrt(planet @ planet)**3)
    return np.concatenate([v*DAY_S, total*DAY_S])


def state_from_elements(e, q_au, i, node, argument, since_perihelion_days, gm_sun):
    a = q_au*sc.AU_M/KM/(1 - e)
    n = math.sqrt(gm_sun/a**3)
    anomaly = sc.eccentric_anomaly(math.remainder(n*since_perihelion_days*DAY_S, 2*math.pi), e)
    ci, si, cn, sn, cw, sw = (f(math.radians(x)) for x in (i, node, argument) for f in (math.cos, math.sin))
    toward = np.array([cn*cw - sn*sw*ci, sn*cw + cn*sw*ci, sw*si])
    across = np.array([-cn*sw - sn*cw*ci, -sn*sw + cn*cw*ci, cw*si])
    b, rate = math.sqrt(1 - e*e), n/(1 - e*math.cos(anomaly))
    r = a*((math.cos(anomaly) - e)*toward + b*math.sin(anomaly)*across)
    v = a*rate*(-math.sin(anomaly)*toward + b*math.cos(anomaly)*across)
    return np.concatenate([r, v])


def small_body_path(epoch, start, window):
    """Dense heliocentric path over `window` in metres and m/s, integrated from the epoch of the elements."""
    first, last = window
    legs = []
    for end in (first - 1, last + 1):
        if end != epoch:
            legs.append((min(epoch, end), max(epoch, end), solve_ivp(acceleration, (epoch, end), start, method='DOP853', rtol=1e-11, atol=1e-7, dense_output=True).sol))
    def path(jd):
        out = np.empty((len(jd), 6))
        for low, high, solution in legs:
            inside = (jd >= low) & (jd <= high)
            if inside.any():
                out[inside] = solution(jd[inside]).T
        return out[:, :3]*KM, out[:, 3:]*KM
    return path


def fit_small_body(job):
    name, epoch, elements, checks = job
    gm = _shared['gm']
    path = small_body_path(epoch, state_from_elements(*elements, gm[10]), tuple(sc.jd_tdb(d) for d in VALID))
    chosen = None
    for window in (VALID, *NARROWER_WINDOWS):
        fit, check = dates(window, FIT_DATES), dates(window, HELD_OUT_DATES, True)
        record = fit_drifting_ellipse(fit, *path(fit), gm[10])
        miss, share = largest_miss(record, check, path(check)[0])
        chosen = (window, record, miss, share)
        if share <= SMALL_BODY_ERROR_LIMIT:
            break
    samples = np.linspace(*(sc.jd_tdb(d) for d in chosen[0]), 5)
    independent = None
    if checks:
        when = dates(chosen[0], 400, True)
        other = (ECLIPTIC_FROM_EQUATOR @ sum(s.compute(when)[None][0] for s in [checks_segment(checks, when)])).T*KM
        independent = np.linalg.norm(path(when)[0] - other, axis=1).max()
    return name, chosen, [(jd, r) for jd, r in zip(samples, path(samples)[0])], independent


def checks_segment(job, when):
    path, target = job
    return next(s for s in SPK.open(path).segments if s.target == target and s.start_jd <= when[0] and s.end_jd >= when[-1])


def small_body_rows(paths):
    asteroids, comets = (json.loads(paths[k].read_text()) for k in ('asteroids', 'comets'))
    rows = [dict(zip(asteroids['fields'], row)) for row in asteroids['data']]
    named = {}
    for row in rows:
        named[row['full_name'].split('(')[0].strip()] = row
    comet_rows = {row[0].strip(): dict(zip(comets['fields'], row)) for row in comets['data']}
    return rows, named, comet_rows


# ------------------------------------------------------------------------------------------------------------------------ populations
def sample_population(name, title, rows, chosen, gm, note):
    kept = [r for r in rows if chosen(r)]
    table = lambda key: [round(float(x), 5) for x in np.quantile([float(r[key]) for r in kept], np.linspace(0, 1, 17))]
    return {'id': name, 'name': title, 'form': 'ORBITS', 'evidence': 'SAMPLE_STATISTICS', 'sources': ['JPL_SBDB'], 'seed': SEED, 'known_orbits_used': len(kept),
            'valid': list(VALID), 'valid_jd_tdb': [sc.jd_tdb(d) for d in VALID], 'gm_sun_m3_s2': gm[10]*KM**3,
            'a_au': table('a'), 'eccentricity': table('e'), 'inclination_deg': table('i'), 'note': note}


def populations(rows, gm):
    belt = {'IMB', 'MBA', 'OMB'}
    kuiper = lambda r: r['class'] == 'TNO' and float(r['q']) >= 30
    return [
        sample_population('MAIN_BELT', 'Main asteroid belt', rows, lambda r: r['class'] in belt and float(r['a']) < 3.6, gm,
                          'The database extract holds the larger known asteroids. Distance, eccentricity and tilt are drawn separately, so families are not reproduced.'),
        sample_population('KUIPER_BELT', 'Kuiper belt', rows, lambda r: kuiper(r) and float(r['a']) <= 50, gm,
                          'Known objects that stay beyond 30 AU, with orbits up to 50 AU. Locked rhythms with Neptune are not reproduced.'),
        sample_population('SCATTERED_DISC', 'Scattered disc', rows, lambda r: kuiper(r) and 50 < float(r['a']) <= 500, gm,
                          'Known objects on long orbits that come no closer than 30 AU. The far part is mostly undiscovered.'),
        {'id': 'OORT_CLOUD', 'name': 'Oort Cloud', 'form': 'SHELL', 'evidence': 'INFERRED', 'sources': ['DQT_1987', 'NASA_OORT_CLOUD'], 'seed': SEED,
         'distance_au': [3000.0, 50000.0], 'density_exponent': 3.5, 'inner_edge_estimates_au': [2000.0, 5000.0], 'outer_edge_estimates_au': [10000.0, 100000.0],
         'estimated_members': 'hundreds of billions to trillions',
         'note': 'Never observed directly: inferred from long-period comets. Drawn as a sphere at rest, because one orbit takes far longer than the catalogue covers.'}]


# --------------------------------------------------------------------------------------------------------------------------- assembly
def rounded(value, digits=12):
    if isinstance(value, dict):
        return {k: rounded(v, digits) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [rounded(v, digits) for v in value]
    if isinstance(value, (float, np.floating)):
        return float(f'{float(value):.{digits}g}')
    return value


def round_up(value):
    value = max(value, SMALLEST_CLAIMED_ERROR_M)
    step = 10**(math.floor(math.log10(value)) - 1)
    return float(f'{math.ceil(value/step)*step:.3g}')


def spin_axis(section):
    keys = ('rot_pole_ra', 'rot_pole_ra1', 'rot_pole_de', 'rot_pole_de1', 'rot_pole_w0', 'rot_pole_w1')
    ra, ra1, dec, dec1, w0, w1 = (float(section.get(k, 0)) for k in keys)
    return {'pole_ra_deg': [ra, ra1], 'pole_dec_deg': [dec, dec1], 'meridian_deg': [w0, w1], 'reference': 'mean spin axis; small periodic terms are left out'}


def body(name, title, kind, centre, radius_km, evidence, sources, window=VALID, **more):
    return {'id': name, 'name': title, 'kind': kind, 'centre': centre, 'radius_m': None if radius_km is None else round(radius_km*KM, 1),
            'evidence': evidence, 'sources': sources, 'valid': list(window), 'valid_jd_tdb': [sc.jd_tdb(d) for d in window], **more}


def build(cache):
    paths = unpack(cache)
    ini, gm, kernel = ini_sections(paths['ini']), kernel_mass_parameters(paths['de440']), Kernel(paths['de440'])
    navigator = {b['id']: b for b in tomllib.loads((sc.ROOT/'data/space_navigator.toml').read_text())['body']}
    radius = lambda name: navigator[name].get('radius_km') or navigator[name]['diameter_km']/2
    bodies, states = [], []
    def remember(name, jd, r):
        states.append({'body': name, 'jd_tdb': float(jd), 'position_m': [round(float(x), 1) for x in r]})
    sample_dates = np.linspace(*(sc.jd_tdb(d) for d in VALID), 5)
    sheet = ['JPL_DE440', 'NASA_FACT_SHEETS', 'IAU_WGCCRE']

    bodies.append(body('SUN', 'Sun', 'star', None, radius('SUN'), 'EPHEMERIS', sheet, max_error_m=0.0, spin=spin_axis(ini['SUN'])))
    for name, title, target in PLANETS:
        record, miss = fit_planet(kernel, gm, target)
        print(f'{name:10s} {miss/KM:12.0f} km', flush=True)
        bodies.append(body(name, title, 'planet', 'SUN', radius(name), 'EPHEMERIS', sheet, orbit=record, max_error_m=round_up(miss), spin=spin_axis(ini[name])))
        for jd, r in zip(sample_dates, kernel.heliocentric(target, sample_dates)[0]):
            remember(name, jd, r)
    for name, title, target in (('EARTH_MOON_BARYCENTRE', 'Earth-Moon centre of mass', 3), ('PLUTO_BARYCENTRE', 'Pluto-Charon centre of mass', 9)):
        record, miss = fit_planet(kernel, gm, target)
        print(f'{name:10s} {miss/KM:12.0f} km', flush=True)
        bodies.append(body(name, title, 'barycentre', 'SUN', None, 'EPHEMERIS', ['JPL_DE440'], orbit=record, max_error_m=round_up(miss)))
        for jd, r in zip(sample_dates, kernel.heliocentric(target, sample_dates)[0]):
            remember(name, jd, r)
    record, miss = fit_moon(kernel)
    print(f'MOON       {miss/KM:12.0f} km, {sum(len(record[k]["cosines"]) for k in LUNAR_TERM_FLOOR)} terms', flush=True)
    share = gm[301]/gm[3]
    bodies.append(body('EARTH', 'Earth', 'planet', 'EARTH_MOON_BARYCENTRE', radius('EARTH'), 'EPHEMERIS', sheet, reflex={'of': 'MOON', 'mass_share': share},
                       max_error_m=round_up(miss*share), spin=spin_axis(ini['EARTH'])))
    bodies.append(body('MOON', 'Moon', 'moon', 'EARTH', float(ini['MOON']['radius']), 'EPHEMERIS', ['JPL_DE440', 'IAU_WGCCRE'], orbit=record,
                       max_error_m=round_up(miss), spin=spin_axis(ini['MOON'])))
    for jd in sample_dates:
        remember('MOON', jd, ((kernel.path(301, np.array([jd]), 3)[0] - kernel.path(399, np.array([jd]), 3)[0])*KM)[0])
        remember('EARTH', jd, (kernel.path(399, np.array([jd]), 3)[0]*KM)[0])
    pluto = ini['PLUTO']
    charon_share = 1 - float(pluto['mass_kg'])*GRAVITATIONAL_CONSTANT/(gm[9]*KM**3)
    with Pool() as pool:
        moons = pool.map(fit_moon_job, [(name, source, index, str(paths['theory']), ini, sample_dates) for name, _, source, index in MOONS], chunksize=1)
    for (name, planet, source, _), (record, miss, reference) in zip(MOONS, moons):
        miss = max(miss, DISAGREEMENT_WITH_A_SECOND_SOURCE_M.get(name, 0))
        print(f'{name:10s} {miss/KM:12.0f} km  {miss/record["a_m"][0]*100:.2f} % of its orbit', flush=True)
        if name == 'CHARON':
            bodies.append(body('PLUTO', 'Pluto', 'dwarf planet', 'PLUTO_BARYCENTRE', float(pluto['radius']), 'EPHEMERIS', ['JPL_DE440', 'IAU_WGCCRE'],
                               reflex={'of': 'CHARON', 'mass_share': charon_share}, max_error_m=round_up(miss*charon_share), spin=spin_axis(pluto)))
        bodies.append(body(name, ini[name]['name'], 'moon', planet, float(ini[name]['radius']), 'EPHEMERIS', [source] if source == 'IAU_WGCCRE' else [source, 'IAU_WGCCRE'],
                           orbit=record, max_error_m=round_up(miss), spin=None if name == 'TRITON' else spin_axis(ini[name])))
        for jd, r in zip(sample_dates, reference):
            remember(name, jd, r)

    rows, named, comet_rows = small_body_rows(paths)
    first, last = (sc.jd_tdb(d) for d in VALID)
    jobs, facts = [], {}
    for label in [*ASTEROIDS, *KUIPER]:
        row = named[label]
        e, a, epoch = float(row['e']), float(row['a']), int(row['epoch_mjd']) + 2400000.5
        mean_motion_deg = math.degrees(math.sqrt(gm[10]/(a*sc.AU_M/KM)**3))*DAY_S
        since = math.remainder(float(row['ma']), 360.0)/mean_motion_deg
        elements = (e, a*(1 - e), float(row['i']), float(row['om']), float(row['w']), since)
        jobs.append((label, epoch, elements, (str(paths['sb441']), SB441_IDS[label]) if label in SB441_IDS else None))
        facts[label] = (row, epoch)
    for label in COMETS:
        row = comet_rows[label]
        epoch = int(row['epoch.mjd']) + 2400000.5
        jobs.append((label, epoch, (float(row['e']), float(row['q']), float(row['i']), float(row['om']), float(row['w']), epoch - float(row['tp'])), None))
        facts[label] = (row, epoch)
    prepare_perturbers(paths['de440'], gm, min(first, *(j[1] for j in jobs)) - 2, last + 2)
    with Pool() as pool:
        fitted = pool.map(fit_small_body, jobs, chunksize=1)
    for label, (window, record, miss, worst), samples, independent in fitted:
        row, epoch = facts[label]
        number, _, short = label.partition(' ')
        title = COMETS.get(label, short)
        name = re.sub(r'[^A-Z0-9]+', '_', title.upper()).strip('_')
        kind = 'comet' if label in COMETS else 'dwarf planet' if title in ('Ceres', 'Haumea', 'Makemake', 'Eris') else 'Kuiper object' if label in KUIPER else 'asteroid'
        print(f'{name:24s} {window[0][:4]}-{window[1][:4]} {miss/KM:12.0f} km  {worst*100:.3f} % of distance' + (f'  vs SB441 {independent/KM:.0f} km' if independent else ''), flush=True)
        if worst > SMALL_BODY_ERROR_LIMIT:
            raise SystemExit(f'{name}: {worst:.3f} of its distance is over the limit in every window')
        error = miss + (independent or 0.0)
        bodies.append(body(name, title, kind, 'SUN', float(row['diameter'])/2 if row['diameter'] else None, 'INTEGRATED', ['JPL_SBDB', 'JPL_DE440'] + (['JPL_SB441'] if independent else []),
                           window, designation=label, orbit_solution=row['orbit_id'], orbit_epoch_jd_tdb=epoch, orbit=record, max_error_m=round_up(error)))
        for jd, r in samples:
            remember(name, jd, r)
    data = {
        'schema': sc.SCHEMA, 'version': sc.VERSION, 'issue': '#192, program #182',
        'status': 'REFERENCE astronomy, not IGNITION canon: no story date, ship position or route is stated or implied',
        'frame': {'id': 'heliocentric ecliptic J2000', 'x': 'mean equinox of J2000', 'z': 'north ecliptic pole of J2000', 'obliquity_arcsec': 84381.448},
        'time': {'scale': 'TDB', 'epoch_jd': sc.JD_J2000, 't': '(JD - epoch) / 36525, Julian centuries'},
        'units': {'position': 'm', 'angle': 'deg', 'rate': 'per Julian century', 'spin': 'pole deg and deg per century; meridian deg and deg per day', 'spin_frame': 'equator J2000 (ICRF)'},
        'accuracy': 'max_error_m is the largest distance from the reference over the validity dates, about the body\'s own centre; for Triton and Charon, the '
                    'larger disagreement with a second published orbit. A heliocentric error adds those of every centre on the way. It leaves out the uncertainty of the source orbit itself, '
                    'and for comets the push of their own gas jets, which can shift a return to the Sun by hours to days.',
        'evidence_classes': EVIDENCE, 'sources': SOURCES, 'inputs_sha256': {FILES[k][0]: v for k, v in SHA256.items()},
        'gm_sun_m3_s2': gm[10]*KM**3, 'bodies': bodies, 'populations': populations(rows, gm)}
    return rounded(data, 13), states


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--cache', type=Path, default=Path.home()/'.cache/wayfarer/solar')
    options = parser.parse_args()
    options.cache.mkdir(parents=True, exist_ok=True)
    data, states = build(options.cache)
    sc.CATALOGUE.parent.mkdir(parents=True, exist_ok=True)
    head = json.dumps({k: v for k, v in data.items() if k not in ('bodies', 'populations')}, indent=1)[:-2]
    lines = lambda items: ',\n'.join('  ' + json.dumps(item, separators=(',', ':')) for item in items)
    sc.CATALOGUE.write_text(f'{head},\n "bodies": [\n{lines(data["bodies"])}\n ],\n "populations": [\n{lines(data["populations"])}\n ]\n}}\n')
    sc.REFERENCE_STATES.write_text('{"about": "positions about each body\'s centre from the sources themselves, ecliptic J2000 metres; written by tools/solar_catalogue_build.py",\n'
                                   ' "states": [\n' + lines(states) + '\n ]}\n')
    return sc.main(['check'])


if __name__ == '__main__':
    sys.exit(main())
