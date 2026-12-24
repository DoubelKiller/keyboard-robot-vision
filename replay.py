"""Estimate key locations and check planned movements from two saved images."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path

import cv2
import numpy as np

from geometry import check_segment, key_poses
from keyboard import locate

ROOT = Path(__file__).resolve().parent
TEXT = "hello world"
KEYS = tuple(dict.fromkeys(TEXT.upper()))
FRAMES = [ROOT / "examples" / f"keyboard_{tag}.png" for tag in ("before", "after")]


@dataclass
class FramePlan:
    inliers: int
    rms_mm: float
    targets: dict
    poses: dict


def read_setup():
    return json.loads((ROOT / "setup.json").read_text(encoding="utf-8"))


def estimate(frame, setup):
    """Reuse the original nominal exposure pose and plan all 11 characters."""
    xy, count, rms = locate(frame, setup["home"], setup)
    samples = setup["surface_samples"]
    poses = {}
    for key in KEYS:
        # Interpolate height from five measured key surfaces. Only XY comes
        # from the photograph, so the desk and mount must stay fixed.
        distances = np.array([np.linalg.norm(xy[key] - xy[k]) for k in samples])
        weights = 1 / np.maximum(distances, 1e-3) ** 2
        height = np.average(list(samples.values()), weights=weights)
        poses[key] = key_poses(xy[key], float(height), setup)

    current = home = np.asarray(setup["home"])
    for key in TEXT.upper():
        hover, bottom = poses[key]
        check_segment(current, hover, "travel", setup)
        check_segment(hover, bottom, "press", setup)
        check_segment(bottom, hover, "lift", setup)
        current = hover
    check_segment(current, home, "travel", setup)
    return FramePlan(count, float(rms), {k: xy[k] for k in KEYS}, poses)


def replay(path):
    frame = cv2.imread(str(path))
    if frame is None:
        raise ValueError(f"Cannot open image {path}")
    return estimate(frame, read_setup())


def displacement(a, b):
    return {k: float(np.linalg.norm(b.targets[k] - a.targets[k])) for k in KEYS}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, help="replay only one calibrated 640 x 480 frame")
    args = parser.parse_args()
    paths = [args.image] if args.image else FRAMES
    plans = []
    for path in paths:
        try:
            plan = replay(path)
        except (OSError, ValueError, RuntimeError) as err:
            parser.error(str(err))
        plans.append(plan)
        print(f"{path.name} | {plan.inliers} inliers | grid RMS {plan.rms_mm:.2f} mm")
        print(f"  {len(TEXT) * 3 + 1} joint-space segments passed the model checks")
    print()
    if len(plans) == 1:
        print("Key        X (mm)     Y (mm)    Hover joint angles (deg)")
        for k, point in plans[0].targets.items():
            angles = " ".join(f"{angle:8.2f}" for angle in plans[0].poses[k][0])
            print(f"{k.strip() or 'SPACE':<6} {point[0]:10.2f} {point[1]:10.2f}   {angles}")
        return
    print("Key      Before X   Before Y    After X    After Y    Shift (mm)")
    for k, distance in displacement(*plans).items():
        xy = " ".join(f"{v:10.2f}" for plan in plans for v in plan.targets[k])
        print(f"{k.strip() or 'SPACE':<6} {xy}    {distance:10.2f}")
    print("All distances in mm. The reference move was 20 mm. These frames also informed calibration.")


if __name__ == "__main__":
    main()
