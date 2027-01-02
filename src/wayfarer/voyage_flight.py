"""The helm's voyage in Python: the same flight as godot/scripts/flight/voyage.gd under guidance, with the hot loop of cooling_voyage.gd in it.

The runtime flies for visitors; this copy lets Python prove what the whole ship does on the way (ship_state.py). It takes the same steps and
decisions in the same order, so a voyage ends at the same second with the same propellant; tests/test_ship_state.py holds it against a voyage
flown by the runtime itself. Steering by hand, the clock's pace and everything that is only shown stay in the runtime.

Ship numbers come from data/simulations/wf_voyage_v1.json and wf_cooling_exercise_v1.json, places from the Solar System catalogue.
Metres, seconds, kilograms, heliocentric ecliptic J2000 axes. Standard library only.
"""
import math

STEP_S = 60.0
STRIDES_S = (3600.0, 600.0)
MOORED_STRIDE_S = 86400.0
STRIDE_MAX_FIELD_ANGLE_RAD = 0.002
STRIDE_MAX_SHARE_OF_DISTANCE = 0.1
STRIDE_MAX_SHARE_OF_LEG = 1.0/200.0
COMMAND_GRID_S = 1.0
SAFE_ORBIT = (0.7, 1.4)
LAST_STEPS_FROM_S = 1200.0
LAST_STEPS_S = 15.0
FAINTEST_PULL_M_S2 = 1e-10
EARTH_MOON = 'EARTH_MOON_BARYCENTRE'
EARTH_MOON_AS_ONE_BEYOND_M = 4.5e10
SPEED_BEYOND_SUN_FRAME_M_S = 5e4
BURNING_CLEARANCE_RADII = 3.0
NEAR_BODY_M = 5e9
LEG_ROUNDS = 12
PEAK_SPEED_BRAKE_SHARE_MARGIN = 0.05
CRUISE_ROUNDS = 40
CRUISE_ROUND_SHARE = 0.93
DAY_S = 86400.0

PIECES_PER_TURN = 400.0
LONGEST_PIECE_S = 15.0*DAY_S
VELOCITY_HALF_SPAN_S = 1800.0
DAYS_PER_CENTURY = 36525.0

HEAT_STEP_S = 5.0
SETTLED_K = 0.01
LIMIT_REACHED_WITHIN_K = 1.0
ONE_CLOCK_STEP_S = 1.0

UNDER_WAY = ('CLEAR', 'TURN', 'BURN', 'COAST', 'FLIP', 'BRAKE')
STANDING = ('MOORED', 'PORT')
NUMBERS = ('t', 'prev_t', 'last_thrust', 'cruise_m_s', 'leg_s', 't_arrive', 'turn_t1', 'engine_limit', 'engine_limit_in_step', 'burnt_kg', 'refilled_kg')
VECTORS = ('s', 'prev_s', 'last_dir', 'turn_to', 'tug', 'arrive_at', 'arrive_along')
TEXTS = ('phase', 'target', 'port')


def length(v):
    return math.sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2])


def dot(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]


def cross(a, b):
    return [a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0]]


def unit(v):
    size = length(v)
    return [v[0]/size, v[1]/size, v[2]/size] if size > 0.0 else [1.0, 0.0, 0.0]


def minus(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def angle(a, b):
    return math.atan2(length(cross(a, b)), dot(a, b))


def turned(a, b, share):
    """Part of the way from a to b on the shortest turn; a turn about face goes round by the ecliptic pole."""
    whole = angle(a, b)
    if whole < 1e-12:
        return b
    axis = cross(a, b)
    if length(axis) < 1e-9:
        axis = [0.0, 0.0, 1.0]
    beside = cross(unit(axis), a)
    return unit([math.cos(share*whole)*a[i] + math.sin(share*whole)*beside[i] for i in range(3)])


def closest_on_line(a, b):
    d = minus(b, a)
    long_sq = dot(d, d)
    u = min(max(-dot(a, d)/long_sq, 0.0), 1.0) if long_sq > 0.0 else 0.0
    return length([a[i] + u*d[i] for i in range(3)])


def grid_after(t_s, spacing_s):
    return (math.floor(t_s/spacing_s + 1e-9) + 1.0)*spacing_s


class Tracks:
    """The catalogue's bodies joined by cubic Hermite pieces, as in orbit_tracks.gd."""

    def __init__(self, catalogue, epoch_jd):
        self.catalogue = catalogue
        self.epoch_jd = epoch_jd
        self._chains, self._spans, self._pieces, self._knots = {}, {}, {}, {}

    def chain(self, body):
        if body not in self._chains:
            links, following = [], body
            while following not in (None, 'SUN'):
                links.append(following)
                following = self.catalogue.bodies[following]['centre']
            self._chains[body] = links
        return self._chains[body]

    def span_s(self, body):
        if body not in self._spans:
            record = self.catalogue.bodies[body]
            if 'reflex' in record:
                self._spans[body] = self.span_s(record['reflex']['of'])
            else:
                orbit = record['orbit']
                rate = orbit['mean_longitude_deg'] if orbit['form'] == 'ELLIPSE' else orbit['longitude_deg']['polynomial']
                self._spans[body] = min(LONGEST_PIECE_S, 360.0/abs(rate[1])*DAYS_PER_CENTURY*DAY_S/PIECES_PER_TURN)
        return self._spans[body]

    def _knot(self, body, index):
        if (body, index) not in self._knots:
            t_s = index*self.span_s(body)
            here, before, after = (self.catalogue.about_centre(body, self.epoch_jd + at/DAY_S)
                                   for at in (t_s, t_s - VELOCITY_HALF_SPAN_S, t_s + VELOCITY_HALF_SPAN_S))
            self._knots[body, index] = [*here, *((after[i] - before[i])/(2.0*VELOCITY_HALF_SPAN_S) for i in range(3))]
        return self._knots[body, index]

    def _piece(self, body, index):
        if (body, index) not in self._pieces:
            self._pieces[body, index] = self._knot(body, index) + self._knot(body, index + 1)
        return self._pieces[body, index]

    def place(self, body, t_s):
        x = y = z = 0.0
        for link in self.chain(body):
            span = self.span_s(link)
            index = math.floor(t_s/span)
            p = self._piece(link, index)
            u = t_s/span - index
            w = u*u*(3.0 - 2.0*u)
            h10 = u*(1.0 - u)*(1.0 - u)*span
            h11 = u*u*(u - 1.0)*span
            x += p[0] + w*(p[6] - p[0]) + h10*p[3] + h11*p[9]
            y += p[1] + w*(p[7] - p[1]) + h10*p[4] + h11*p[10]
            z += p[2] + w*(p[8] - p[2]) + h10*p[5] + h11*p[11]
        return x, y, z

    def state(self, body, t_s):
        """Heliocentric place and velocity."""
        total = [*self.place(body, t_s), 0.0, 0.0, 0.0]
        for link in self.chain(body):
            span = self.span_s(link)
            index = math.floor(t_s/span)
            p = self._piece(link, index)
            u = t_s/span - index
            d01 = 6.0*u*(1.0 - u)/span
            d10 = (1.0 - u)*(1.0 - 3.0*u)
            d11 = u*(3.0*u - 2.0)
            for i in range(3):
                total[3 + i] += d01*(p[6 + i] - p[i]) + d10*p[3 + i] + d11*p[9 + i]
        return total


class HotLoop:
    """One temperature for all the lithium that flows, one for the blades whose pumps stand. What the blades radiate is counted apart from the
    temperature, so heat given, radiated and stored can be held against each other."""
    FIELDS = ('blades_fed', 'loop_K', 'shut_K', 'frozen', 'given_J', 'radiated_J', 'held_J', 'mixed_start_J')

    def __init__(self, heat, blade_count):
        self.heat = heat
        self.blade_count = blade_count
        self.blades_fed = blade_count
        self.loop_K = self.shut_K = heat['clock_waits_K']
        self.frozen = False
        self.given_J = self.radiated_J = self.held_J = 0.0
        self.mixed_start_J = self.stored_J()
        self.before_step = self.record()

    def record(self):
        return {k: getattr(self, k) for k in self.FIELDS}

    def put_back(self, record):
        for k in self.FIELDS:
            setattr(self, k, record[k])

    def capacity_J_K(self, blades):
        return self.heat['lithium_kg']*self.heat['lithium_J_kgK']*(blades/self.blade_count)

    def limit_W(self, blades):
        return self.heat['limit_W']*(blades/self.blade_count)

    def stored_J(self):
        shut = self.blade_count - self.blades_fed
        return self.capacity_J_K(self.blades_fed)*self.loop_K + (self.capacity_J_K(shut)*self.shut_K if shut else 0.0)

    def engine_allowed(self):
        """The share of full thrust whose heat the blades still fed give off at their working temperature."""
        return min(1.0, self.limit_W(self.blades_fed)/self.heat['drive_W'])

    def settled_K(self, blades, heat_W):
        return self.heat['sheet_K']*math.pow(heat_W/self.limit_W(blades), 0.25)

    def _radiates_W(self, temperature_K, blades):
        return self.limit_W(blades)*math.pow(temperature_K/self.heat['sheet_K'], 4.0)

    def _after(self, temperature_K, blades, heat_W, seconds, coldest_K):
        """(temperature, heat radiated, heat that had to be added to stay at the coldest allowed) after a time at steady heating."""
        goal = self.settled_K(blades, heat_W)
        capacity = self.capacity_J_K(blades)
        left, now, radiated_J = seconds, temperature_K, 0.0
        while left > 0.0 and abs(now - goal) > SETTLED_K:
            if now <= coldest_K and goal < coldest_K:
                lost_J = self._radiates_W(coldest_K, blades)*left
                return coldest_K, radiated_J + lost_J, lost_J - heat_W*left + capacity*(coldest_K - now)
            dt = min(HEAT_STEP_S, left)
            halfway = now + 0.5*dt*((heat_W - self._radiates_W(now, blades))/capacity)
            rate_W = self._radiates_W(halfway, blades)
            now += dt*((heat_W - rate_W)/capacity)
            radiated_J += dt*rate_W
            left -= dt
        return now, radiated_J + heat_W*left, 0.0

    def seconds_until_the_limit(self, heat_W):
        if self.blades_fed == self.blade_count or self.settled_K(self.blades_fed, heat_W) <= self.heat['highest_K']:
            return math.inf
        capacity = self.capacity_J_K(self.blades_fed)
        now, seconds = self.loop_K, 0.0
        while now < self.heat['highest_K']:
            now += ONE_CLOCK_STEP_S*((heat_W - self._radiates_W(now, self.blades_fed))/capacity)
            seconds += ONE_CLOCK_STEP_S
        return max(ONE_CLOCK_STEP_S, seconds - ONE_CLOCK_STEP_S)

    def pass_time(self, engine_share, seconds):
        heat_W = engine_share*self.heat['drive_W']
        self.before_step = self.record()
        self.loop_K, radiated_J, held_J = self._after(self.loop_K, self.blades_fed, heat_W, seconds, self.heat['clock_waits_K'])
        if self.blades_fed < self.blade_count and not self.frozen:
            self.shut_K, shut_J, unspent_J = self._after(self.shut_K, self.blade_count - self.blades_fed, 0.0, seconds, self.heat['freezes_K'])
            self.frozen = self.shut_K <= self.heat['freezes_K']
            radiated_J += shut_J - unspent_J
        self.given_J += heat_W*seconds
        self.radiated_J += radiated_J
        self.held_J += held_J

    def too_hot_for_the_engine(self):
        return self.blades_fed < self.blade_count and self.loop_K >= self.heat['highest_K'] - 2.0*LIMIT_REACHED_WITHIN_K

    def stop_a_blade(self):
        fed = self.blades_fed - 1
        shut = self.blade_count - self.blades_fed
        self.shut_K = (self.shut_K*shut + self.loop_K)/(shut + 1)
        self.blades_fed = fed

    def start_all_blades(self):
        share = self.blades_fed/self.blade_count
        self.loop_K = self.shut_K + (self.loop_K - self.shut_K)*share
        self.blades_fed = self.blade_count

    def unaccounted_J(self):
        return self.stored_J() - self.mixed_start_J - self.given_J - self.held_J + self.radiated_J


class VoyageFlight:
    def __init__(self, scenario, catalogue, hot_loop):
        self.scenario = scenario
        self.ship = scenario['ship']
        self.guidance = scenario['guidance']
        self.yard = scenario['yard']
        self.hot_loop = hot_loop
        self.c_m_s = scenario['constants']['c']
        self.gm = scenario['gm_m3_s2']
        self.tracks = Tracks(catalogue, scenario['epoch']['jd_tdb'])
        self.end_t = (scenario['end']['jd_tdb'] - scenario['epoch']['jd_tdb'])*DAY_S
        self.destinations = {d['id']: d for d in scenario['destinations']}
        self.sources = {body: gm for body, gm in self.gm.items() if body != 'SUN'}
        self.sources[EARTH_MOON] = self.gm['EARTH'] + self.gm['MOON']
        self.radii_m = {body: catalogue.bodies[{EARTH_MOON: 'EARTH', 'PLUTO_BARYCENTRE': 'PLUTO'}.get(body, body)]['radius_m']
                        for body in (*self.sources, 'SUN')}
        self.largest_radius_m = max(self.radii_m.values())
        off_axis = self.guidance['arrival_off_axis_deg']*(math.pi/180.0)
        self.sin_arrival, self.cos_arrival = math.sin(off_axis), math.cos(off_axis)
        self.turn_rate_rad_s = self.guidance['turn_rate_deg_s']*(math.pi/180.0)
        at = self.yard['phase_deg']*(math.pi/180.0)
        self.yard_x = [math.cos(at), math.sin(at), 0.0]
        self.yard_y = [-math.sin(at), math.cos(at), 0.0]
        self.yard_rate_rad_s = math.sqrt(self.gm['MOON']/math.pow(self.yard['orbit_radius_m'], 3.0))
        self.t = self.prev_t = 0.0
        self.s = self.yard_state(0.0) + [self.ship['m0_kg'], 0.0, 0.0]
        self.prev_s = list(self.s)
        self.target = ''
        self.cruise_m_s = self.leg_s = 0.0
        self.t_arrive = math.inf
        self.arrive_at, self.arrive_along = [0.0]*3, [0.0]*3
        self.engine_limit = self.engine_limit_in_step = 1.0
        self.burnt_kg = self.refilled_kg = 0.0
        self.log = []
        self.steps = 0
        self._moor()

    # ------------------------------------------------------------------------------------------------------------------------ state

    def record(self):
        return dict({k: getattr(self, k) for k in (*NUMBERS, *TEXTS)}, **{k: list(getattr(self, k)) for k in VECTORS},
                    hot_loop=self.hot_loop.record(), hot_loop_before_step=dict(self.hot_loop.before_step))

    def put_back(self, record):
        for k in (*NUMBERS, *TEXTS):
            setattr(self, k, record[k])
        for k in VECTORS:
            setattr(self, k, list(record[k]))
        self.hot_loop.put_back(record['hot_loop'])
        self.hot_loop.before_step = dict(record['hot_loop_before_step'])

    @property
    def thrust_n(self):
        return self.ship['thrust_n']*self.engine_limit

    @property
    def mdot_kg_s(self):
        return self.ship['mdot_kg_s']*self.engine_limit

    def engine_share(self):
        return self.last_thrust*self.engine_limit_in_step

    def _moor(self):
        self.phase = 'MOORED'
        self.port = 'LUNA_YARD'
        self.last_thrust = 0.0
        self.tug = [0.0, 0.0, 0.0]
        self._hold_bow(self.yard_y)

    def _hold_bow(self, direction):
        self.last_dir = self.turn_to = list(direction)
        self.turn_t1 = self.t

    def _push(self, accel_m_s2):
        self.tug = [accel_m_s2*x for x in self.yard_y]

    # ------------------------------------------------------------------------------------------------------------------- where things are

    def yard_state(self, t_s):
        out = self.tracks.state('MOON', t_s)
        c = math.cos(self.yard_rate_rad_s*t_s)*self.yard['orbit_radius_m']
        d = math.sin(self.yard_rate_rad_s*t_s)*self.yard['orbit_radius_m']
        for i in range(3):
            out[i] += c*self.yard_x[i] + d*self.yard_y[i]
            out[3 + i] += self.yard_rate_rad_s*(c*self.yard_y[i] - d*self.yard_x[i])
        return out

    def destination_state(self, place, t_s):
        d = self.destinations[place]
        if d['kind'] != 'POINT':
            return self.tracks.state(d['body'], t_s)
        lon, lat = d['longitude_deg']*(math.pi/180.0), d['latitude_deg']*(math.pi/180.0)
        far = d['distance_au']*self.scenario['constants']['au_m']
        return [far*math.cos(lat)*math.cos(lon), far*math.cos(lat)*math.sin(lon), far*math.sin(lat), 0.0, 0.0, 0.0]

    def _orbit_speed_m_s(self, place):
        d = self.destinations[place]
        return math.sqrt(self.gm.get(d['body'], 0.0)/d['radius_m']) if d['kind'] == 'ORBIT' else 0.0

    # --------------------------------------------------------------------------------------------------------------------------- physics

    def _survey(self):
        """Every body at the start of a step: which ones pull, how near the nearest is, and the gravity here."""
        x, y, z = self.s[:3]
        pair = self.tracks.place(EARTH_MOON, self.t)
        as_one = length((pair[0] - x, pair[1] - y, pair[2] - z)) > EARTH_MOON_AS_ONE_BEYOND_M
        self._seen = {}
        self._pulling = []
        self._nearest_m = length((x, y, z))
        for body, gm in self.sources.items():
            if body in (('EARTH', 'MOON') if as_one else (EARTH_MOON,)):
                continue
            place = self.tracks.place(body, self.t)
            d = length((place[0] - x, place[1] - y, place[2] - z))
            self._seen[body] = place
            self._nearest_m = min(self._nearest_m, d)
            if gm/(d*d) > FAINTEST_PULL_M_S2:
                self._pulling.append((body, gm))
        self._evaluate_gravity(self.t, x, y, z)

    def _evaluate_gravity(self, t_s, x, y, z):
        d2 = x*x + y*y + z*z
        d = math.sqrt(d2)
        gm_sun = self.gm['SUN']
        k = gm_sun/(d2*d)
        ax, ay, az = -k*x, -k*y, -k*z
        rate_sq = k
        phi = -gm_sun/d
        for body, gm in self._pulling:
            bx, by, bz = self.tracks.place(body, t_s)
            dx, dy, dz = x - bx, y - by, z - bz
            d2 = dx*dx + dy*dy + dz*dz
            d = math.sqrt(d2)
            k = gm/(d2*d)
            ax -= k*dx
            ay -= k*dy
            az -= k*dz
            rate_sq += k
            phi -= gm/d
        self._g = (ax + self.tug[0], ay + self.tug[1], az + self.tug[2])
        self._field_rate_sq = rate_sq
        self._potential = phi

    def _integrate(self, t_s, y, dt, u, share, engine_limit):
        """One Runge-Kutta-Nystroem step; the gravity at its start must be the last one evaluated."""
        x0, y0, z0, vx, vy, vz, mass = y[:7]
        ux, uy, uz = u
        half = 0.5*dt
        full_thrust_n = self.ship['thrust_n']*engine_limit
        flow = self.ship['mdot_kg_s']*engine_limit*share
        thrust_1 = full_thrust_n*share/mass
        thrust_2 = full_thrust_n*share/(mass - flow*half)
        thrust_3 = full_thrust_n*share/(mass - flow*dt)
        gx, gy, gz = self._g
        ax1, ay1, az1 = gx + thrust_1*ux, gy + thrust_1*uy, gz + thrust_1*uz
        phi_1 = self._potential
        q = 0.5*half*half
        self._evaluate_gravity(t_s + half, x0 + half*vx + q*ax1, y0 + half*vy + q*ay1, z0 + half*vz + q*az1)
        gx, gy, gz = self._g
        ax2, ay2, az2 = gx + thrust_2*ux, gy + thrust_2*uy, gz + thrust_2*uz
        phi_2 = self._potential
        q = 0.5*dt*dt
        self._evaluate_gravity(t_s + dt, x0 + dt*vx + q*ax2, y0 + dt*vy + q*ay2, z0 + dt*vz + q*az2)
        gx, gy, gz = self._g
        phi_3 = self._potential
        q1, q2 = dt*dt/6.0, dt*dt/3.0
        w1, w2 = dt/6.0, 2.0*dt/3.0
        vx3 = vx + w1*(ax1 + gx + thrust_3*ux) + w2*ax2
        vy3 = vy + w1*(ay1 + gy + thrust_3*uy) + w2*ay2
        vz3 = vz + w1*(az1 + gz + thrust_3*uz) + w2*az2
        vx2, vy2, vz2 = vx + 0.5*half*(ax1 + ax2), vy + 0.5*half*(ay1 + ay2), vz + 0.5*half*(az1 + az2)
        clock_1 = phi_1 - 0.5*(vx*vx + vy*vy + vz*vz)
        clock_2 = phi_2 - 0.5*(vx2*vx2 + vy2*vy2 + vz2*vz2)
        clock_3 = phi_3 - 0.5*(vx3*vx3 + vy3*vy3 + vz3*vz3)
        return [x0 + dt*vx + q1*ax1 + q2*ax2, y0 + dt*vy + q1*ay1 + q2*ay2, z0 + dt*vz + q1*az1 + q2*az2, vx3, vy3, vz3,
                mass - flow*dt, y[7] + w1*(thrust_1 + thrust_3) + w2*thrust_2,
                y[8] + dt + (w1*(clock_1 + clock_3) + w2*clock_2)/(self.c_m_s*self.c_m_s)]

    def step(self):
        """From one knot to the next; the next knot depends only on the state, never on who waits for it."""
        self.steps += 1
        self.engine_limit_in_step = self.engine_limit
        if self.phase in ('MOORED', 'LOST'):
            self._stand_still()
        else:
            self._fly()
        self.hot_loop.pass_time(self.engine_share(), self.t - self.prev_t)
        if self.hot_loop.too_hot_for_the_engine():
            self.engine_limit = min(self.engine_limit, self.hot_loop.engine_allowed())

    def _stand_still(self):
        self.prev_t, self.prev_s = self.t, self.s
        if self.phase == 'LOST':
            self.t = grid_after(self.t, STEP_S)
            return
        self.t = min(grid_after(self.t, MOORED_STRIDE_S), self.end_t)
        self.s = self._moored_state(self.t)

    def _moored_state(self, t_s):
        at = self.yard_state(t_s)
        clock_loss = (self.gm['SUN']/length(at) + 0.5*dot(at[3:], at[3:]))/(self.c_m_s*self.c_m_s)
        return at + [self.prev_s[6], self.prev_s[7], self.prev_s[8] + (t_s - self.prev_t)*(1.0 - clock_loss)]

    def _fly(self):
        self._survey()
        self._decide()
        knot = min(self._next_knot(), self.end_t, self.t + self.hot_loop.seconds_until_the_limit(
            self._command_thrust*self.engine_limit*self.hot_loop.heat['drive_W']))
        dt = knot - self.t
        thrust = 0.0 if self.s[6] - self.mdot_kg_s*dt <= self.ship['dry_kg'] else self._command_thrust
        if self.phase == 'BURN' and thrust > 0.0:
            thrust = min(thrust, self._gain_m_s/(self.thrust_n/self.s[6]*dt))
        if thrust > 0.0:
            thrust *= self._steer_no_faster_than_the_ship_turns(dt)
        if thrust > 0.0:
            self.last_dir = self._command_dir
            self.port = ''
        self.prev_t, self.prev_s = self.t, self.s
        self.s = self._integrate(self.t, self.s, dt, self.last_dir, thrust, self.engine_limit)
        self.t = knot
        self.last_thrust = thrust
        self.burnt_kg += self.mdot_kg_s*thrust*dt
        reach_m = length(minus(self.s, self.prev_s))
        if self._nearest_m <= 2.0*(reach_m + self.largest_radius_m) + SPEED_BEYOND_SUN_FRAME_M_S*dt:
            self._look_for_impact()

    def _steer_no_faster_than_the_ship_turns(self, dt):
        """Keeps the commanded direction within what the ship can turn in a step; returns the share of the thrust that still points as asked."""
        most = self.turn_rate_rad_s*dt
        asked = angle(self.last_dir, self._command_dir)
        if asked <= most:
            return 1.0
        self._command_dir = turned(self.last_dir, self._command_dir, most/asked)
        return max(0.0, math.cos(asked - most))

    def _next_knot(self):
        speed = length(self.s[3:6]) + SPEED_BEYOND_SUN_FRAME_M_S
        knot = grid_after(self.t, STEP_S)
        for stride in STRIDES_S:
            if (stride*stride*self._field_rate_sq <= STRIDE_MAX_FIELD_ANGLE_RAD*STRIDE_MAX_FIELD_ANGLE_RAD
                    and speed*stride <= STRIDE_MAX_SHARE_OF_DISTANCE*self._nearest_m and stride <= STRIDE_MAX_SHARE_OF_LEG*self._leg_left_s):
                knot = grid_after(self.t, stride)
                break
        return min(knot, self._event_t) if self._event_t > self.t else knot

    def _look_for_impact(self):
        for body, place in {**self._seen, 'SUN': (0.0, 0.0, 0.0)}.items():
            there = (0.0, 0.0, 0.0) if body == 'SUN' else self.tracks.place(body, self.t)
            if closest_on_line(minus(self.prev_s, place), minus(self.s, there)) < self.radii_m[body]:
                self.last_thrust = 0.0
                self._enter('LOST')
                return

    def cut_step(self, t_s):
        """Takes the step under way back and ends it at an earlier moment, flown as it was commanded."""
        if self.phase == 'LOST' or t_s <= self.prev_t or t_s >= self.t:
            return
        if self.phase == 'MOORED':
            self.s = self._moored_state(t_s)
        else:
            flow_kg_s = self.ship['mdot_kg_s']*self.engine_limit_in_step*self.last_thrust
            self.burnt_kg -= flow_kg_s*(self.t - t_s)
            self.t, self.s = self.prev_t, self.prev_s
            self._survey()
            self.s = self._integrate(self.prev_t, self.prev_s, t_s - self.prev_t, self.last_dir, self.last_thrust, self.engine_limit_in_step)
        self.t = t_s
        self.hot_loop.put_back(self.hot_loop.before_step)
        self.hot_loop.pass_time(self.engine_share(), self.t - self.prev_t)

    # -------------------------------------------------------------------------------------------------------------------------- guidance

    def _enter(self, phase):
        self.phase = phase
        self.log.append((self.t, phase))

    def _decide(self):
        act = {'TOW': self._tow, 'CLEAR': self._drift_clear, 'TURN': self._turn_to_burn, 'BURN': self._burn, 'COAST': self._coast,
               'FLIP': self._turn_to_brake, 'BRAKE': self._brake}
        for _ in UNDER_WAY:
            before = self.phase
            self._command_thrust = 0.0
            self._event_t = self._leg_left_s = math.inf
            act.get(before, lambda: None)()
            if self.phase == before:
                return

    def _tow(self):
        y = self.yard_state(self.t)
        speed = length(minus(self.s[3:6], y[3:6]))
        pull = self.yard['tug_force_n']/self.s[6]
        left = self.yard['tow_speed_m_s'] - speed
        done = left < 0.5*pull
        self._push(0.0 if done else pull)
        self._evaluate_gravity(self.t, *self.s[:3])
        if done:
            self._enter('CLEAR')
        else:
            self._event_t = self.t + math.ceil(left/pull)

    def _drift_clear(self):
        bow = unit(self._leg_now()['to_gain'])
        if not self.why_not_ignite(bow):
            self._turn(bow, 'TURN')

    def _turn(self, to, phase):
        self.turn_to = to
        self.turn_t1 = self.t + math.ceil(angle(self.last_dir, to)*(180.0/math.pi)/self.guidance['turn_rate_deg_s'])
        self._enter(phase)

    def _turn_is_over(self):
        if self.t < self.turn_t1:
            self._event_t = self.turn_t1
            return False
        self.last_dir = self.turn_to
        return True

    def _turn_to_burn(self):
        if self._turn_is_over():
            self._enter('BURN')

    def _turn_to_brake(self):
        if self._turn_is_over():
            self._plan_arrival()
            self._enter('BRAKE')

    def why_not_ignite(self, bow):
        """What keeps the main engine from lighting with the bow along this direction; '' when nothing does."""
        to_yard = minus(self.yard_state(self.t), self.s)
        yard_m = length(to_yard)
        if yard_m < self.yard['standoff_m']:
            return 'YARD_NEAR'
        plume = self.guidance['plume_half_angle_deg']*(math.pi/180.0)
        astern = [-x for x in bow]
        if yard_m < NEAR_BODY_M and angle(astern, to_yard) < plume:
            return 'YARD_IN_PLUME'
        for body, place in self._seen.items():
            to = minus(place, self.s)
            d = length(to)
            if d > NEAR_BODY_M:
                continue
            if body == 'MOON' and angle(astern, to) < plume + math.asin(min(1.0, self.radii_m[body]/d)):
                return 'MOON_IN_PLUME'
            if angle(bow, to) < math.asin(min(1.0, BURNING_CLEARANCE_RADII*self.radii_m[body]/d)):
                return f'{body}_AHEAD'
        return ''

    def _leg_now(self):
        leg = self._leg(self.target, self.leg_s)
        self.leg_s = self._leg_left_s = leg['time_s']
        return leg

    def _burn(self):
        leg = self._leg_now()
        if self._brake_due_s(leg) <= 0.0:
            self._turn([-x for x in unit(leg['closing'])], 'FLIP')
            return
        size = length(leg['to_gain'])
        if leg['peak_m_s'] >= leg['cap_m_s'] and size < 0.01*self.thrust_n/self.s[6]*STEP_S:
            self._enter('COAST')
            return
        self._command_dir = unit(leg['to_gain'])
        self._command_thrust = 1.0
        self._gain_m_s = size

    def _coast(self):
        leg = self._leg_now()
        wait_s = self._brake_due_s(leg)
        if wait_s <= 0.0:
            self._turn([-x for x in unit(leg['closing'])], 'FLIP')
        else:
            self._event_t = self.t + math.ceil(wait_s) if math.isfinite(wait_s) else math.inf

    def _brake_due_s(self, leg):
        """Seconds until the ship must turn round to stop in time at this speed."""
        c = leg['closing_m_s']
        if c <= 0.0:
            return math.inf
        accel = self.guidance['brake_share']*self.thrust_n/self.s[6]
        flip_s = math.ceil(180.0/self.guidance['turn_rate_deg_s']) + self.guidance['settle_s']
        return (leg['distance_m'] - c*c/(2.0*accel))/c - flip_s

    def _leg(self, place, guess_s=0.0):
        """The way still to go as the arrival point sees it: a straight line at a speed that gains on it, burn first, brake last. The arrival
        point stands on the near side of the body, off the line of approach."""
        x0, y0, z0, vx, vy, vz, mass = self.s[:7]
        d = self.destinations[place]
        accel = self.thrust_n/mass
        brake = (self.guidance['brake_share'] + PEAK_SPEED_BRAKE_SHARE_MARGIN)*accel
        radius = d['radius_m']
        speed_there = self._orbit_speed_m_s(place)
        body = self.destination_state(place, self.t)
        line = [body[0] - x0, body[1] - y0, body[2] - z0]
        distance = length(line)
        time_s = guess_s if guess_s > 0.0 else 2.0*math.sqrt(distance/accel)
        ux, uy, uz = unit(line)
        for k in range(LEG_ROUNDS):
            ends = min(self.t + time_s, self.end_t)
            bx, by, bz, bvx, bvy, bvz = self.destination_state(place, ends)
            at = along = (ux, uy, uz)
            if d['kind'] != 'POINT':
                on = -bx*ux + -by*uy + -bz*uz
                sx, sy, sz = unit((-bx - on*ux, -by - on*uy, -bz - on*uz))
                sin, cos = self.sin_arrival, self.cos_arrival
                at = (sin*sx - cos*ux, sin*sy - cos*uy, sin*sz - cos*uz)
                along = (cos*sx + sin*ux, cos*sy + sin*uy, cos*sz + sin*uz)
            cx, cy, cz = vx - bvx - speed_there*along[0], vy - bvy - speed_there*along[1], vz - bvz - speed_there*along[2]
            span = ends - self.t
            line = (bx + radius*at[0] - (vx - cx)*span - x0, by + radius*at[1] - (vy - cy)*span - y0, bz + radius*at[2] - (vz - cz)*span - z0)
            distance = length(line)
            ux, uy, uz = unit(line)
            c = cx*ux + cy*uy + cz*uz
            cap = max(self.cruise_m_s, c)
            peak = math.sqrt((2.0*distance + c*c/accel)/(1.0/accel + 1.0/brake)) if distance > 0.0 else 0.0
            speed = min(peak, cap)
            coast_m = max(0.0, distance - (speed*speed - c*c)/(2.0*accel) - speed*speed/(2.0*brake))
            next_s = abs(speed - c)/accel + speed/brake + coast_m/max(speed, 1.0)
            if abs(next_s - time_s) < 1.0 or k == LEG_ROUNDS - 1:
                return dict(distance_m=distance, closing=(cx, cy, cz), closing_m_s=c, peak_m_s=peak, cap_m_s=cap, speed_m_s=speed,
                            to_gain=(speed*ux - cx, speed*uy - cy, speed*uz - cz), time_s=next_s, at=at, along=along)
            time_s = next_s

    def arrives_s(self):
        """Mission time of the arrival if the ship flies on with the engine it has now; None when it is not bound for a place, or brakes at full
        thrust and will pass the point it braked for."""
        if not self.target:
            return None
        if self.phase == 'BRAKE':
            return self.t_arrive if self.last_thrust < 1.0 else None
        return self.t + self._leg(self.target, self.leg_s)['time_s']

    def _plan_arrival(self):
        leg = self._leg(self.target)
        self.arrive_at, self.arrive_along = list(leg['at']), list(leg['along'])
        self.t_arrive = self.t + math.ceil(2.0*leg['distance_m']/max(leg['closing_m_s'], 1.0))
        for _ in range(8):
            goal = self.arrival_goal(self.t_arrive)
            span = self.t_arrive - self.t
            line = [goal[i] - goal[3 + i]*span - self.s[i] for i in range(3)]
            closing = minus(self.s[3:6], goal[3:6])
            self.t_arrive = self.t + math.ceil(2.0*length(line)/max(length(closing), 1.0))

    def arrival_goal(self, t_s):
        goal = self.destination_state(self.target, t_s)
        radius, speed = self.destinations[self.target]['radius_m'], self._orbit_speed_m_s(self.target)
        return [goal[i] + radius*self.arrive_at[i] for i in range(3)] + [goal[3 + i] + speed*self.arrive_along[i] for i in range(3)]

    def _brake(self):
        left = self.t_arrive - self.t
        self._leg_left_s = left
        if left < 0.5:
            self._arrive_or_try_again()
            return
        self._event_t = min(self.t_arrive, self.t + LAST_STEPS_S) if left <= LAST_STEPS_FROM_S else self.t_arrive
        goal = self.arrival_goal(self.t_arrive)
        a = []
        for i in range(3):
            miss = goal[i] - (self.s[i] + self.s[3 + i]*left + 0.5*self._g[i]*left*left)
            miss_speed = goal[3 + i] - (self.s[3 + i] + self._g[i]*left)
            a.append(6.0*miss/(left*left) - 2.0*miss_speed/left)
        size = length(a)
        if size > 0.0:
            self._command_dir = unit(a)
            self._command_thrust = min(1.0, size*self.s[6]/self.thrust_n)

    def _arrive_or_try_again(self):
        goal = self.arrival_goal(self.t_arrive)
        off_m, off_m_s = length(minus(self.s, goal)), length(minus(self.s[3:6], goal[3:6]))
        missed = off_m > self.guidance['arrival_tolerance_m'] or off_m_s > self.guidance['arrival_tolerance_m_s']
        if missed and not self._orbit_is_safe():
            self._enter('CLEAR')
            return
        self._enter('PORT')
        self.port, self.target = self.target, ''
        self.last_thrust = 0.0

    def _orbit_is_safe(self):
        """Whether the ship, engine off, goes round the body it came for without coming near its surface or drifting far off."""
        d = self.destinations[self.target]
        if d['kind'] != 'ORBIT':
            return False
        there = self.destination_state(self.target, self.t)
        r, v = minus(self.s, there), minus(self.s[3:6], there[3:6])
        gm = self.gm[d['body']]
        energy = 0.5*dot(v, v) - gm/length(r)
        if energy >= 0.0:
            return False
        spin = cross(r, v)
        half_length = -gm/(2.0*energy)
        stretch = math.sqrt(max(0.0, 1.0 - dot(spin, spin)/(gm*half_length)))
        return half_length*(1.0 - stretch) > SAFE_ORBIT[0]*d['radius_m'] and half_length*(1.0 + stretch) < SAFE_ORBIT[1]*d['radius_m']

    # ------------------------------------------------------------------------------------------------------------------------- commands

    def speed_left_m_s(self):
        return self.ship['ve_m_s']*math.log(self.s[6]/self.ship['dry_kg'])

    def _cruise_for(self, place):
        """The fastest cruise that still leaves the propellant to come home or, on the way home, to stop; 0 when there is none."""
        share = 'homebound_propellant_share' if place == 'LUNA_YARD' else 'outbound_propellant_share'
        budget = self.speed_left_m_s()*self.guidance[share]
        before, speed = self.cruise_m_s, self.guidance['cruise_share_of_c']*self.c_m_s
        for _ in range(CRUISE_ROUNDS):
            self.cruise_m_s = speed
            leg = self._leg(place)
            self.cruise_m_s = before
            if length(leg['to_gain']) + leg['speed_m_s'] <= budget:
                return speed
            speed *= CRUISE_ROUND_SHARE
        return 0.0

    def _why_not_go(self, place):
        if self.phase == 'LOST':
            return 'LOST'
        if place == self.port and self.phase in STANDING:
            return 'HERE'
        cruise_m_s = self._cruise_for(place)
        if cruise_m_s <= 0.0:
            return 'PROPELLANT'
        before, self.cruise_m_s = self.cruise_m_s, cruise_m_s
        leg = self._leg(place)
        self.cruise_m_s = before
        arrives = self.t + leg['time_s']
        if arrives > self.end_t:
            return 'CATALOGUE_ENDS'
        to = self.destination_state(place, arrives)[:3]
        clearance_m = self.guidance['sun_clearance_au']*self.scenario['constants']['au_m']
        if closest_on_line(self.s[:3], to) < min(clearance_m, 0.99*min(length(self.s), length(to))):
            return 'SUN_IN_THE_WAY'
        return ''

    def go(self, place):
        """Sets the course from this knot on; returns why not, or ''. The runtime reckons the plan from the knot after its clock and cuts the step
        then; here the step has been cut before."""
        why = self._why_not_go(place)
        if why:
            return why
        if self.phase != 'MOORED':
            self._hold_bow(self.last_dir)
        self.cruise_m_s = self._cruise_for(place)
        self.target = place
        self.leg_s = 0.0
        if self.phase != 'TOW':
            self._enter('TOW' if self.phase == 'MOORED' else 'CLEAR')
        return ''

    def berth(self):
        """The tugs bring the ship from the holding orbit to its berth and the tanks are filled; the clock passes the time it takes."""
        if self.phase != 'PORT' or self.port != 'LUNA_YARD':
            return 'NOT_AT_THE_YARD'
        self.prev_t, self.prev_s = self.t, self.s
        self.t += self.yard['berthing_s']
        self.refilled_kg += self.ship['m0_kg'] - self.s[6]
        self.s = self.yard_state(self.t) + [self.ship['m0_kg'], self.s[7], self.s[8] + self.yard['berthing_s']]
        self._moor()
        self.log.append((self.t, 'MOORED'))
        self.hot_loop.pass_time(0.0, self.yard['berthing_s'])
        self.prev_t, self.prev_s = self.t, self.s
        return ''

    def unaccounted_kg(self):
        return self.s[6] - self.ship['m0_kg'] - self.refilled_kg + self.burnt_kg
