#!/usr/bin/env python3
"""
Generate 3D STEP model for Nordic CSP-61 (nRF54LM20A/B-CAAA) WLCSP package.

Package dimensions from datasheet (nominal):
  D  = 3.017 mm  (body length, X)
  E  = 2.4313 mm (body width, Y)
  A  = 0.4316 mm (total height)
  A1 = 0.0916 mm (standoff / body-board separation, nominal from min/max avg)
  b  = 0.2 mm    (ball diameter, nominal)
  e  = 0.325 mm  (pitch)

Ball layout: 10x8 grid label (9x7 regular + 2 off-grid), 61 balls total.
Ball positions are taken directly from the KiCad footprint (origin at footprint center).

Usage:
  conda activate cadquery
  python generate_csp61_3d.py [output_dir]
"""

import sys
from pathlib import Path

import cadquery as cq

# Package dimensions (mm), nominal values from datasheet
D = 3.017       # body length (X)
E = 2.4313      # body width (Y)
A = 0.4316      # total height
A1 = 0.1        # standoff (body-board separation)
b = 0.2         # ball diameter
e = 0.325       # pitch (for reference)

# Pin 1 indicator
fp_r = 0.15     # indicator radius
fp_d = 0.08     # distance from edge
fp_z = 0.01     # depth

# All 61 ball positions from KiCad footprint (X, Y) with footprint origin at center.
# KiCad Y-axis is inverted vs 3D (positive = down in KiCad), so we negate Y.
BALL_POSITIONS = [
    # Row A
    (-1.300, 0.945),
    (-0.975, 0.945),
    (-0.650, 0.945),
    (-0.325, 0.945),
    ( 0.000, 0.945),
    ( 0.325, 0.945),
    ( 0.650, 0.945),
    ( 0.975, 0.945),
    ( 1.300, 0.945),
    # Row B
    (-0.975, 0.620),
    (-0.650, 0.620),
    (-0.325, 0.620),
    ( 0.000, 0.620),
    ( 0.325, 0.620),
    ( 0.650, 0.620),
    ( 0.975, 0.620),
    ( 1.300, 0.620),
    # Row C (off-grid, only C1)
    (-1.300, 0.365),
    # Row D (D3 is off-grid)
    (-0.910, 0.295),   # D3 off-grid
    (-0.325, 0.295),
    ( 0.000, 0.295),
    ( 0.325, 0.295),
    ( 0.650, 0.295),
    ( 0.975, 0.295),
    ( 1.300, 0.295),
    # Row E
    (-1.300, -0.030),
    (-0.975, -0.030),
    (-0.650, -0.030),
    (-0.325, -0.030),
    ( 0.000, -0.030),
    ( 0.325, -0.030),
    ( 0.650, -0.030),
    ( 0.975, -0.030),
    ( 1.300, -0.030),
    # Row F
    (-1.300, -0.355),
    (-0.975, -0.355),
    (-0.650, -0.355),
    (-0.325, -0.355),
    ( 0.000, -0.355),
    ( 0.325, -0.355),
    ( 0.650, -0.355),
    ( 0.975, -0.355),
    ( 1.300, -0.355),
    # Row G
    (-1.300, -0.680),
    (-0.975, -0.680),
    (-0.650, -0.680),
    (-0.325, -0.680),
    ( 0.000, -0.680),
    ( 0.325, -0.680),
    ( 0.650, -0.680),
    ( 0.975, -0.680),
    ( 1.300, -0.680),
    # Row H
    (-1.300, -1.005),
    (-0.975, -1.005),
    (-0.650, -1.005),
    (-0.325, -1.005),
    ( 0.000, -1.005),
    ( 0.325, -1.005),
    ( 0.650, -1.005),
    ( 0.975, -1.005),
    ( 1.300, -1.005),
]

assert len(BALL_POSITIONS) == 61, f"Expected 61 balls, got {len(BALL_POSITIONS)}"

MODEL_NAME = "Nordic_CSP-61_3.017x2.4313mm_Layout10x8_P0.325mm_Offcenter"


def make_model():
    A2 = A - A1  # body height above standoff

    # Body
    body = (
        cq.Workplane("XY")
        .box(D, E, A2)
        .translate((0, 0, A2 / 2 + A1))
    )

    # Pin 1 indicator (spherical pocket on top surface, near corner A1)
    # A1 is at (-1.3, +0.945) in our coordinate system → top-left corner when
    # viewed from above.  The body extends from -D/2 to +D/2 in X and -E/2 to +E/2 in Y.
    pin1_x = -D / 2 + fp_d + fp_r
    pin1_y = E / 2 - fp_d - fp_r
    pinmark = (
        cq.Workplane("XZ", (pin1_x, pin1_y, fp_z))
        .rect(fp_r / 2, -2 * fp_z, False)
        .revolve()
        .translate((0, 0, A - fp_z + 0.002))
    )
    body = body.cut(pinmark)

    # Solder balls
    sphere_r = b / 2 * 1.05  # slight oversize for visual fusion
    ball_template = cq.Workplane("XY").sphere(sphere_r)

    balls = []
    for x, y in BALL_POSITIONS:
        ball = ball_template.translate((x, y, b / 2))
        balls.append(ball)

    # Merge all balls
    merged_balls = balls[0]
    for ball in balls[1:]:
        merged_balls = merged_balls.union(ball)

    # Cut ball shapes from body bottom
    body = body.cut(merged_balls)

    return body, merged_balls, pinmark


def main():
    output_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Generating {MODEL_NAME}...")
    body, pins, pinmark = make_model()

    step_path = output_dir / f"{MODEL_NAME}.step"

    # Export as single compound
    assembly = body.union(pins)
    cq.exporters.export(assembly, str(step_path))
    print(f"Written: {step_path}")
    print(f"  Size: {step_path.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
