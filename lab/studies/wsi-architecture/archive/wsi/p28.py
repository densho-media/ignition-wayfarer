"""WSI-P28 (owner release gate 2026-12-04 section 4): geometric accommodation of the stationary end-wall collar in both transfer drums.

The hub service trays (data/architecture/hub_services.toml) run on the spine surface through both human-entry vestibules. The vestibule end
walls and guard rings turn with the drum when it synchronizes with its ring, so the tray sleeves cannot sit in them. The accommodation: a
STATIONARY collar on the spine, r 0.975-1.07, over the whole vestibule span (secondary seal plane to secondary seal plane), carries the tray
sleeves in its end flanges and covers the trays on the chamber floor; the ROTATING drum (end walls, guard rings, chamber shell) starts at
the collar's outer radius, where its primary and secondary rotary seals run on the collar.

This script checks that envelope against the production geometry: tray containment, rotary seal stations, the spine crew port through the
collar, the trays' port detours, the suited passage, the drum running gap and the axial thermal travel. STUDY / PROTOTYPE; it draws nothing.

    python3 work/wayfarer-systems-integration/wsi/p28.py      # -> results/wsi11/p28.json
"""
import json
import math
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'src/wayfarer')]
import spec                     # noqa: E402
import crew_transfer            # noqa: E402
import rotor_interface          # noqa: E402

OUT = ROOT/'work/wayfarer-systems-integration/results/wsi11'
COLLAR_R = (0.975, 1.07)
ALPHA = 23e-6                   # Al-Li spine
DT_HUB = 52.0                   # K, spine thermal band (278-330 K)


def main():
    s = spec.load()[0]; h = s['human_entry']; ct = s['crew_transfer']
    hs = tomllib.loads((ROOT/'data/architecture/hub_services.toml').read_text())
    tray_r = hs['tray_section']['r']; tray_x = hs['tray_section']['x']; trays = hs['tray']
    suited = h['mannequin']['suited_envelope_diameter_m']/2
    gap = ct['transfer_running_gap_m']
    rows = []
    for rot in rotor_interface.rotors(s):
        j = rot['index']; v = crew_transfer.vestibule(s, j)
        if not v['human']:
            continue
        x0, x1 = rot['x']+v['u0'], rot['x']+v['u1']
        port_x = (rot['x']+v['port_u']-v['port_r'], rot['x']+v['port_u']+v['port_r'])
        port_az = 90.0+120.0*(h['vestibule_port_sectors'][h['vestibule_rotors'].index(j)]-1)
        det = next(d for d in hs['tray_detour'] if d['x'][0] <= rot['x']+v['port_u'] <= d['x'][1])
        tray_edges = []
        for tid, az in det['az'].items():
            dth = math.radians(abs(az-port_az))
            # nearest tray edge to the radial port axis, at the tray top (r 1.05), half tray width inboard
            edge = tray_r[1]*math.sin(dth)-hs['tray_section']['width']/2
            tray_edges.append(dict(tray=tid, az=az, edge_from_port_axis_m=edge, clear_of_suited_m=edge-suited))
        walk_inner = COLLAR_R[1]+0.03                 # hub_services: tray tops at r 1.05 leave the suited walk about 0.03 m
        rows.append(dict(
            rotor=j, ring='A' if j == 1 else 'B',
            collar=dict(x=[x0, x1], r=list(COLLAR_R), length_m=x1-x0, frame='stationary (spine)',
                        sleeves=len(trays)*2, sleeve_planes_x=[x0, x1], note='tray sleeves in the two collar end flanges, at the secondary seal planes'),
            rotating=dict(end_walls_x=[rot['x']+v['cu0'], rot['x']+v['cu1']], guards_x=[[x0, rot['x']+v['cu0']], [rot['x']+v['cu1'], x1]],
                          bore_r=COLLAR_R[1]+gap, outer_r=v['r1'], chamber_clear_r=v['clear'], frame=f'drum {j} (despun, synchronizes with ring {"A" if j == 1 else "B"})'),
            seals=dict(primary_x=[rot['x']+v['cu0'], rot['x']+v['cu1']], secondary_x=[x0, x1], radius_m=COLLAR_R[1],
                       running_gap_m=gap, ok=COLLAR_R[1] >= tray_r[1]),
            trays=dict(r=tray_r, inside_collar=COLLAR_R[0] <= tray_r[0] and tray_r[1] <= COLLAR_R[1],
                       radial_margin_m=[tray_r[0]-COLLAR_R[0], COLLAR_R[1]-tray_r[1]], span_covers=tray_x[0] <= x0 and x1 <= tray_x[1]),
            port=dict(x=list(port_x), az=port_az, clear_radius_m=v['port_clear'], outer_radius_m=v['port_r'],
                      inside_primary_planes=rot['x']+v['cu0'] <= port_x[0] and port_x[1] <= rot['x']+v['cu1'],
                      axial_margin_m=min(port_x[0]-(rot['x']+v['cu0']), rot['x']+v['cu1']-port_x[1]),
                      collar_opening='the collar has the port opening; the detoured trays bridge it outside the suited passage',
                      detour=det['id'], tray_edges=tray_edges),
            crew=dict(collar_top_r=COLLAR_R[1], suited_walk_inner_r=walk_inner, clearance_m=walk_inner-COLLAR_R[1],
                      chamber_clear_r=v['clear'], depth_above_collar_m=v['clear']-COLLAR_R[1], suited_diameter_m=2*suited,
                      fits=v['clear']-COLLAR_R[1] >= 2*suited),
            thermal=dict(axial_travel_mm=(x1-x0)*ALPHA*DT_HUB*1e3, note='the collar is on the spine, so collar and trays move together; the drum seals take the drum-to-spine travel')))
    ok = all(r['trays']['inside_collar'] and r['seals']['ok'] and r['port']['inside_primary_planes'] and r['crew']['fits']
             and all(e['clear_of_suited_m'] >= 0 for e in r['port']['tray_edges']) for r in rows)
    res = dict(status='STUDY / PROTOTYPE (WSI-1.1 release gate, WSI-P28)', rotors=rows, accommodated=ok,
               drawn=False,
               limitation=('The collar is checked dimensionally against the production vestibules, trays and ports, but it is not drawn: drawing it '
                           'splits the rotating vestibule\'s inner wall at r 1.07, which moves the spine-port faces, the human-entry chamber depth, '
                           'the rotation screens and the drum seal stack of the human-entry pack. That is vestibule detail work, recorded as a '
                           'development limitation; clash CL-12 marks where the collar goes.'),
               open=['collar structure and its attachment to the spine frames', 'sleeve pressure qualification', 'rotary seal design at r 1.07 (OD-002/MEC-015)'])
    OUT.mkdir(parents=True, exist_ok=True); (OUT/'p28.json').write_text(json.dumps(res, indent=1, default=float))
    for r in rows:
        print(f"ring {r['ring']}: collar x {r['collar']['x'][0]:.2f}..{r['collar']['x'][1]:.2f} r 0.975-1.07; trays inside {r['trays']['inside_collar']} "
              f"(margins {r['trays']['radial_margin_m'][0]*1e3:.0f}/{r['trays']['radial_margin_m'][1]*1e3:.0f} mm); port inside the primary planes "
              f"{r['port']['inside_primary_planes']} (margin {r['port']['axial_margin_m']:.2f} m); detour edges clear of the suited passage "
              f"{[round(e['clear_of_suited_m'], 3) for e in r['port']['tray_edges']]} m; crew {r['crew']['clearance_m']:.2f} m above the collar, "
              f"chamber depth {r['crew']['depth_above_collar_m']:.3f} m for a {r['crew']['suited_diameter_m']} m suit; travel {r['thermal']['axial_travel_mm']:.1f} mm")
    print('accommodated' if ok else 'NOT accommodated')


if __name__ == '__main__':
    main()
