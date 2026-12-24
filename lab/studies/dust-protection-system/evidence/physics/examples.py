"""DUST-1 (#62): unit-checked numerical examples of the dust hazard at Wayfarer's 0.016 c. Standard library only. Research, not canon.

    python3 lab/studies/dust-protection-system/evidence/physics/examples.py      writes examples.json beside this file (under 1 s)

Every example is computed with `Q`, a minimal quantity type that carries SI base-unit exponents. Adding or comparing quantities with
different units raises, and every published number is converted to its stated unit by `Q.to()`, which also raises on a unit mismatch.
That is the whole "unit check": no example can be printed in a unit it does not have.

Inputs are of three kinds, each labelled in the JSON:
- CONSTANT  physical constants (CODATA) and the LOCKED canon speed 0.016 c;
- SOURCE    a published value, with its reference key from REPORT.md;
- MODEL     a number read (never recomputed) from an existing Wayfarer study: the T02 dust environment imported by
            lab/studies/dust-impacts (pinned copy imports/vertex_2_6_874dca7) and the DPA-4 replay result
            lab/studies/mission-replay/results/dpa4.json (inputs_hash checked below).
Nothing here is a new simulation; nothing here credits any protection.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
OUT = HERE / 'examples.json'
DUST_IMPORT = ROOT / 'lab' / 'studies' / 'dust-impacts' / 'imports' / 'vertex_2_6_874dca7'
DPA4 = ROOT / 'lab' / 'studies' / 'mission-replay' / 'results' / 'dpa4.json'
DPA4_HASH = 'd9f05f0d9d3053e4'          # the DPA-4 result this record was written against (main 3eeb8ab)
MODEL_BASE = 'main 3eeb8ab'


# ---------- a minimal unit-checked quantity ----------------------------------------------------------------------------------------------------
DIMS = ('m', 'kg', 's', 'A')


class Q:
    """A value with SI base exponents (m, kg, s, A). Arithmetic keeps the exponents; + - and comparisons need equal units."""
    __slots__ = ('v', 'd')

    def __init__(self, v, **dims):
        self.v = float(v)
        self.d = tuple(int(dims.get(k, 0)) for k in DIMS) if dims else (0, 0, 0, 0)

    @classmethod
    def _raw(cls, v, d):
        q = cls(v)
        q.d = d
        return q

    def _same(self, o):
        o = o if isinstance(o, Q) else Q(o)
        if self.d != o.d:
            raise TypeError(f'unit mismatch: {self.unit()} vs {o.unit()}')
        return o

    def __add__(self, o):
        return Q._raw(self.v + self._same(o).v, self.d)

    __radd__ = __add__

    def __sub__(self, o):
        return Q._raw(self.v - self._same(o).v, self.d)

    def __rsub__(self, o):
        return Q._raw(self._same(o).v - self.v, self.d)

    def __mul__(self, o):
        o = o if isinstance(o, Q) else Q(o)
        return Q._raw(self.v * o.v, tuple(a + b for a, b in zip(self.d, o.d)))

    __rmul__ = __mul__

    def __truediv__(self, o):
        o = o if isinstance(o, Q) else Q(o)
        return Q._raw(self.v / o.v, tuple(a - b for a, b in zip(self.d, o.d)))

    def __rtruediv__(self, o):
        return Q(o) / self

    def __pow__(self, n):
        d = tuple(a * n for a in self.d)
        if any(abs(x - round(x)) > 1e-9 for x in d):
            raise TypeError(f'fractional unit power of {self.unit()}')
        return Q._raw(self.v ** n, tuple(int(round(x)) for x in d))

    def __lt__(self, o):
        return self.v < self._same(o).v

    def __gt__(self, o):
        return self.v > self._same(o).v

    def sqrt(self):
        return self ** 0.5

    def unit(self):
        return ' '.join(f'{k}^{e}' for k, e in zip(DIMS, self.d) if e) or '1'

    def to(self, unit):
        """The value in a named unit; raises if the dimensions differ."""
        u = UNITS[unit]
        self._same(u)
        return self.v / u.v


m_, kg_, s_, A_ = Q(1, m=1), Q(1, kg=1), Q(1, s=1), Q(1, A=1)
J_ = kg_ * m_ ** 2 / s_ ** 2
N_ = kg_ * m_ / s_ ** 2
C_ = A_ * s_
V_ = J_ / C_
T_ = kg_ / A_ / s_ ** 2                         # tesla = kg s^-2 A^-1
W_ = J_ / s_
UNITS = {
    '1': Q(1), 'm': m_, 'um': 1e-6 * m_, 'mm': 1e-3 * m_, 'km': 1e3 * m_, 'AU': 1.495978707e11 * m_,
    'kg': kg_, 'g': 1e-3 * kg_, 'ug': 1e-9 * kg_, 't': 1e3 * kg_,
    's': s_, 'ms': 1e-3 * s_, 'us': 1e-6 * s_, 'h': 3600 * s_, 'd': 86400 * s_,
    'm/s': m_ / s_, 'km/s': 1e3 * m_ / s_,
    'J': J_, 'kJ': 1e3 * J_, 'MJ': 1e6 * J_, 'eV': 1.602176634e-19 * J_, 'keV': 1.602176634e-16 * J_, 'MeV': 1.602176634e-13 * J_,
    'J/kg': J_ / kg_, 'J/m2': J_ / m_ ** 2, 'J/m3': J_ / m_ ** 3, 'W/m2': W_ / m_ ** 2,
    'N s': N_ * s_, 'kg/m3': kg_ / m_ ** 3, '1/m3': m_ ** -3, '1/m2': m_ ** -2,
    'C': C_, 'V': V_, 'T m': T_ * m_, 'kg TNT': 4.184e6 * J_,   # 1 kg TNT = 4.184 MJ (convention)
}

# ---------- constants -------------------------------------------------------------------------------------------------------------------------
c = 299792458.0 * m_ / s_
AMU = 1.66053906660e-27 * kg_
E_CHARGE = 1.602176634e-19 * C_
EPS0 = 8.8541878128e-12 * C_ ** 2 / (J_ * m_)
M_P = 1.67262192369e-27 * kg_
V_SHIP = 0.016 * c                               # CANON mission.target_speed (LOCKED)
SILICATE_KG_M3 = 2500.0
RHO_GRAIN = SILICATE_KG_M3 * kg_ / m_ ** 3              # T02 / dust-impacts silicate grain density (MODEL input)
RHO_AL = 2700.0 * kg_ / m_ ** 3


def sphere_mass(d, rho=RHO_GRAIN):
    return rho * (math.pi / 6) * d ** 3


def sphere_diameter_m(mass_kg, density_kg_m3=SILICATE_KG_M3):
    return (6.0 * mass_kg / (math.pi * density_kg_m3)) ** (1 / 3)


def kinetic(m, v):
    """Relativistic kinetic energy (gamma - 1) m c^2; at 0.016 c it is 1.0002 x the classical m v^2 / 2."""
    gamma = 1.0 / math.sqrt(1.0 - (v / c).v ** 2)
    return (gamma - 1.0) * m * c ** 2


def r(x, n=4):
    """Round to n significant figures for the JSON."""
    if x == 0 or not math.isfinite(x):
        return x
    return round(x, -int(math.floor(math.log10(abs(x)))) + n - 1)


# ---------- the examples ----------------------------------------------------------------------------------------------------------------------
def speed_and_scale():
    gamma = 1.0 / math.sqrt(1.0 - 0.016 ** 2)
    e_kg = kinetic(1.0 * kg_, V_SHIP) / kg_
    return {
        'class': 'CONSTANT / THEORY',
        'speed_km_s': r(V_SHIP.to('km/s')),
        'gamma_minus_1': r(gamma - 1.0),
        'relativistic_over_classical_KE': r(kinetic(kg_, V_SHIP).v / (0.5 * kg_ * V_SHIP ** 2).v, 6),
        'energy_per_kg_J': r(e_kg.to('J/kg')),
        'tnt_equivalent_per_kg_of_grain': r((e_kg * kg_).to('kg TNT')),
        'energy_per_nucleon_keV': r((kinetic(AMU, V_SHIP)).to('keV')),
        'bond_ratio_note': 'A chemical bond is about 1-10 eV. Per nucleon (119 keV) that is 1e4-1e5 times a bond; per atom (silicon '
                           '3.3 MeV) about 1e5-1e6 times.',
        'per_atom_MeV': {el: r(kinetic(A * AMU, V_SHIP).to('MeV')) for el, A in
                         (('H', 1.008), ('C', 12.011), ('O', 15.999), ('Si', 28.085), ('Fe', 55.845))},
        'chemical_bond_eV_for_comparison': 'about 1-10 eV per bond (textbook)',
        'crossing_time_us': {'Wayfarer 390 m envelope': r((390 * m_ / V_SHIP).to('us')),
                             '2.0 m Brow stand-off': r((2.0 * m_ / V_SHIP).to('us'))},
        'warning_time': {'1 km ahead (ms)': r((1 * UNITS['km'] / V_SHIP).to('ms')),
                         '1,000 km ahead (s)': r((1000 * UNITS['km'] / V_SHIP).to('s')),
                         'Earth diameter, 12,742 km (s)': r((12742 * UNITS['km'] / V_SHIP).to('s'))},
        'note': 'Special relativity changes the energy by 0.02 %: the hazard at 0.016 c is a classical hypervelocity problem, not a '
                'relativistic one. The per-atom energies are those of an ion beam (MeV), not of a collision between solids (eV).',
    }


GRAINS = [  # label, diameter (m), what it is
    ('0.6 µm interstellar grain', sphere_diameter_m(3e-16), 'the average of the interstellar grains Ulysses caught inside the solar system (mean mass 3e-16 kg, radius 0.3 µm)'),
    ('1 µm grain', 1e-6, 'the "big" interstellar grains of Krüger & Strub 2015; New Horizons SDC lower limit is 1.26 µm'),
    ('10 µm grain', 10e-6, 'a typical zodiacal-cloud grain'),
    ('56 µm grain', 56e-6, 'the smallest grain that breaches a bare 5 mm face at cruise in the dust-impacts rules: an extrapolated '
                          'model threshold, not a measured one'),
    ('180 µm grain', 180e-6, 'about 7.6 µg: near the largest grain the 2 m Brow stand-off stops at cruise in the dust-impacts rules '
                            '(NOMINAL): an extrapolated model output, not demonstrated shield performance'),
    ('1 mm grain', 1e-3, 'coarse sand; a visual meteor at Earth'),
]


def grain_table():
    rows = []
    for label, d, what in GRAINS:
        mass = sphere_mass(d * m_)
        E = kinetic(mass, V_SHIP)
        rows.append({'grain': label, 'diameter_um': r(d * 1e6), 'mass_kg': r(mass.to('kg')), 'energy_J': r(E.to('J')),
                     'tnt_g': r(E.to('kg TNT') * 1e3), 'momentum_N_s': r((mass * V_SHIP).to('N s')), 'what': what})
    return {'class': 'THEORY (E = (gamma-1) m c^2, p = gamma m v); grain density 2,500 kg/m3 (MODEL input)', 'rows': rows}


def hypervelocity_test_gap():
    """What the tested regime delivers against what cruise delivers."""
    ball = sphere_mass(1e-3 * m_, RHO_AL)
    e_ball = 0.5 * ball * (7e3 * m_ / s_) ** 2
    g56 = sphere_mass(56e-6 * m_)
    e56 = kinetic(g56, V_SHIP)
    out = {'class': 'THEORY on SOURCE test regimes',
           '1 mm aluminium sphere at 7 km/s (typical Whipple-shield test point)': {'mass_kg': r(ball.to('kg')), 'energy_J': r(e_ball.to('J'))},
           '56 µm grain at 0.016 c': {'mass_kg': r(g56.to('kg')), 'energy_J': r(e56.to('J'))},
           'energy_ratio': r((e56 / e_ball).to('1')),
           'mass_ratio': r((g56 / ball).to('1')),
           'specific_energy_ratio_cruise_over_7_km_s': r(((V_SHIP / (7e3 * m_ / s_)) ** 2).to('1')),
           'speed_ratio_cruise_over_fastest_lab_dust_115_km_s': r((V_SHIP / (115e3 * m_ / s_)).to('1')),
           'speed_ratio_cruise_over_light_gas_gun_10_km_s': r((V_SHIP / (10e3 * m_ / s_)).to('1')),
           'note': 'The smallest breaching grain is 6,000 times lighter than the test sphere and carries 76 times its energy. '
                   'No ballistic-limit equation is calibrated anywhere near this specific energy (470,000 times the 7 km/s value).'}
    return out


def momentum_accounting():
    """Fragmentation, vaporisation and ionisation conserve the momentum and the energy of the incoming material."""
    g = sphere_mass(56e-6 * m_)
    p = g * V_SHIP
    E = kinetic(g, V_SHIP)
    atoms = (g / (20 * AMU)).to('1')                   # mean atomic mass about 20 u for silicate (MgSiO3 ~ 20 u per atom)
    ionise = atoms * 10 * UNITS['eV']                  # about 10 eV per first ionisation (O 13.6, Si 8.2, Mg 7.6, Fe 7.9)
    vapour = g * (10e6 * J_ / kg_)                     # about 10 MJ/kg to vaporise silicate (dust-impacts / DPA-1 input)
    out = {'class': 'THEORY (conservation laws)',
           'grain': '56 µm silicate grain at 0.016 c',
           'momentum_N_s': r(p.to('N s')), 'kinetic_energy_J': r(E.to('J')),
           'energy_to_vaporise_J': r(vapour.to('J')), 'vaporise_share_of_KE': r((vapour / E).to('1')),
           'energy_to_singly_ionise_every_atom_J': r(ionise.to('J')), 'ionise_share_of_KE': r((ionise / E).to('1')),
           'note': 'Breaking, melting, vaporising or ionising the grain uses at most a few parts per million of its kinetic energy and '
                   'changes none of its momentum: the vapour or plasma keeps moving at 4,797 km/s toward the same face. Only a force '
                   'from outside the grain (a bumper that is itself hit, or a field acting on charges) changes the momentum, and the '
                   'bumper then receives that momentum and the energy.'}
    return out


def charge_and_rigidity():
    """Why natural grain charge is irrelevant, and what full ionisation changes."""
    rows = []
    for d in (0.3e-6, 1e-6, 56e-6):
        a = d / 2 * m_
        q = 4 * math.pi * EPS0 * a * (5.0 * V_)       # +5 V surface potential in sunlight (typical photoelectric equilibrium)
        mass = sphere_mass(d * m_)
        rig = mass * V_SHIP / q
        rows.append({'diameter_um': r(d * 1e6), 'charge_C': r(q.to('C')), 'elementary_charges': r((q / E_CHARGE).to('1')),
                     'rigidity_T_m': r(rig.to('T m'))})
    ion = 20 * AMU * V_SHIP / E_CHARGE
    proton = M_P * V_SHIP / E_CHARGE
    return {'class': 'THEORY; +5 V grain potential is a typical interplanetary value (SOURCE class: textbook dusty-plasma physics)',
            'naturally_charged_grains': rows,
            'singly_ionised_20_u_ion_rigidity_T_m': r(ion.to('T m')),
            'proton_rigidity_T_m': r(proton.to('T m')),
            'note': 'A grain carrying its natural few-volt charge has a magnetic rigidity of 1e7 to 1e11 T m: no field bends it. For a field '
                    'to matter, the grain must first be broken into ions (about 1 T m each). That residue is charged matter; the intact '
                    'grain is, for every practical purpose, neutral.'}


def environment_scales():
    """Mean energy flux and the rarity of the large grains, read from the T02 environment (MODEL)."""
    sys.path.insert(0, str(DUST_IMPORT))
    import t02_environment as E                         # noqa: E402  (pinned copy, unchanged)
    rows = []
    for pop, r_au, where in (('IPD', 1.0, 'zodiacal cloud at 1 AU'), ('IPD', 5.0, 'zodiacal cloud at 5 AU'),
                             ('KB', 42.0, 'Kuiper-belt dust peak at 42 AU'), ('ISD', 50.0, 'interstellar dust (any r > 4 AU)')):
        for case in ('LOW', 'NOMINAL', 'HIGH'):
            cs = E.CASE[case]
            rho = E.mass_density(pop, r_au, cs) * kg_ / m_ ** 3
            power = 0.5 * rho * V_SHIP ** 3
            fluence_au = 0.5 * rho * V_SHIP ** 2 * UNITS['AU']
            n_any = E.POPULATIONS[pop](1e-18, r_au, cs) / m_ ** 3
            n_breach = E.POPULATIONS[pop](2.3e-10, r_au, cs) / m_ ** 3     # 56 µm grain mass
            rows.append({'population': pop, 'where': where, 'case': case, 'mass_density_kg_m3': r(rho.to('kg/m3')),
                         'mean_energy_flux_W_m2': r(power.to('W/m2')), 'energy_per_m2_per_AU_J': r(fluence_au.to('J/m2')),
                         'grains_above_1e-18_kg_per_m2_per_AU': r((n_any * UNITS['AU']).to('1/m2')),
                         'grains_above_56_um_per_m2_per_AU': r((n_breach * UNITS['AU']).to('1/m2'))})
    gas_n = 0.2e6 / m_ ** 3                               # interstellar H, about 0.2 per cm3 (Slavin & Frisch 2008, via T02)
    gas_power = 0.5 * gas_n * M_P * V_SHIP ** 3
    # The large-grain tail is not measured in the outer solar system: SDC counts grains above 2.62e-15 kg; the hazard starts at 2.3e-10 kg.
    tail = []
    for alpha in (0.70, 0.83, 1.00):
        tail.append({'cumulative_mass_index': alpha, 'N(>2.3e-10 kg)/N(>2.62e-15 kg)': r((2.3e-10 / 2.62e-15) ** -alpha)})
    return {'class': 'MODEL (T02 environment, pinned import) and THEORY',
            'rows': rows,
            'interstellar_gas_energy_flux_W_m2': r(gas_power.to('W/m2')),
            'kuiper_belt_tail_extrapolation': tail,
            'tail_spread_factor_0.70_vs_1.00': r(tail[0]['N(>2.3e-10 kg)/N(>2.62e-15 kg)'] / tail[2]['N(>2.3e-10 kg)/N(>2.62e-15 kg)']),
            'isd_core_mass_density_inputs_kg_m3': {'LOW': 1.5e-24, 'NOMINAL': 2.1e-24, 'HIGH': 6.2e-24},
            'note': 'At cruise the mean dust energy flux is at most about 5 W/m2 in the NOMINAL case (zodiacal cloud at 1 AU); the HIGH '
                    'stress case reaches about 100 W/m2 at the Kuiper-belt peak (sunlight at 1 AU is 1,361 W/m2). Bulk heating is not '
                    'the leading hazard in NOMINAL; the rare large grain is. In the outer solar system its number rests on extrapolating a '
                    'measured small-grain density over five decades of mass with an assumed index: the choice of index alone moves the '
                    'count by a factor of about 30. The model interstellar mass density (core plus extrapolated tail) is about 4x the '
                    'Ulysses value in NOMINAL and about 60x in HIGH, so the large-grain tail, not the measured core, sets it.'}


def exposure_gaps():
    """Breaching-grain counts per flight state from the DPA-4 replay (Science Baseline, zero protection credit). Read, not recomputed."""
    d = json.loads(DPA4.read_text())
    if d.get('inputs_hash') != DPA4_HASH:
        raise SystemExit(f'DPA-4 result changed: inputs_hash {d.get("inputs_hash")} != {DPA4_HASH}; re-read the report before reuse')
    out = []
    for sc in d['scenarios']:
        ex = sc['summary']['exposure']
        out.append({'scenario': sc['id'], 'title': sc['title'], **{k: r(float(v)) for k, v in ex.items() if k in d['exposure_keys']}})
    return {'class': 'MODEL (lab/studies/mission-replay/results/dpa4.json, inputs_hash ' + DPA4_HASH + '); NOMINAL environment; zero credit',
            'labels': d['exposure_labels'], 'design_rule_expected_breaches': 0.1, 'rows': out}


def scale_illustrations():
    """Everyday objects with the same kinetic energy as each grain at 0.016 c (classical; g = 9.81 m/s2)."""
    g = 9.81 * m_ / s_ ** 2
    out = []
    for label, d in (('1 µm grain', 1e-6), ('10 µm grain', 10e-6), ('56 µm grain', 56e-6), ('180 µm grain', 180e-6), ('1 mm grain', 1e-3)):
        E = kinetic(sphere_mass(d * m_), V_SHIP)
        drop_1g = (E / (1e-3 * kg_ * g)).to('m')
        drop_1kg = (E / (1.0 * kg_ * g)).to('m')
        car = ((2 * E / (1000 * kg_)) ** 0.5).to('km/s') * 3600
        truck = ((2 * E / (40000 * kg_)) ** 0.5).to('km/s') * 3600
        out.append({'grain': label, 'energy_J': r(E.to('J')), '1 g mass dropped from (m)': r(drop_1g),
                    '1 kg mass dropped from (m)': r(drop_1kg), '1 t car at (km/h)': r(car), '40 t truck at (km/h)': r(truck)})
    return {'class': 'THEORY (energy equivalence only; a grain concentrates it on a spot microns wide in under a microsecond)', 'rows': out}


def build():
    return {
        'study': 'DUST-1 (#62): dust hazard evidence, unit-checked examples',
        'status': 'RESEARCH record; not canon; supporting evidence for lab/studies/dust-protection-system (synthesis owns the entry)',
        'model_base': MODEL_BASE,
        'inputs': {'dust_environment': 'lab/studies/dust-impacts/imports/vertex_2_6_874dca7/t02_environment.py (unchanged import)',
                   'dpa4': f'lab/studies/mission-replay/results/dpa4.json inputs_hash {DPA4_HASH}'},
        'speed_and_scale': speed_and_scale(),
        'grain_table': grain_table(),
        'scale_illustrations': scale_illustrations(),
        'hypervelocity_test_gap': hypervelocity_test_gap(),
        'momentum_accounting': momentum_accounting(),
        'charge_and_rigidity': charge_and_rigidity(),
        'environment_scales': environment_scales(),
        'exposure_gaps': exposure_gaps(),
    }


if __name__ == '__main__':
    res = build()
    OUT.write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n')
    s = res['speed_and_scale']
    print(f"0.016 c = {s['speed_km_s']} km/s; {s['energy_per_kg_J']:.3e} J/kg = {s['tnt_equivalent_per_kg_of_grain']:.3g} kg TNT per kg")
    for row in res['grain_table']['rows']:
        print(f"  {row['grain']:28s} {row['mass_kg']:.3e} kg  {row['energy_J']:.3e} J  {row['tnt_g']:.3g} g TNT")
    print(f"wrote {OUT.relative_to(ROOT)}")
