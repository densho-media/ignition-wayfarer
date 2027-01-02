"""One HOT radiator blade for the viewer's inspection (#247): its seven H6a sections, the lithium's drawn route and what the ship's heat
budget says when one section is shut off. Everything is read from the generators' own inputs; nothing here places geometry."""
import architecture
import operating_point
import ship_record
import thermal_geometry

PAIR_SIDES = (('A', -1), ('B', 1))
HEADER_LIFT_M = thermal_geometry.FEED_TRUNK_V
HEADER_OFFSET_M = thermal_geometry.FEED_TRUNK_Z


def section_spans(s):
    h6a = architecture.config(s)['radiators']['h6a']; shift = architecture.dx(s)
    aft, front = h6a['x']; count = len(h6a['branches_x']); length = (front-aft)/count
    spans = [dict(id=f'S{k+1}', x=[aft+k*length+shift, aft+(k+1)*length+shift], branch_x=x+shift) for k, x in enumerate(h6a['branches_x'])]
    s0 = h6a['aft_section']
    return [dict(id=s0['id'], x=[s0['x'][0]+shift, s0['x'][1]+shift], branch_x=s0['stations']['branch_x']+shift)]+spans


def clipped_to_span(polygon, x0, x1):
    for limit, keep in ((x0, 1), (x1, -1)):
        kept = []
        for p, q in zip(polygon, polygon[1:]+polygon[:1]):
            inside_p, inside_q = keep*(p[0]-limit) >= 0, keep*(q[0]-limit) >= 0
            if inside_p:
                kept.append(p)
            if inside_p != inside_q:
                share = (limit-p[0])/(q[0]-p[0]); kept.append((limit, p[1]+share*(q[1]-p[1])))
        polygon = kept
        if not polygon:
            break
    return polygon


def cell_polygons(s):
    """The emitting cells of one blade as (ship x, radius) polygons, the aft-outer cut included."""
    blade = thermal_geometry.blade_of(s); cells = thermal_geometry.chamfer_cells(s)['cells']
    return [[thermal_geometry.point(blade, u, v) for u, v in polygon] for polygon in cells.values() if polygon]


def section_areas_m2(s):
    polygons = cell_polygons(s)
    return [sum(thermal_geometry.poly_area(part) for part in (clipped_to_span(p, *span['x']) for p in polygons) if len(part) > 2)
            for span in section_spans(s)]


def with_section_shut(burn, temperature_K, share):
    """The drive's planned part of the HOT rejection scales with the area still fed; what is left over goes to a cooler drive or a hotter sheet."""
    limit_W = burn['hot_budget_W']*(1-share); heat_W = burn['peak_absorbed_heat_W']
    return dict(limit_W=limit_W, drive_share=min(1.0, limit_W/heat_W), sheet_K=temperature_K*max(1.0, heat_W/limit_W)**0.25)


def web(s):
    s = ship_record.flown(s); radiators = s['radiators']; h6a = architecture.config(s)['radiators']['h6a']; azimuths_deg = architecture.blades(s)
    burn = operating_point.burn(s); temperature_K = radiators['temperature']['value']; areas_m2 = section_areas_m2(s)
    blade = thermal_geometry.blade_of(s); every_blade_m2 = len(azimuths_deg)*thermal_geometry.emitting_planform(s)
    trunks = {(t['pair'], t['leg']): t for t in h6a['trunks']}; lift_m = h6a['r_outer_m']; header_r = blade['root_radius_m']+HEADER_LIFT_M
    route = [dict(pair=pair, supply=[trunks[pair, 'Supply'][k] for k in 'ut'], back=[trunks[pair, 'Return'][k] for k in 'ut'],
                  branch=[[trunks[pair, 'Supply']['u'], trunks[pair, 'Supply']['t']+lift_m], [header_r, side*HEADER_OFFSET_M]])
             for pair, side in PAIR_SIDES]
    sections = []
    for span, area_m2 in zip(section_spans(s), areas_m2):
        share = area_m2/every_blade_m2
        sections.append(dict(span, share=share, shut=with_section_shut(burn, temperature_K, share)))
    return dict(status='PROTOTYPE', blades=[dict(number=k+1, azimuth_deg=a) for k, a in enumerate(azimuths_deg)],
                hot_x=[blade['aft_x_m'], blade['front_x_m']], root_r=blade['root_radius_m'], cut_m=thermal_geometry.chamfer(s)['a'], outer_r=blade['outer_radius_m'],
                sections=sections, route=route, parts=service_parts(s),
                heat=dict(drive_W=burn['peak_absorbed_heat_W'], limit_W=burn['hot_budget_W'], sheet_K=temperature_K))


def service_parts(s):
    """The component names of the hardware a crew or a robot works on; {az} is the blade's azimuth and {section} S0 to S6."""
    section = 'Arch_H6A_{az}_{section}_'; aft = 'Arch_H6A_{az}_Aft_'
    return dict(valves=[section+f'Valve{pair}{end}' for pair, _ in PAIR_SIDES for end in (1, 2)], cross_feed=[section+'CrossFeedValve'],
                port=[section+'Inspection'], pumps=[aft+f'Pump{pair}' for pair, _ in PAIR_SIDES], column=['Arch_H6a_Trunk_Column_{az}'],
                branches=['Arch_H6a_Branches_{az}'], manifolds=['Arch_Hot_Fin_Manifolds_{az}'], unions=['RAD.FRAME.UNIONS'])


def named_parts(data):
    """Every component name service_parts stands for, so the export can refuse a model that lost one."""
    return {pattern.format(az=f"{b['azimuth_deg']:.0f}", section=q['id']) for patterns in data['parts'].values() for pattern in patterns
            for b in data['blades'] for q in data['sections']}
