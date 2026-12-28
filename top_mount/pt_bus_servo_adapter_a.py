"""Waveshare Bus Servo Adapter (A), simplified layout model in mm.

The PCB is a simplified rectangular plate with four mounting holes.
Connector envelopes are approximate; solder pins, contacts and all other
components are omitted. Dimensions should be checked against the actual board.
"""
from pathlib import Path
from build123d import Align, Box, Color, Compound, Cylinder, Pos, Rot, export_step

def envelope(label, bounds, color):
    x0, y0, z0, x1, y1, z1 = bounds
    part = Pos(x0, y0, z0) * Box(x1-x0, y1-y0, z1-z0,
                                 align=(Align.MIN, Align.MIN, Align.MIN))
    part.label = label
    part.color = Color(*color)
    return part


def build_adapter():
    # Approximate outline and mounting holes, in the same coordinates as the
    # frame's mounting pattern. The component side is at z=0.
    board = Pos(0, 0, -1.6) * Box(42.0, 33.0, 1.6, align=(Align.MIN, Align.MIN, Align.MIN))
    holes = [Pos(x, y, -1.6) * Cylinder(1.25, 1.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
             for x in (2.5, 39.5) for y in (2.5, 30.5)]
    board = board.cut(*holes)
    board.label = 'PCB - simplified'
    board.color = Color(0.08, 0.25, 0.16)

    dc = envelope('DC barrel jack - approximate', (5.21, -0.51, 0, 14.61, 13.49, 11), (0.13, 0.13, 0.13))
    # The opening faces the -Y edge of the reference board.
    hole = Pos(9.91, -0.51, 5.5) * Rot(X=-90) * Cylinder(
        3.0, 5.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    dc = dc.cut(hole)
    dc.label = 'DC barrel jack - approximate'
    dc.color = Color(0.13, 0.13, 0.13)
    terminal = envelope('Power terminal block - approximate', (16.85, -0.55, 0, 24.85, 6.25, 8.4), (0.12, 0.43, 0.24))
    usb = envelope('USB-C connector - approximate', (27.32, -0.80, 0, 36.90, 6.90, 3.25), (0.7, 0.7, 0.7))
    servos = [envelope(f'Servo connector {n} - approximate', (x, 27.84, 0, x+10.0, 32.74, 5.9), (0.88, 0.88, 0.84))
              for n, x in enumerate((5.53, 17.47), 1)]
    return Compound(label='Bus Servo Adapter A - simplified', children=[board, dc, terminal, usb, *servos])


if __name__ == '__main__':
    export_step(build_adapter(), Path(__file__).with_suffix('.step'))
