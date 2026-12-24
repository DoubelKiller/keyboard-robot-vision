"""Generate paired base-frame plots from a fresh run of the two pictures."""
from pathlib import Path
from replay import FRAMES, displacement, replay


def render(before, after):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="396" viewBox="0 0 1000 396">',
        '<title>Eight estimated targets for hello world in the robot base frame</title>',
        '<rect width="1000" height="396" rx="14" fill="#0b2032"/>',
        '<g font-family="DejaVu Sans,Arial,sans-serif" text-anchor="middle" fill="#d3e2ec">',
    ]

    def text(x, y, label, size=14, color="#b4cadb", weight=400, anchor="middle"):
        svg.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{color}" '
                   f'font-weight="{weight}" text-anchor="{anchor}">{label}</text>')

    for i, plan in enumerate((before, after)):
        x0 = 66 + i * 492
        color = ("#8fcafa", "#77e9c7")[i]
        text(x0, 37, ("Before", "After")[i], 22, color, 700, "start")
        # In this overhead view X points up, Y to the left.
        def project(x, y):
            return x0 + (60 - y) * 2.5, 308 - (x - 75) * 2.5

        for x in range(80, 161, 20):
            _, y = project(x, 0)
            svg.append(f'<path d="M{x0} {y}h400" stroke="#294154"/>')
            text(x0 - 11, y + 5, x, anchor="end")
        for y in range(60, -101, -20):
            x, _ = project(0, y)
            svg.append(f'<path d="M{x} 58v250" stroke="#294154"/>')
            text(x, 334, y)
        text(x0 + 200, 371, "Base Y (mm)", 15)
        text(x0 - 11, 58, "X (mm)", 13, anchor="end")
        if i:
            a, b = project(*before.targets["H"])
            c, d = project(*after.targets["H"])
            svg.append(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="13" fill="none" '
                       'stroke="#8fcafa" stroke-width="2" stroke-dasharray="4 3"/>')
            svg.append(f'<path d="M{a:.2f} {b-13:.2f}L{c:.2f} {d+14:.2f}" '
                       'stroke="#fbbc73" stroke-width="2"/>')
            text(c + 10, d + 31, f'{displacement(before, after)["H"]:.2f} mm', 14,
                 "#fbbc73", 700, "start")
        for key, xy in plan.targets.items():
            x, y = project(*xy)
            width = 70 if key == " " else 27
            fill = "#fbbc73" if key == "H" else color
            svg.append(f'<rect x="{x-width/2:.2f}" y="{y-13.5:.2f}" width="{width}" '
                       f'height="27" rx="6" fill="{fill}"/>')
            text(x, y+5, key.strip() or "SPACE", 14, "#0b2032", 700)
    svg.extend(["</g>", "</svg>"])
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    target = Path(__file__).with_name("examples") / "targets.svg"
    target.write_text(render(*(replay(p) for p in FRAMES)), encoding="utf-8")
