"""Suit hulls, a jointed shirt-sleeve body and conservative clearances for the suit-room study.

Body frame as in references/p1_eva_envelopes.json: x across, -y the way the wearer faces, z from the feet to the head, metres.
A clearance is never overstated: hulls are separated along their own face planes only, which reads short at edges and corners.
"""
import json
import math
import os
from pathlib import Path

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
PASS_CLEARANCE_M = 0.05
STATURE_M = 1.77
CAPSULE_SAMPLE_M = 0.04
MODULE_SIZE_M = (0.43, 0.155, 0.60)
OPENING_CENTRE_M = (0.0, 0.16, 1.265)
OPENING_HALF_M = (0.215, 0.30)
SEGMENT_M = dict(torso=0.47, neck=0.20, thigh=0.44, shin=0.41, foot=0.16, upper_arm=0.28, forearm=0.33)
RADIUS_M = dict(head=0.105, torso=0.115, shoulders=0.06, thigh=0.08, shin=0.06, foot=0.045, arm=0.05)
HALF_WIDTH_M = dict(torso=0.095, shoulders=0.17, hips=0.09)


class Hull:
    def __init__(self, verts, planes):
        self.verts = np.asarray(verts, float)
        self.normals = np.asarray(planes, float)[:, :3]
        self.offsets = np.asarray(planes, float)[:, 3]

    def placed(self, yaw_deg, position):
        c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
        turn = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        normals = self.normals @ turn
        shift = np.asarray(position, float)
        return Hull(self.verts @ turn + shift, np.column_stack([normals, self.offsets + normals @ shift]))

    def distance_to_points(self, points):
        return (points @ self.normals.T - self.offsets).max(1)

    def distance_to_hull(self, other):
        ours = (other.verts @ self.normals.T - self.offsets).min(0).max()
        theirs = (self.verts @ other.normals.T - other.offsets).min(0).max()
        return max(ours, theirs)


def box(corner, along, depth, size):
    along, depth = np.asarray(along, float), np.asarray(depth, float)
    up = np.array([0.0, 0.0, 1.0])
    axes, corner = (along, depth, up), np.asarray(corner, float)
    verts = [corner + i*size[0]*along + j*size[1]*depth + k*size[2]*up for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    planes = [[*a, a @ corner + n] for a, n in zip(axes, size)] + [[*(-a), -(a @ corner)] for a in axes]
    return Hull(verts, planes)


def open_module(angle_deg):
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    hinge = (-OPENING_HALF_M[0], OPENING_CENTRE_M[1], OPENING_CENTRE_M[2] - OPENING_HALF_M[1])
    return box(hinge, (c, s, 0), (-s, c, 0), MODULE_SIZE_M)


def envelopes():
    variants = json.loads((ROOT/'references/p1_eva_envelopes.json').read_text())['variants']
    return {who: {pose: Hull(h['verts'], h['planes']) for pose, h in poses.items() if 'planes' in h} for who, poses in variants.items()}


def two_link_elbow(shoulder, hand, bend):
    reach = hand - shoulder
    span = min(np.linalg.norm(reach), 0.999*(SEGMENT_M['upper_arm'] + SEGMENT_M['forearm']))
    direction = reach/np.linalg.norm(reach)
    a, b = SEGMENT_M['upper_arm'], SEGMENT_M['forearm']
    along = (a*a - b*b + span*span)/(2*span)
    side = bend - (bend @ direction)*direction
    return shoulder + along*direction + math.sqrt(max(a*a - along*along, 0))*side/np.linalg.norm(side), shoulder + span*direction


def body_capsules(pose, scale=1.0):
    """Capsules (start, end, radius) of a body; angles in degrees from the upright, positive backwards for torso and head, forwards for legs."""
    lean, nod, thigh, knee, pointed = (math.radians(pose[k]) for k in ('lean', 'nod', 'thigh', 'knee', 'pointed'))
    pelvis = np.array([0.0, pose['pelvis'][0], pose['pelvis'][1]])
    towards = lambda angle: np.array([0.0, math.sin(angle), math.cos(angle)])
    shoulder = pelvis + SEGMENT_M['torso']*towards(lean)
    head = shoulder + SEGMENT_M['neck']*towards(-nod)
    parts = [(head, head + 0.04*towards(-nod), RADIUS_M['head'])]
    parts.append((shoulder - [HALF_WIDTH_M['shoulders'], 0, 0], shoulder + [HALF_WIDTH_M['shoulders'], 0, 0], RADIUS_M['shoulders']))
    for side in (-1, 1):
        across = lambda half: np.array([side*half, 0.0, 0.0])
        parts.append((pelvis + across(HALF_WIDTH_M['torso']), shoulder - 0.05*towards(lean) + across(HALF_WIDTH_M['torso']), RADIUS_M['torso']))
        hip = pelvis + across(HALF_WIDTH_M['hips'])
        knee_point = hip - SEGMENT_M['thigh']*towards(thigh)
        ankle = knee_point - SEGMENT_M['shin']*towards(thigh - knee)
        toe = ankle - SEGMENT_M['foot']*np.array([0.0, math.cos(thigh - knee - pointed), -math.sin(thigh - knee - pointed)])
        parts += [(hip, knee_point, RADIUS_M['thigh']), (knee_point, ankle, RADIUS_M['shin']), (ankle, toe, RADIUS_M['foot'])]
        shoulder_end = shoulder + across(HALF_WIDTH_M['shoulders'])
        hand = np.array([side*pose['hand'][0], pose['hand'][1], pose['hand'][2]])
        elbow, hand = two_link_elbow(shoulder_end, hand, np.array([0.1*side, 0.3, -1.0]))
        parts += [(shoulder_end, elbow, RADIUS_M['arm']), (elbow, hand, RADIUS_M['arm'])]
    foot_level = np.array([0.0, 0.0, OPENING_CENTRE_M[2]])
    return [((a - foot_level)*scale + foot_level, (b - foot_level)*scale + foot_level, r*scale) for a, b, r in parts]


def capsule_points(capsules):
    points, radii = [], []
    for a, b, r in capsules:
        n = max(2, math.ceil(np.linalg.norm(b - a)/CAPSULE_SAMPLE_M) + 1)
        points.append(a + np.linspace(0, 1, n)[:, None]*(b - a))
        radii.append(np.full(n, r))
    return np.concatenate(points), np.concatenate(radii)


KEYFRAMES = (
    dict(step='floating behind the suit', pelvis=(0.74, 0.95), lean=0, nod=0, thigh=0, knee=0, pointed=0, hand=(0.18, 0.46, 1.25)),
    dict(step='knees drawn up', pelvis=(0.95, 1.18), lean=8, nod=5, thigh=95, knee=115, pointed=20, hand=(0.18, 0.50, 1.90)),
    dict(step='knees up, feet at the opening', pelvis=(0.90, 1.28), lean=12, nod=10, thigh=100, knee=60, pointed=60, hand=(0.18, 0.50, 1.90)),
    dict(step='feet through', pelvis=(0.64, 1.29), lean=14, nod=10, thigh=97, knee=78, pointed=50, hand=(0.18, 0.42, 1.90)),
    dict(step='seated on the lower edge', pelvis=(0.30, 1.16), lean=16, nod=15, thigh=62, knee=78, pointed=45, hand=(0.18, 0.30, 1.80)),
    dict(step='head ducked under the upper edge', pelvis=(0.05, 0.98), lean=35, nod=80, thigh=8, knee=14, pointed=10, hand=(0.14, -0.10, 1.25)),
    dict(step='shoulders in', pelvis=(-0.01, 0.94), lean=9, nod=40, thigh=0, knee=0, pointed=0, hand=(0.20, -0.16, 1.15)),
    dict(step='standing in the suit', pelvis=(-0.01, 0.95), lean=0, nod=5, thigh=0, knee=0, pointed=0, hand=(0.28, -0.05, 0.95)),
)


def donning_poses(steps_between=5):
    poses = []
    for a, b in zip(KEYFRAMES, KEYFRAMES[1:]):
        for t in np.linspace(0, 1, steps_between, endpoint=False):
            blend = lambda k: tuple(np.array(a[k])*(1-t) + np.array(b[k])*t) if isinstance(a[k], tuple) else a[k]*(1-t) + b[k]*t
            poses.append(dict(step=a['step'], **{k: blend(k) for k in ('pelvis', 'lean', 'nod', 'thigh', 'knee', 'pointed', 'hand')}))
    return poses + [KEYFRAMES[-1]]


def opening_margin(capsules):
    """Room left between the opening's rim and the body parts crossing its plane, and the part that crosses worst."""
    worst = (math.inf, None)
    for index, (a, b, r) in enumerate(capsules):
        ya, yb = a[1] - OPENING_CENTRE_M[1], b[1] - OPENING_CENTRE_M[1]
        if ya*yb > 0:
            continue
        crossing = a + (b - a)*(ya/(ya - yb) if ya != yb else 0.5)
        across = OPENING_HALF_M[0] - abs(crossing[0]) - r
        along = OPENING_HALF_M[1] - abs(crossing[2] - OPENING_CENTRE_M[2]) - r
        worst = min(worst, (min(across, along), index))
    return worst
