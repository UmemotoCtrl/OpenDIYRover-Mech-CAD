# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""Makita CXT holder, reconstructed from the unfilleted STEP files (mm)."""
from pathlib import Path
from runpy import run_path
from build123d import Align, Box, Plane, Polygon, Pos, extrude, mirror, export_step, fillet

COMMON = Path(__file__).resolve().parent.parent / "common"
build_bolt_clearance_hole = run_path(str(COMMON / "bolt_clearance_hole.py"))["build_bolt_clearance_hole"]
build_countersink = run_path(str(COMMON / "pt_countersunk_bolt.py"))["build_countersink"]

WIDTH, LENGTH, HEIGHT = 52.52, 77.95, 18.0
XMAX, YMIN, YMAX, ZMIN = WIDTH/2, -31.35, 46.6, -5.6

def box(x0,x1,y0,y1,z0,z1):
    return Pos(x0,y0,z0)*Box(x1-x0,y1-y0,z1-z0,align=(Align.MIN,Align.MIN,Align.MIN))

def common_half():
    """Positive-X half, prior to the two different joint details."""
    part = box(0, XMAX, YMIN, YMAX, ZMIN, 1.4)
    part = part.fuse(box(0, XMAX, YMIN, -24.35, 1.4, 12.4), box(18.76, XMAX, -24.35, 30.1, 1.4, 12.4))
    wedge = Pos(22.26,0,0)*extrude(Plane.YZ*Polygon((30.1,1.4),(30.1,12.4),(38.1,1.4),align=None),amount=4,dir=(1,0,0))
    part = part.fuse(wedge)
    for coords in [(0,17.76,-8.4,25.6,-5.6,-1.5), (0,15.6,-4.85,21.95,-1.5,0), (0,17.76,-24.35,25.6,0,1.4), (0,10.25,-24.35,-17.35,-5.6,0), (0,14,29.1,39.6,-5.6,1.4), (18.76,22.26,-14.35,28.1,1.4,7.9), (18.76,22.26,28.1,30.1,1.4,12.4)]:
        part=part.cut(box(*coords))
    return part

def round_holder_edges(part, sign):
    """R1 outer rim, end corners and the end of the battery rail."""
    # Compare edge endpoints in a positive-X coordinate system for both halves.
    signatures = {
        (26.26, -31.35, -5.6, 26.26, -31.35, 12.4),
        (26.26, 46.6, -5.6, 26.26, 46.6, 1.4),
        (26.26, -31.35, 12.4, 26.26, 30.1, 12.4),
        (26.26, 30.1, 1.4, 26.26, 38.1, 12.4),
        (26.26, 38.1, 1.4, 26.26, 46.6, 1.4),
        (22.26, 30.1, 12.4, 26.26, 30.1, 12.4),
        (22.26, 38.1, 1.4, 26.26, 38.1, 1.4),
        (18.76, 28.1, 7.9, 22.26, 28.1, 7.9),
    }
    selected = []
    for edge in part.edges():
        b = edge.bounding_box()
        xmin, xmax = sorted((sign * b.min.X, sign * b.max.X))
        key = tuple(round(v, 2) for v in (xmin, b.min.Y, b.min.Z, xmax, b.max.Y, b.max.Z))
        is_end_top = (key[1] == key[4] and key[1] in (YMIN, YMAX)
                      and key[2] == key[5] and key[2] in (12.4, 1.4)
                      and key[3] == XMAX)
        if key in signatures or is_end_top:
            selected.append(edge)
    if len(selected) != 10:
        raise ValueError(f"Expected 10 fillet edges, found {len(selected)}")
    return fillet(selected, radius=1.0)


def cut_m3_holes(part, positions):
    """M3 中目貫通穴と外径 6.5 mm の標準皿座を加工する。"""
    for x, y, top in positions:
        part = part.cut(
            Pos(x, y, ZMIN - 1) * build_bolt_clearance_hole(3, HEIGHT + 2),
            Pos(x, y, top) * build_countersink(3),
        )
    return part


def build_holder_left():
    part=common_half()
    for y0,y1,z in [(YMIN,-24.35,3.4),(39.6,YMAX,-1.6)]:
        part=part.cut(box(0,5,y0,y1,ZMIN,z)).fuse(box(-5,0,y0,y1,z,12.4 if y0==YMIN else 1.4))
    part = round_holder_edges(part, 1)
    part = cut_m3_holes(part, [(0,-27.85,12.4),(0,43.1,1.4),(22.76,-27.85,12.4),(23.01,43.1,1.4)])
    part.label="Makita holder left"
    return part

def build_holder_right():
    part=mirror(common_half(),about=Plane.YZ)
    for y0,y1,z in [(YMIN,-24.35,3.4),(39.6,YMAX,-1.6)]:
        part=part.cut(box(-5,0,y0,y1,z,12.4 if y0==YMIN else 1.4)).fuse(box(0,5,y0,y1,ZMIN,z))
        part=part.cut(box(-3.25,3.25,y0,y1,ZMIN,-3.6))
    part = round_holder_edges(part, -1)
    part = cut_m3_holes(part, [(0,-27.85,12.4),(0,43.1,1.4),(-22.76,-27.85,12.4),(-22.76,43.1,1.4)])
    part.label="Makita holder right"
    return part

if __name__ == '__main__':
    directory=Path(__file__).resolve().parent
    for name, fn in [('left',build_holder_left),('right',build_holder_right)]:
        export_step(fn(),directory/f'pt_pr_makita_holder_{name}.step')

