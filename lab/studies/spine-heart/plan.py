"""The spine plan in the ship of today: every position and clear size in metres, x to the bow, r from the ship's axis, angles from port toward dorsal.

The first groups repeat the built ship; GALLERY, LOCK, TRUNK_DOOR, AIRLOCK_OPENING and FURNITURE are this study's proposal (PROTOTYPE).
"""
TRUNK = dict(clear_radius_m=0.80, skin_radius_m=0.95, aft_x_m=60.606, forward_x_m=101.456, hatch_x_m=(64.781, 71.256, 79.106), hatch_clear_m=1.10)
REFUGE = dict(aft_x_m=73.356, forward_x_m=75.756, shell_end_x_m=75.956, inner_radius_m=1.10, outer_radius_m=2.89, shell_m=0.20,
              port_x_m=74.556, port_azimuth_deg=0.0, port_clear_m=0.90, seats_deg=tuple(15 + 30*k for k in range(12)), seat_body_radius_m=2.45)
STOREROOM = dict(aft_x_m=76.656, forward_x_m=79.056, inner_radius_m=1.65, outer_radius_m=4.15, port_x_m=77.106, azimuth_deg=35.0, port_clear_m=0.90)
AIRLOCK = dict(x_m=100.856, azimuth_deg=50.0, clear_radius_m=1.02, inner_radius_m=1.35, outer_radius_m=6.62, opening_clear_m=0.90)
SUIT_ROOM = dict(aft_x_m=103.10, axis_yz_m=(2.27, 1.31), clear_radius_m=1.35, lock_passage_radius_m=2.7, lock_passage_clear_m=1.10, trunk_passage_clear_m=0.75,
                 trunk_passage_m=((100.95, 0.89, -0.32), (101.2, 2.5, -0.2), (102.82, 2.20, 1.41)))
SHELTER_FRAME = dict(spoke_x_m=74.406, spokes_deg=tuple(30 + 60*k for k in range(6)), link_x_m=76.006, links_deg=tuple(15*k for k in range(24)), tube_radius_m=0.30)

GALLERY = dict(azimuth_deg=120.0, door_radius_m=2.0, clear_m=1.20, angle_deg=30.0, bend_x_m=80.48, meets_trunk_x_m=82.30)
LOCK = dict(clear_m=1.70, door_clear_m=1.20, leaf_m=1.30, aft_x_m=76.05, forward_x_m=78.65, length_m=2.60, vestibule_end_x_m=80.10)
TRUNK_DOOR = dict(leaf_m=1.00, seat_radius_m=1.15)
AIRLOCK_OPENING = dict(x_m=100.756, clear_m=1.10)
FURNITURE_BOX = dict(width_m=1.00, inner_radius_m=1.35, outer_radius_m=1.95, depth_m=0.33)
FURNITURE = {
    'air unit': ('aft', 60.0), 'bottles': ('aft', 120.0), 'toilet behind a screen': ('aft', 300.0),
    'food, first half': ('aft', 0.0), 'food, second half': ('forward', 0.0), 'water': ('forward', 300.0),
}
FURNITURE_BUILT = {
    'service rack, aft': ('aft', 180.0), 'service rack, forward': ('forward', 180.0),
    'energy store, aft': ('aft', 240.0), 'energy store, forward': ('forward', 240.0),
}
