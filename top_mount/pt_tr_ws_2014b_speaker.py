"""DFR1154 supplied speaker, approximate appearance in millimetres.

The case dimensions follow a retailer listing for TR-WS-2014B, the likely
model identified from the photograph. Verify against the actual part before
designing a mount. Lead diameter and placement are approximate; lettering and
the remote connector are omitted.
"""
from pathlib import Path

from build123d import Align, Box, Color, Compound, Cylinder, Pos, Rot, export_step

CASE_LENGTH = 20.0
CASE_WIDTH = 14.0
CASE_THICKNESS = 4.5
WIRE_LENGTH = 10.0
WIRE_DIAMETER = 0.65


def build_speaker():
    case = Box(CASE_LENGTH, CASE_WIDTH, CASE_THICKNESS,
               align=(Align.CENTER, Align.CENTER, Align.MIN))
    case.label = "Speaker enclosure - estimated"
    case.color = Color(0.09, 0.09, 0.09)

    wires = []
    for y, color, label in ((-0.45, (0.1, 0.1, 0.1), "Black lead"),
                            (0.45, (0.75, 0.08, 0.06), "Red lead")):
        wire = (Pos(CASE_LENGTH / 2, y, CASE_THICKNESS / 2) * Rot(0, 90, 0)
                * Cylinder(WIRE_DIAMETER / 2, WIRE_LENGTH,
                           align=(Align.CENTER, Align.CENTER, Align.MIN)))
        wire.label = label + " - schematic"
        wire.color = Color(*color)
        wires.append(wire)

    return Compound(children=[case, *wires], label="DFR1154 speaker - estimated")


if __name__ == "__main__":
    export_step(build_speaker(), Path(__file__).with_suffix(".step"))
