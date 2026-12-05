#!/usr/bin/env python3
"""Post-convergence check: what the burn sees of the rest of the ship (HOT blades, casing) with the converged layout. The convergence
ray cast covers the drive only; this adds the 2,400 K blades (planes through the axis) and the casing. Track R geometry, ESTIMATE deposit.

    python3 lab/studies/fiji-drive-architecture/phase2/blade_check.py   # -> results/blade_exposure.json
"""
import json
from pathlib import Path

import numpy as np

import fda2 as F

HERE = Path(__file__).resolve().parent


def main(n=200_000, seed=3):
    lj = json.loads((HERE/'results/layout.json').read_text()); dj = json.loads((HERE/'results/fda2.json').read_text())
    L = lj['layout']; comps = lj['components']; R = lj['wsi_radiators']; hot = lj['hot']
    for c in comps:
        if c['id'] == 'SHIELD':
            c['r'] = [0.0, lj['drive_masses']['shield_radius_m']]      # the sized shield (the convergence used a 30 m catcher disc)
    x0 = R['hot_x'][0]; x1 = x0+hot['hot_length_m']
    blades = [dict(id=f'HOT-BLADE-{k}', group='HOT blades', kind='vane', az=az, r=[R['r_root'], hot['r_outer_m']], x=[x0, x1], t=0.4, tier='HOT')
              for k, az in enumerate(R['blades'])]
    casing = dict(id='CASING', group='casing', kind='cyl', r=6.5, x=[-135.25, lj['mass_properties']['ship_x'][1]], tier='-')
    allc = comps+blades+[casing]
    rng = np.random.default_rng(seed); a = L['plasma_radius_m']; px = L['plasma_x']
    rr = a*np.sqrt(rng.random(n)); th = rng.random(n)*2*np.pi
    O = np.stack([px[0]+(px[1]-px[0])*rng.random(n), rr*np.cos(th), rr*np.sin(th)], 1)
    u = rng.normal(size=(n, 3)); u /= np.linalg.norm(u, axis=1)[:, None]
    S = F._hits(O, u, allc); j = np.argmin(S, axis=1); ok = np.isfinite(S[np.arange(n), j])
    grp = np.array([allc[k]['group'] for k in j])
    share = {g: float(np.mean(ok & (grp == g))) for g in ('HOT blades', 'casing', 'forward shadow shield')}
    split = dj['reference']['radiation']['split']; fus = dj['reference']['ship']['fusion_TW']*1e12
    dep = 0.9                                   # ESTIMATE: C/C-W blade faces keep ~90 % of the photon energy that reaches them
    blade_abs = (split['bremsstrahlung']+split['synchrotron'])*share['HOT blades']*dep+split['neutron']*share['HOT blades']*0.3
    out = dict(evidence='THEORY (straight-line transport) + PROTOTYPE geometry + ESTIMATE deposit', rays=n, first_hit_share=share,
               blade_absorbed_share_of_fusion=blade_abs, blade_absorbed_W=blade_abs*fus, hot_design_W=hot['design_W'],
               ft12_solid_angle_budget=5e-4, ft12_omega_x_deposit_budget=1.9e-4,
               blade_omega_x_deposit=share['HOT blades']*dep, extra_shadow_needed=share['HOT blades']*dep/1.9e-4,
               note='The blades are planes through the axis, so only rays from the plasma\'s off-axis volume reach them, at grazing incidence, '
                    'through the open sky between the shield rim and the lattice. The heat lands on the radiating face itself (no transport), but '
                    'as drawn it is about 2.5 times the whole FT-12 budget and more than the HOT design load: FT-12 sub-requirement for the blades (collar or shadow geometry), '
                    'Track R problem RP-BLADE.')
    (HERE/'results/blade_exposure.json').write_text(json.dumps(out, indent=1)+'\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
