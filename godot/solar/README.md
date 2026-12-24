# The Solar System catalogue

`solar_catalogue_v1.json` says where the Sun, the planets and a chosen set of moons, asteroids, comets and Kuiper objects are on a date.
It works offline. `tools/solar_catalogue_build.py` generates it; never edit it by hand.

It is reference astronomy, not IGNITION canon. It names no story date, ship position or route. The chart in `data/space_navigator.toml`
stays schematic, and `data/simulations/wf_flight_v1.json` keeps the orbits its flight was planned with (the two agree within 0.1° at that
flight's epoch).

## Reading it

| Reader | Use |
| --- | --- |
| `tools/solar_catalogue.py` | the reference evaluator, standard library only: `where EARTH 2035-09-01`, `check` |
| `godot/scripts/solar/solar_catalogue.gd` (`WfSolarCatalogue`) | the same evaluation in the runtime, in float64 |

- **Frame:** heliocentric ecliptic J2000, X to the mean equinox, Z to the north ecliptic pole. This is the frame `WfFlightModel` flies in.
- **Units:** metres, degrees, Julian centuries from J2000 (`t`). Spin axes are in the J2000 equator, with the meridian in degrees per day.
- **Time:** TDB, as a Julian date. TDB runs about 69 seconds ahead of UTC, and the readers accept no time zones.
- **Validity:** `valid` gives the first and last date of each body. Outside it both readers return an error, never a position.

## Fields

| Field | Meaning |
| --- | --- |
| `centre` | the body this one is placed around; add up the chain to reach the Sun |
| `orbit.form` `ELLIPSE` | an ellipse whose elements move: polynomials in `t`, plus one turning vector each for perihelion and node (`turning`, `turn_deg`) |
| `orbit.form` `SERIES` | longitude, latitude and distance as polynomials plus cosines (`[amplitude, phase, rate]`); only the Moon |
| `orbit.plane_axes` | the axes of the plane the ellipse is tilted from, for moons |
| `reflex` | Earth and Pluto swing opposite to their moon by this share of its distance |
| `max_error_m` | largest measured miss about `centre`. A heliocentric error adds up the chain, and both readers do that |
| `evidence`, `sources` | what kind of knowledge it is, and where it comes from |

`evidence` separates four kinds. `EPHEMERIS` is a published ephemeris or theory in compact form. `INTEGRATED` is a measured orbit carried
forward here under the gravity of the Sun and planets. `SAMPLE_STATISTICS` is drawn from the spread of known orbits. `INFERRED` is drawn
from a theoretical model.

## Populations are not objects

`MAIN_BELT`, `KUIPER_BELT`, `SCATTERED_DISC` and `OORT_CLOUD` give any number of repeatable members from a seed. Every member carries
`inferred: true`. Show them as a population, never as named or measured bodies. No Oort Cloud body has ever been seen in place.

## Limits

- The measured errors leave out the uncertainty of the source orbit. Comets also leave out the push of their own gas jets, which can shift
  a return to the Sun by hours to days.
- Small-body elements are JPL's of 2022. Some bodies cover fewer years, because a compact orbit would miss by more than 1 % of their distance.
- Good for looking and exploring, not for navigation: planets are within 5,000 to 1,030,000 km, always under 0.1 % of their distance.
- Kuiper members follow the known orbits, which favour large and near objects. They don't reproduce the resonances with Neptune.
- Triton and Charon carry their disagreement with a second published orbit. Triton has no spin axis here, because its slow swing is too large for this form.

## Rebuilding

The build needs the pinned source files, about 1 GB, and checks each by SHA-256 (`inputs_sha256`). The JPL data come from published copies in
PyPI and the Ubuntu archive, so no live JPL service is needed. The commands are at the top of `tools/solar_catalogue_build.py`.

```
python3 -m unittest discover -s tests -k solar_catalogue
python3 tools/solar_catalogue.py samples > runs/solar_samples.json
godot --headless --path godot --script res://scripts/solar/check_solar_catalogue.gd -- "$PWD/runs/solar_samples.json"
```

The catalogue is not in a web pack yet: whoever wires it into a scene adds `solar/solar_catalogue_v1.json` to that export's file list.
