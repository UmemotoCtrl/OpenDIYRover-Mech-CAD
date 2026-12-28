"""Approximate OSW16F13-T switch and retaining nut, mm.

Source: OptoSupply OSW16F13-T VER D.1.3 outline drawing. The thread,
terminal shapes and retaining nut are simplified. Hole clearance and nut
thickness are assumptions and should be checked against the actual parts.
"""
from pathlib import Path
from build123d import Align, Box, Color, Compound, Cylinder, Pos, RegularPolygon, extrude, export_step

HERE = Path(__file__).parent
UP = (Align.CENTER, Align.CENTER, Align.MIN)

def build():
    shaft = Pos(0, 0, -8.5) * Cylinder(8, 13.5, align=UP)
    head = (Pos(0, 0, 5) * Cylinder(8.9, 1.5, align=UP)
            - Pos(0, 0, 6.35) * Cylinder(6, 0.15, align=UP))
    shell = shaft + head
    shell.label = "Switch shell - simplified"
    shell.color = Color(0.72, 0.73, 0.74)

    button = Pos(0, 0, 6.35) * Cylinder(6, 0.15, align=UP)
    button.label = "Button face - approximate"
    button.color = Color(0.22, 0.22, 0.23)

    base = Pos(0, 0, -19.85) * Cylinder(7.4, 11.35, align=UP)
    base.label = "Switch rear housing - approximate"
    base.color = Color(0.02, 0.35, 0.7)

    # Front face to terminal ends is 34.3 mm.
    terminals = []
    for x, y in ((-4.5, -3), (-4.5, 3), (0, 0), (4.5, -3), (4.5, 3)):
        terminal = Pos(x, y, -27.8) * Box(1, 2.2, 7.95, align=UP)
        terminal.label = "Terminal - schematic"
        terminal.color = Color(0.7, 0.7, 0.68)
        terminals.append(terminal)

    nut = Pos(0, 0, -2.5) * extrude(RegularPolygon(10.75, 6), amount=2.5)
    nut = (nut - (Pos(0, 0, -2.5) * Cylinder(8.1, 2.5, align=UP))).solid()
    nut.label = "Retaining nut - simplified"
    nut.color = Color(0.62, 0.63, 0.64)
    switch = Compound(children=[shell, button, base, *terminals], label="OSW16F13-T - approximate")
    assembly = Compound(children=[switch, nut], label="OSW16F13-T mounting assembly")
    return switch, assembly

if __name__ == "__main__":
    switch, assembly = build()
    export_step(switch, HERE / "pt_osw16f13_t.step")
    export_step(assembly, HERE / "as_osw16f13_t.step")
