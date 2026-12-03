"""WSI-1.1 utility separation (owner brief 2026-12-03 section 7, approved for development): what each measure keeps alive in each damage
class, the survival loads, endurance, consumables, isolation functions, masses and the common modes that remain.

    python3 work/wayfarer-systems-integration/wsi/separation.py      # -> results/wsi11/separation.json

STUDY / PROTOTYPE, Track F working configuration. First-order sizing: loads from power_loads (SURVIVAL_CREW items split per habitat),
consumables per crew-day from ISS-class figures, LFP pack-level energy density. No functional redundancy is claimed from parallel cables
or pipes alone: each claim names the independent source, the isolation device and the damage class it survives.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'src/wayfarer')]
import spec                                   # noqa: E402
import power_loads                            # noqa: E402
import human_entry                            # noqa: E402
import hull_geometry                          # noqa: E402

OUT = ROOT/'work/wayfarer-systems-integration/results/wsi11'
CREW = 12
HOURS = 72.0                 # PROTOTYPE requirement: time for a two-person suited team to restore a feed across the damaged zone, or for the
                             # crew to consolidate in an intact habitat, with no ship bus
DOD = 0.85                   # LFP usable depth of discharge
LFP_WH_KG = 160.0            # pack level incl. BMS and housing (2025 LFP cell-to-pack class)
LFP_WH_L = 195.0
PER_CREW_DAY = dict(O2_kg=0.84, CO2_kg=1.0, water_kg=2.5, food_kg=0.62)    # ISS-class: O2 and CO2 metabolic, drinking + hygiene minimum, dry food
LIOH_CO2_PER_KG = 0.75       # kg CO2 absorbed per kg LiOH (practical)
METABOLIC_W = 115.0          # per person, resting / light work
CP_WATER = 4186.0


def survival_loads(s):
    """Per-habitat survival loads with no ship bus. Ring: its own air train at the SURVIVAL_CREW level (half of ECLSS.RING_AIR, both rings),
    medical half, local lights and survival radio; the ring heat pumps reject to the hub coolant and are off (the heat goes into the ring's
    thermal mass, below). Refuge: fan, monitoring, lights, radio, heater (stationary, cold soak)."""
    L = power_loads.ledger(s, 'SURVIVAL_CREW'); W = {r['id']: r['W'][1] for r in L['loads']}
    ring = {'ring air train at the SURVIVAL_CREW level (half of ECLSS.RING_AIR)': W['ECLSS.RING_AIR']/2,
            'medical (half of SAFETY.MEDICAL)': W['SAFETY.MEDICAL']/2, 'emergency lighting (6 sectors)': 180.0,
            'survival radio and ring safety computer': 150.0, 'ring heat pumps (no hub coolant)': 0.0}
    refuge = {'air fan and LiOH canister flow': 150.0, 'CO2 / O2 / pressure monitoring': 80.0, 'lights': 100.0, 'survival radio (A26 feed)': 200.0,
              'cabin heater (cold soak, net of 12 x 115 W metabolic)': 320.0}
    return dict(ship_survival_crew_W=L['continuous_W'][1], ring_W=sum(ring.values()), ring_items_W=ring, refuge_W=sum(refuge.values()),
                refuge_items_W=refuge, source='power_loads.ledger SURVIVAL_CREW (nominal column); refuge items first-order')


def store(W, hours=HOURS):
    kwh = W*hours/1e3/DOD
    return dict(load_W=W, hours=hours, installed_kWh=kwh, mass_t=kwh*1e3/LFP_WH_KG/1e3, volume_m3=kwh/LFP_WH_L)


def cache(n=CREW, hours=HOURS):
    d = hours/24.0; c = PER_CREW_DAY
    o2 = n*d*c['O2_kg']; lioh = n*d*c['CO2_kg']/LIOH_CO2_PER_KG; w = n*d*c['water_kg']; f = n*d*c['food_kg']
    items = {'O2 (stored gas) + bottle': o2*1.9, 'LiOH canisters + housings': lioh*1.3, 'water + bladders': w*1.05, 'food (dry)': f*1.2,
             'emergency IVA pressure suits / escape hoods (12) and spares': 12*9.0+12.0, 'medical, lights, tools': 25.0}
    return dict(crew=n, hours=hours, consumables_kg=dict(O2=o2, LiOH=lioh, water=w, food=f), items_kg=items, mass_t=sum(items.values())/1e3)


def thermal_soak(W, mass_kg, label):
    """Temperature rise of a habitat that cannot reject heat (hub coolant lost), equipment + 12 crew metabolic, into its water shielding."""
    Q = (W+CREW*METABOLIC_W)*HOURS*3600.0
    return dict(label=label, heat_MJ=Q/1e6, water_kg=mass_kg, rise_K=Q/(mass_kg*CP_WATER))


def main():
    s = spec.load()[0]; SL = survival_loads(s)
    ring_store = store(SL['ring_W']); ref_store = store(SL['refuge_W'])
    rack = s['survival']; ref = hull_geometry.refuge(s)
    rack_m3 = 2*(rack['refuge_rack_tangential_m']*(rack['refuge_rack_radial_m'][1]-rack['refuge_rack_radial_m'][0])*0.31)
    hatches = human_entry.trunk_hatches(s)
    measures = [
        dict(id='SEP-01', name='Trunk pressure hatches (3)', where=[f"trunk x {q['x']:.2f} (between {q['between'][0]} and {q['between'][1]})" for q in hatches],
             what='split the crew trunk into four segments: ring A port | ring B port | refuge + storeroom | docks + EVA airlock; 1.10 m clear (EVA_SUITED 0.857 m), '
                  'leaf seats from forward, latches carry reverse pressure (1.13 m2 x 101 kPa = 114 kN), two equalization valves per leaf',
             geometry='production: human_entry.trunk_hatches / hatch_fixtures (Crew_Trunk_Hatch_*), fixtures broken round them', mass_t=3*0.15,
             survives='trunk breach, fire or contamination in one segment; both habitats and the refuge stay reachable from the intact segments'),
        dict(id='SEP-02', name='Isolation at both manifolds', where=['aft manifold x 66.92-67.42', 'forward manifold x 79.50-80.15'],
             what='solid-state breaker per HVDC bus with bus-tie, data switch per string, isolation valve on every fluid line at both ends of the hub run',
             geometry='inside the existing manifold boxes (0.59 and 0.77 m3); no new volume', mass_t=2*0.40,
             survives='a fault on the trays, couplings or one stator gap is cut off at both ends instead of tripping the whole bus'),
        dict(id='SEP-03', name='Ring A fed from aft, ring B from forward', where=['ring A coupling x 73.34 from the aft manifold', 'ring B coupling x 79.34 back-fed from the forward manifold'],
             what='each ring takes power, data and ECLSS from its own end of the hub run; the forward bus-tie feeds ring B from any intact tray',
             geometry='no new hardware beyond SEP-02 (tray take-offs exist)', mass_t=0.0,
             survives='tray damage between the couplings (one stator gap, local fire): ring A on the aft feed, ring B on the forward feed',
             limit='no independent forward source: every bus enters the hubs from aft, so an S-HUB cut or the loss of all three trays at one x still darkens both rings'),
        dict(id='SEP-04', name='Shelter-local energy store', where=['refuge end zones at 270 deg (Survival_Refuge_Energy_Store_Aft/Fwd)'],
             what=f"two LFP modules, {ref_store['installed_kWh']:.0f} kWh for the refuge survival bus ({SL['refuge_W']:.0f} W, {HOURS:.0f} h at {DOD:.0%} DoD)",
             geometry=f"production: survival_fit.refuge (2 x 0.186 m3 = {rack_m3:.3f} m3 vs {ref_store['volume_m3']:.3f} m3 needed at {LFP_WH_L:.0f} Wh/L)",
             mass_t=ref_store['mass_t'], survives='loss of every ship bus with the refuge intact'),
        dict(id='SEP-05', name='Ring-local emergency stores', where=['each ring: one LFP module per sector utility chase (3 per ring)'],
             what=f"{ring_store['installed_kWh']:.0f} kWh per ring for {SL['ring_W']:.0f} W ({HOURS:.0f} h): the ring's own air train, lights, medical, radio",
             geometry='placement OPEN: the ring fit-out pass places the three modules (0.%02d m3 each); registry entry, no geometry yet' % round(ring_store['volume_m3']/3*100),
             mass_t=2*ring_store['mass_t'], survives='loss of the hub feed to one or both rings (S-HUB damage, coupling failure) while the ring pressure shell is intact'),
        dict(id='SEP-06', name='Ring-local emergency caches', where=['each ring: sector stowage (fit-out pass)'],
             what=f"O2, LiOH, water, food for {CREW} crew x {HOURS:.0f} h, 12 emergency IVA suits / escape hoods",
             geometry='placement OPEN (ring fit-out pass); registry entry', mass_t=2*cache()['mass_t'],
             survives='loss of the hub ECLSS (rack RL-02, bundles E-A/E-B) or of the ring air train itself'),
        dict(id='SEP-07', name='Independent survival communications', where=['refuge radio on the shelter store', 'A26 RF dish + transponder (Survival_RF_*)', 'ring survival radios'],
             what='ship-internal survival net (refuge + both rings) and the A26 low-rate RF beacon fed from the shelter store, not from the ship buses',
             geometry='existing A26 terminal; radios inside the existing refuge rack and ring stores; the refuge-to-A26 cable route OPEN', mass_t=0.09,
             survives='loss of data A/B and of the main COMMS.LINK'),
        dict(id='SEP-08', name='Suited emergency egress', where=['ring -> crew tube -> vestibule -> trunk segment -> refuge or EVA airlock'],
             what='through a depressurized segment in EVA or emergency IVA suits, equalizing across each hatch; no second pressurized passage through the rotating region',
             geometry='existing routes; trunk hatches 1.10 m clear', mass_t=0.0,
             survives='a breached trunk segment between a habitat and the refuge / airlock',
             limit="ring B's 0.90 m outer hatches pass the UNSUITED envelope but are BLOCKED for the largest EVA_SUITED body (-0.009 m, docs/EVA.md): "
                   'ring B suited egress needs the smaller emergency IVA suit or a wider ring-B port (owner decision)'),
    ]
    dry = sum(m['mass_t'] for m in measures)
    classes = [
        dict(id='DC-1', name='tray-local damage (one stator gap, one tray, local fire)', structure='intact', keeps='both rings powered (SEP-02/03), refuge, trunk', hold='indefinite (repair)'),
        dict(id='DC-2', name='trunk segment breach or fire, no spine cut', structure='intact', keeps='other three segments (SEP-01), both rings, refuge if not the breached segment',
             hold='indefinite; transit by suited egress (SEP-08)'),
        dict(id='DC-3', name='S-AFT spine cut (on-axis sphere <= 4.5 m, PSA byp4)', structure='survivable (PSA: no collapse, safe shutdown, coast)',
             keeps='hub utilities intact (S-AFT carries only the spine shell); power from aft L2 units crosses the cut zone only in the H6a/bus risers at r >= 4.6 (R9 package)',
             hold='coast survival; repair by the crawler and suited crew'),
        dict(id='DC-4', name='S-HUB damage without structural collapse (trays + trunk at one x)', structure='intact (damage off-axis or shallow)',
             keeps=f"rings on local stores ({ring_store['installed_kWh']:.0f} kWh, {HOURS:.0f} h), refuge on its store, survival comms", hold=f'{HOURS:.0f} h, then restore a bus or consolidate'),
        dict(id='DC-5', name='S-HUB spine cut', structure='CATASTROPHIC (PSA R9: no credible transfer; +108 t at lambda 0.08, lambda 0.52 at +1.9 kt)',
             keeps='separation does not change the structural outcome; local stores give crew time inside intact pressure shells', hold='owner residual-risk decision'),
    ]
    common = [
        'S-HUB spine cut: structurally catastrophic whatever the utilities do (PSA R9); residual risk for the owner (R9 assessment)',
        'all generation is aft (L2 units, D7 shutdown store): the forward manifold has no source of its own; the ring and refuge stores are the only power forward of the hubs',
        'one power coupling per ring: a coupling failure darkens that ring until its local store and a repair',
        'one crew port per ring (ring A 1.6 m, ring B 0.90 m): no second pressurized passage through the rotating region (owner rule); suited egress only',
        'the refuge, the forward manifold and ring B coupling sit within 2.5 m of each other (x 79.3-83.0): a local event there takes the refuge, the forward isolation and ring B feed together',
        'ring heat rejection goes through the hub coolant A/B: without it a ring soaks its heat into its own water shielding (rise below)',
        'the A26 survival RF terminal is on one exterior mast; the refuge-to-mast cable route is OPEN',
    ]
    soak = [thermal_soak(SL['ring_W'], 80e3, 'one ring, 12 crew, 80 t rotating water (half of 160 t)'),
            thermal_soak(SL['refuge_W'], 20e3, 'refuge, 12 crew, 20 t stationary water shield')]
    hub_eclss = dict(question='does survival depend on the central hub ECLSS?',
                     answer='normal operation: yes (rack RL-02 sends ECLSS-A/B air and coolant through the fluid spokes); survival: no, each ring keeps its own '
                            'air train (ECLSS_A*/B* ring units) on its local store and the caches carry O2/LiOH for 72 h; the refuge has its own rack (SP-48). '
                            'Beyond 72 h a ring without the hub needs the hub ECLSS, a restored bus or consolidation.')
    res = dict(status='STUDY / PROTOTYPE (WSI-1.1 CP2)', requirement_hours=HOURS, crew=CREW, loads=SL, ring_store=ring_store, refuge_store=ref_store,
               cache_per_ring=cache(), thermal_soak=soak, measures=measures, damage_classes=classes, remaining_common_modes=common, hub_eclss=hub_eclss,
               dry_mass_t=dry, ledger_row=dict(item='WSI-1.1 utility separation SEP-01..08 (hatches, manifold isolation, shelter and ring stores, caches, survival comms)',
                                               t=dry, cat='NEW (WSI)', owner='WSI separation'),
               rule='no functional redundancy is claimed from parallel cables or pipes alone (owner brief section 7)')
    OUT.mkdir(parents=True, exist_ok=True); (OUT/'separation.json').write_text(json.dumps(res, indent=1, default=float))
    print(f"ring survival {SL['ring_W']:.0f} W -> {ring_store['installed_kWh']:.0f} kWh {ring_store['mass_t']:.2f} t; refuge {SL['refuge_W']:.0f} W -> "
          f"{ref_store['installed_kWh']:.0f} kWh {ref_store['mass_t']:.2f} t {ref_store['volume_m3']:.3f} m3 (racks {rack_m3:.3f}); cache {cache()['mass_t']:.2f} t/ring; "
          f"soak {[round(q['rise_K'], 1) for q in soak]} K; dry {dry:.2f} t")


if __name__ == '__main__':
    main()
