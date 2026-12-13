"""#74 step 4: bounded supporting thermal assessment of H2 (the #57 LOW-tab move over the farm). ESTIMATE, not a WSI thermal check.

The #57 HD candidate moves the six LOW radiator tabs (430 m2 of face, 320 K) from over the habitat rings to x 76.60-89.65 over the farm's
aft end, 0.39-0.70 m from the farm deck and 0.23 m from the cryogenic He-3 vessel O7 at the tab's forward end
(lab/variants/habitat-crown-bracing/results/clearances.json). Two first-order effects, both bounded with stated ranges:

  A  heat leak into the cold vessel: the MLI flux in data/wayfarer_3d.toml (0.24 W/m2) is quoted for a ~150 K shield-shadow environment;
     a 320 K panel in view raises the radiative driving term by (320/150)^4 on the patch that sees it. Every extra watt at the 20 K shield
     costs 60 W of cryocooler input, which the LOW loop must reject.
  B  lost rejection: tab face that views the deck or a vessel instead of space radiates to a ~150 K surface, not to 4 K.

The LOW loop's one-loop-lost margin is 0 W (WSI-D8/O6), so the question the bound answers is the sign, not the size: any positive A or B
is a deficit that needs area, a view correction or a cryo-shield change, none of which this structural study may make.

    python3 lab/studies/crown-structural-reverification/scripts/thermal_gate.py     # results/thermal_gate.json
"""
import json
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
SIG = 5.670374419e-8


def main():
    t = tomllib.loads((ROOT / 'data/wayfarer_3d.toml').read_text())
    fl = None
    for sec in t.values():
        if isinstance(sec, dict):
            for v in sec.values():
                if isinstance(v, dict) and 'mli' in v and 'cooling' in v:
                    fl = v
    assert fl, 'fuel_loads block not found'
    mli = fl['mli']['heat_flux_W_m2']; ws = fl['cooling']['shield_W_per_W']
    low = next(z for z in t['radiators']['zones']['sections'] if z['id'] == 'LOW')
    T_tab, T_env, eps = 320.0, 150.0, 0.90
    face = 430.0
    out = dict(issue=74, cls='ESTIMATE', inputs=dict(mli_flux_W_m2=mli, shield_W_per_W=ws, T_tab_K=T_tab, T_environment_K=T_env, emissivity=eps,
                                                         tab_face_m2=face, low_zone=low), cases={})
    for tag, seen_m2, F, frac in (('low', 10.0, 0.2, 0.05), ('mid', 25.0, 0.4, 0.10), ('high', 50.0, 0.6, 0.20)):
        leak = seen_m2 * F * mli * ((T_tab / T_env) ** 4 - 1.0)              # extra W at the 20 K shield
        cryo_input = leak * ws                                                 # W of cryocooler input, rejected by LOW
        lost = frac * face * eps * SIG * (T_tab ** 4 - T_env ** 4)             # W of LOW rejection lost to the deck / vessel view
        out['cases'][tag] = dict(vessel_patch_m2=seen_m2, view_factor=F, blocked_face_fraction=frac, shield_leak_W=leak,
                                 cryo_input_W=cryo_input, rejection_lost_W=lost, low_deficit_W=cryo_input + lost)
    out['reading'] = ('Every case is a positive LOW deficit against a 0 W one-loop-lost margin: the tab move cannot be accepted on '
                      'structure grounds alone. Gate: a WSI thermal check (view factors of the moved tabs to deck 15 and vessel O7, the '
                      'O7 shield heat leak with its actual MLI and intercepts, the one-loop-lost case) before the tabs move; the leg reroute '
                      'does not depend on it.')
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'thermal_gate.json').write_text(json.dumps(out, indent=1))
    for k, v in out['cases'].items():
        print(k, {a: round(b, 2) for a, b in v.items()})


if __name__ == '__main__':
    main()
