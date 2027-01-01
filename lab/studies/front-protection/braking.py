"""What protects the back of the Bow Shield's rim and the parked EYE turrets while the ship brakes tail first (issue 86).

    python3 lab/studies/front-protection/braking.py        writes results/braking.json and BRAKING.md

Same dust, damage rules and reference leg as study.py. The Stern Shield shadows everything inside r 37.6 m; this study counts the band outside it.
"""
import json
import math
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'lab' / 'studies' / 'dust-protection-system'))
import architecture as A  # noqa: E402

P = A.P
SHIP = tomllib.loads((ROOT / 'data' / 'wayfarer_3d.toml').read_text())
COVER = SHIP['reconciled']['rim_cover']
GUARD = SHIP['reconciled']['turret_guard']
TURRET = SHIP['reconciled']['turrets']
CASES = {'thin': 'LOW', 'expected': 'NOMINAL', 'worst': 'HIGH', 'expected, out of the dust plane': 'NOMINAL_HILAT'}

SHIELD_RADIUS_M = 45.0
STERN_SHIELD_EDGE_M = 37.6
RIM_SKIN_AFT_X_M = 174.8938
RIM_AFT_X_M = 171.3938
OLD_RING_X_M = 155.0
THIN_WALL_M = 0.005
EDGE_FRAME_KG_M = 0.45
STERN_SHEET_KG_M2 = 0.3538
PANEL_EDGE_M_PER_M2 = 1.0
OLD_RING_M2 = 2061.0
OLD_RING_STRUTS_AND_HOOPS_T = 24 * (29.66 + 11.69 + 12.95 + 14.21) / 1e3
CFRP_TUBE_KG_M = 1600 * 2 * math.pi * 0.08 * 0.0015
STEPS = 16


def segments():
    legs = {x['id']: x for x in A.R.SCENARIOS}
    return A.segments(A.R.ship(), legs['ref'])


def facing_aft(area_m2):
    return dict(name='facing aft', area_m2=area_m2, leads='ENGINE_FIRST', theta_max_deg={}, broadside=False)


def annulus(r0, r1):
    return math.pi * (r1 * r1 - r0 * r0)


def dome_x_m(radius_m, dome_radius_m, rim_radius_m, rim_x_m):
    return rim_x_m + math.sqrt(dome_radius_m ** 2 - radius_m ** 2) - math.sqrt(dome_radius_m ** 2 - rim_radius_m ** 2)


def skin_aft_x_m(radius_m):
    depth_m = SHIP['forward_shield']['dome']['crown_depth_m']
    return dome_x_m(radius_m, (SHIELD_RADIUS_M ** 2 + depth_m ** 2) / (2 * depth_m), SHIELD_RADIUS_M, RIM_SKIN_AFT_X_M)


def through_sheet(segs, sheet_x_m, case, skin_x_m=skin_aft_x_m):
    """Grains that pass a thin sheet at sheet_x_m and still harm the skin ahead of it, summed over the band the Stern Shield leaves open."""
    total = 0.0; width = (SHIELD_RADIUS_M - STERN_SHIELD_EDGE_M) / STEPS
    for k in range(STEPS):
        r0 = STERN_SHIELD_EDGE_M + k * width
        gap_m = skin_x_m(r0 + width / 2) - sheet_x_m
        total += P.events(facing_aft(annulus(r0, r0 + width)), segs, P.bumper_defeat_energy(gap_m, case), case)
    return total


def turret_area_m2():
    """Aft-facing outline of the four arm, hinge and pylon sleeves; the closed lid covers each head."""
    radius = max(TURRET['arm_radius_m'], TURRET['pylon_radius_m']) + GUARD['sleeve_gap_m']
    length = TURRET['arm_len_m'] - TURRET['head_radius_m']
    return 4 * (2 * radius * length + math.pi * radius ** 2 / 2)


def lid_area_m2():
    return 4 * math.pi * (1.02 * TURRET['head_radius_m']) ** 2


def cover_mass_t():
    area = annulus(COVER['bands_m'][0], COVER['bands_m'][-1]); perimeter = PANEL_EDGE_M_PER_M2 * area
    frame_m = sum(2 * math.pi * h['r_m'] for h in COVER['hoops']) + 12 * (COVER['bands_m'][-1] - COVER['bands_m'][0]) + 12 * (4.3 + 2.2)
    return (area * STERN_SHEET_KG_M2 + perimeter * EDGE_FRAME_KG_M + frame_m * CFRP_TUBE_KG_M) / 1e3


def run():
    segs = segments(); band = annulus(STERN_SHIELD_EDGE_M, SHIELD_RADIUS_M)
    cover_x = RIM_AFT_X_M - COVER['aft_of_rim_m']; opening = COVER['beam_openings']
    openings_m2 = len(opening['azimuths_deg']) * math.pi * opening['radius_m'] ** 2
    layouts = {
        'nothing': lambda c: P.events(facing_aft(band), segs, P.perforation_energy(THIN_WALL_M, P.K_CRATER[c]), c),
        'cover_on_the_old_flat_shield': lambda c: through_sheet(segs, cover_x, c, lambda r: RIM_SKIN_AFT_X_M + (SHIELD_RADIUS_M - r) * math.tan(math.radians(3.0 / 37.6 * 45))),
        'rim_back_cover': lambda c: through_sheet(segs, cover_x, c),
        'old_ring': lambda c: through_sheet(segs, OLD_RING_X_M, c),
        'stern_shield_to_45_m': lambda c: through_sheet(segs, SHIP['reconciled']['stern_shield']['apex_x_m'], c),
        'beam_openings_left_bare': lambda c: P.events(facing_aft(openings_m2), segs, P.perforation_energy(THIN_WALL_M, P.K_CRATER[c]), c),
        'turret_sleeves': lambda c: P.events(facing_aft(turret_area_m2()), segs, P.perforation_energy(GUARD['plate_thickness_m'], P.K_CRATER[c]), c),
        'turret_lids': lambda c: P.events(facing_aft(lid_area_m2()), segs, P.perforation_energy(TURRET['lid_thickness_m'], P.K_CRATER[c]), c),
        'turret_windows_open': lambda c: P.events(facing_aft(math.pi * TURRET['aperture_m'] ** 2), segs, P.perforation_energy(THIN_WALL_M, P.K_CRATER[c]), c),
    }
    counts = {name: {label: count(case) for label, case in CASES.items()} for name, count in layouts.items()}
    armour = P.armour_thickness(facing_aft(band), segs, 'NOMINAL')
    stern = P.TARGET - counts['old_ring']['expected'] + counts['rim_back_cover']['expected'] + counts['turret_sleeves']['expected'] + counts['turret_lids']['expected']
    return dict(band_m2=band, cover_x_m=cover_x, gap_m=[skin_aft_x_m(r) - cover_x for r in (SHIELD_RADIUS_M, STERN_SHIELD_EDGE_M)], counts=counts,
                cover_mass_t=cover_mass_t(), turret_sleeve_mass_t=math.pi / 2 * turret_area_m2() * 2 * GUARD['plate_thickness_m'] * P.RHO_BUMPER / 1e3,
                solid_armour=dict(thickness_m=armour['t_m'], mass_t=armour['mass_t']), old_ring_mass_t=OLD_RING_M2 * (STERN_SHEET_KG_M2 + PANEL_EDGE_M_PER_M2 * EDGE_FRAME_KG_M) / 1e3 + OLD_RING_STRUTS_AND_HOOPS_T,
                whole_stern_expected=stern, rule_per_region=P.TARGET)


NAMES = {'nothing': 'Nothing', 'cover_on_the_old_flat_shield': 'Rim Back Cover on the earlier shallow shield', 'rim_back_cover': '**Rim Back Cover (chosen)**',
         'old_ring': 'The removed ring at x 155 m', 'stern_shield_to_45_m': 'Stern Shield widened to 45 m', 'beam_openings_left_bare': 'Three beam openings, if left bare',
         'turret_sleeves': 'Turret Guards (arm, hinge, pylon)', 'turret_lids': 'Closed turret lids', 'turret_windows_open': 'Four open turret windows, if they watch while braking'}


def table(result):
    rows = ['| Aft-facing part | ' + ' | '.join(CASES) + ' |', '| --- |' + ' ---: |' * len(CASES)]
    return '\n'.join(rows + [f'| {NAMES[k]} | ' + ' | '.join(f'{v:.2g}' if v < 100 else f'{v:,.0f}' for v in row.values()) + ' |' for k, row in result['counts'].items()]) + '\n'


if __name__ == '__main__':
    result = run()
    (HERE / 'results' / 'braking.json').write_text(json.dumps(result, indent=1) + '\n')
    (HERE / 'BRAKING.md').write_text('# Harmful grains per one-way leg while braking tail first\n\n' + table(result))
    print(table(result)); print({k: v for k, v in result.items() if k != 'counts'})
