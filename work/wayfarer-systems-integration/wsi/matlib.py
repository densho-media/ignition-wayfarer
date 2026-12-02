"""WSI-D2 structural material set (owner 2026-12-02): high-modulus CFRP primary longerons (PSA CFRPHM, Track R), aluminium-lithium
frames, diagonals, module frames, thrust deck and bypass collar, titanium pickups, thrust ring, transitions and explicit joints.

The Al-Li entry is registered here (WSI-owned) into the PSA material table at run time; PSA files are not edited. Values are
MMPDS-class order for 2195-T8 / 2099-T83 product forms with a B-basis knockdown (LIT, PROTOTYPE): they are MATERIAL properties.
Laminate (CFRPHM: 70 % 0 deg tube, hoop ~0.15 axial, compression 450 MPa with notch knockdown) and assembled properties (explicit Ti
joints, joint factor in an.joints, effective length K) stay separate in the PSA model.
"""
import model as mdl

ALLI = dict(id='ALLI2195', name='Al-Li 2195-T8 / 2099-T83 class (frames, deck, collar), Track R', track='R', E=[74.0, 76.0, 78.0], G=28.5, rho=2710,
            alpha=22.1, Fty=[470, 500, 530], Ftu=[520, 550, 580], Fcy=[470, 500, 530], T_max_K=420, k_T_350K=0.93, min_gauge_mm=2.0, class_='LIT',
            source='MMPDS-class order for 2195-T8 plate / 2099-T83 extrusion (B-basis, room temperature); PROTOTYPE for a lunar-made product form',
            uncertainty='MEDIUM: short-transverse toughness and anisotropy of thick Al-Li plate; lunar Li supply; stress-corrosion is not an issue in vacuum. '
                        'Fatigue ~120 MPa at 1e7 (LIT).')
ALLI['class'] = ALLI.pop('class_')
MATS = {'rail': 'CFRPHM', 'frame': 'ALLI2195', 'modframe': 'ALLI2195', 'diag': 'ALLI2195', 'deck': 'ALLI2195', 'collar': 'ALLI2195',
        'ring': 'TI64', 'pickup': 'TI64', 'trans': 'TI64'}
QUAL = dict(CFRPHM='cyanate-ester matrix: T_max 400 K (structure inside the casing at 250-330 K); radiation: matrix dose limit ~1e7-1e8 Gy class for cyanate '
                   'esters (LIT order), the cage sits behind the drive shadow shield; moisture-free vacuum; impact and compression after impact are the weak points '
                   '(knockdown in Fc 450 MPa)',
            ALLI2195='T_max 420 K; no radiation-sensitive phase at the dose of the cage; cryogenic toughness improves (deck near the farm skirts)',
            TI64='T_max ~600 K at the pickups; hot side of the thrust ring needs the drive shield; fatigue of DED parts needs HIP (PROTOTYPE)')


def register():
    mdl.MATS.setdefault('ALLI2195', ALLI)
    return mdl.MATS
