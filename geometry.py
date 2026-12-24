"""Offline joint limits and geometric checks from the DTU keyboard robot."""
import numpy as np

from kinematics import D1, A2, A4, fk, ik


LIMITS = np.array([[-90, 90], [-120, 120], [-140, 140], [-140, 140]])


def check_angles(q):
    if np.shape(q) != (4,) or not np.all((q >= LIMITS[:, 0]) & (q <= LIMITS[:, 1])):
        raise ValueError(f"Joint target outside the arm workspace: {q}")


def geometry(q, setup):
    tool = fk(q)[0]
    tip = tool[:3, 3]
    downward = float(np.clip(-tool[2, 0], -1, 1))
    # Lowest edge of a cylinder bounding the housing behind the tip.
    back = setup["camera_gap"] if downward >= 0 else A4
    edge = tip[2] + back * downward - setup["camera_radius"] * np.sqrt(1 - downward**2)
    elbow = D1 + A2 * np.cos(np.radians(q[1]))
    wrist = tip[2] + A4 * downward
    return tip, min(edge, wrist, elbow)


def key_poses(xy, z, setup):
    for pitch in (-180, -175, -170):
        try:
            hover = ik(*xy, z + 20, pitch_deg=pitch)
            bottom = ik(*xy, z - setup["travel"] - 1.5, pitch_deg=pitch)
            check_angles(hover)
            check_angles(bottom)
            if geometry(bottom, setup)[1] >= setup["surface_z"] + 2:
                return hover, bottom
        except ValueError:
            continue
    raise ValueError(f"Cannot reach this key at {xy.round(1)} mm. Move the keyboard closer.")


def check_segment(start, goal, kind, setup):
    tip, housing = geometry(start, setup)
    last_z = tip[2]
    if kind == "travel":
        floor = setup["surface_z"] + 5
    elif kind == "press":
        floor = geometry(goal, setup)[0][2] - 1.0
    else:
        floor = min(tip[2], setup["surface_z"] + 5) - 0.8
    body_floor = setup["surface_z"] + 2
    if kind == "lift":
        body_floor = min(housing - 0.8, body_floor)

    def check(q):
        point, body = geometry(q, setup)
        if point[2] < floor or body < body_floor:
            raise ValueError(f"{kind}: insufficient clearance, tip Z {point[2]:.1f}, housing/link Z {body:.1f}.")
        return point

    # Sample the joint-space segment at intervals of at most one degree.
    check_angles(goal)
    steps = max(2, int(np.ceil(np.max(np.abs(goal - start)))) + 1)
    for q in np.linspace(start, goal, steps):
        point = check(q)
        if kind == "lift" and point[2] < last_z - 0.8:
            raise ValueError("Initial lift would first dip towards the keyboard.")
        last_z = max(last_z, point[2])

    return check
