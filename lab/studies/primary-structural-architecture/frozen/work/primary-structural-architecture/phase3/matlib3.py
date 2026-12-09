"""PSA Phase III material additions. Materials stay PSA's responsibility (owner 2026-12-02); an entry first proposed elsewhere is
adopted here with its origin, so a WSI snapshot that names it can be analysed without running WSI code.

ALLI2195: Al-Li 2195-T8 / 2099-T83 class, proposed by WSI (WSI-D2, wsi/matlib.py at e7871cd), values reviewed and adopted unchanged by
PSA: MMPDS-class order B-basis room-temperature properties (LIT); PROTOTYPE for a lunar-made product form.
"""
import model as mdl

ALLI = {'id': 'ALLI2195', 'name': 'Al-Li 2195-T8 / 2099-T83 class (frames, deck, collar), Track R', 'track': 'R', 'E': [74.0, 76.0, 78.0],
        'G': 28.5, 'rho': 2710, 'alpha': 22.1, 'Fty': [470, 500, 530], 'Ftu': [520, 550, 580], 'Fcy': [470, 500, 530], 'T_max_K': 420,
        'k_T_350K': 0.93, 'min_gauge_mm': 2.0, 'class': 'LIT',
        'source': 'MMPDS-class order for 2195-T8 plate / 2099-T83 extrusion (B-basis, room temperature); proposed by WSI (wsi/matlib.py e7871cd), '
                  'adopted by PSA; PROTOTYPE for a lunar-made product form',
        'uncertainty': 'MEDIUM: short-transverse toughness and anisotropy of thick Al-Li plate; lunar Li supply. Fatigue ~120 MPa at 1e7 (LIT).'}


def register():
    mdl.MATS.setdefault('ALLI2195', ALLI)
    return mdl.MATS


register()
