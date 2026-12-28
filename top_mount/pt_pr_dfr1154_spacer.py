# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""DFR1154 ガード用の印刷スペーサ。単位 mm。"""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from build123d import Align, Cylinder, GeomType, chamfer, export_step

build_bolt_clearance_hole = run_path(str(Path(__file__).resolve().parent.parent / "common/bolt_clearance_hole.py"))["build_bolt_clearance_hole"]

LENGTH = 8.0
OUTER_DIAMETER = 7.2
HOLE_DIAMETER = 3.4


def build_spacer(length=LENGTH):
    bottom = (Align.CENTER, Align.CENTER, Align.MIN)
    spacer = Cylinder(OUTER_DIAMETER / 2, length, align=bottom)
    spacer = spacer.cut(build_bolt_clearance_hole(3, length))
    spacer = chamfer(spacer.edges().filter_by(GeomType.CIRCLE), length=0.5)
    spacer.label = f"DFR1154 spacer 3.4 x 7.2 x {length:g}"
    return spacer


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path,
                        help="出力先（指定時は --length の長さ、または 8 mm を出力）")
    parser.add_argument("--length", type=int, choices=(7, 8),
                        help="生成する長さ（省略時は 7 mm と 8 mm）")
    args = parser.parse_args()
    lengths = [args.length] if args.length is not None else ([8] if args.output else [7, 8])
    for length in lengths:
        output = args.output or Path(__file__).resolve().parent / f"pt_pr_dfr1154_spacer_{length}mm.step"
        export_step(build_spacer(length), output)
