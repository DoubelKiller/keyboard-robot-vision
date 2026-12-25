"""Generate an SVG annotation layer in the camera's native 640 x 480 pixels."""
import argparse

import cv2
import numpy as np

from keyboard import locate
from kinematics import fk
from replay import FRAMES, KEYS, read_setup
from vision import recognize_keys


def project_targets(xy, setup):
    """Project millimetres on the desk plane back into the home camera."""
    home = setup["home"]
    view = min(setup["views"], key=lambda v: np.linalg.norm(np.subtract(v["joints"], home)))
    camera_to_base = fk(home)[1]
    projection = np.asarray(view["projection"]) @ np.linalg.inv(camera_to_base)[:3]
    for key in KEYS:
        p = projection @ [*xy[key], setup["surface_z"], 1]
        yield key, p[:2] / p[2]


def annotations(path):
    frame = cv2.imread(str(path))
    setup = read_setup()
    observed = recognize_keys(frame)
    fitted, _, _ = locate(frame, setup["home"], setup)
    layer = ['<svg xmlns="http://www.w3.org/2000/svg" width="640" height="480">',
             '<title>Letter detections and inferred typing targets</title>']
    for x, y in observed.values():
        # Mark the observed glyph centre, before the metric rigid fit.
        corners = 'M-10 -22h-12v12 M10 -22h12v12 M-22 10v12h12 M22 10v12h-12'
        layer.append(f'<g transform="translate({x:.2f} {y:.2f})" fill="none" stroke-linecap="round">')
        for color, width in [("#07212e", 6), ("#54ffdc", 3.5)]:
            layer.append(f'<path d="{corners}" stroke="{color}" stroke-width="{width}"/>')
        layer.append('</g>')

    for key, (x, y) in project_targets(fitted, setup):
        if key in observed:
            continue
        layer.append(f'<g transform="translate({x:.2f} {y:.2f})" stroke="#ffc868" '
                     'stroke-width="3" fill="#0b2032" font-family="DejaVu Sans, sans-serif" '
                     'text-anchor="middle" font-weight="bold">')
        if y < 22:
            # At the crop boundary the arrow tip points to the projected centre.
            layer.extend(['<path d="M0 0 L-7 10 H7 Z" fill="#ffc868" stroke="none"/>',
                          '<rect x="-18" y="12" width="36" height="34" rx="8"/>',
                          f'<text y="36" font-size="21" fill="#ffc868" stroke="none">{key}</text>'])
        elif key == " ":
            layer.extend(['<rect x="-53" y="-19" width="106" height="38" rx="12"/>',
                          '<text y="7" font-size="19" fill="#ffc868" stroke="none">SPACE</text>'])
        else:
            layer.extend(['<circle r="23" stroke="#102333" stroke-width="5" fill="none"/>',
                          '<circle r="23" stroke-width="3.5" stroke-dasharray="12 6" fill="none"/>'])
        layer.append('</g>')
    return '\n'.join(layer + ['</svg>'])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("view", choices=["before", "after"])
    args = parser.parse_args()
    print(annotations(FRAMES[0 if args.view == "before" else 1]))
