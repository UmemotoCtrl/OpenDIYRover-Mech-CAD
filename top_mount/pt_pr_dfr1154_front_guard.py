# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""DFR1154 カメラ側の窓枠。寸法 mm、基板下面 Z=0。"""
from pathlib import Path
from runpy import run_path
from argparse import ArgumentParser
from build123d import Align, Axis, Box, Cylinder, Pos, export_step, fillet

build_bolt_clearance_hole = run_path(str(Path(__file__).resolve().parent.parent / "common/bolt_clearance_hole.py"))["build_bolt_clearance_hole"]

HOLES = run_path(str(Path(__file__).resolve().parent / "layout.py"))["CAMERA_HOLES"]

def build_guard():
    bottom = (Align.CENTER, Align.CENTER, Align.MIN)
    # 座面高さは維持し、前面板を 2 mm 厚にする。
    frame = Pos(21, 21, 9.6) * Box(42, 42, 2, align=bottom)
    # 外周の四隅の円弧中心をボス中心に合わせる。
    frame = fillet(frame.edges().filter_by(Axis.Z), radius=3.5)
    # カメラと LED の開口を一つの四角い窓につなぐ。
    # 各 LED の従来の 8 mm 角の範囲とカメラの 16 mm 角を含む。
    window = Pos(21, 27.5, 9.6) * Box(39, 19, 2, align=bottom)
    lower_corners = [edge for edge in window.edges().filter_by(Axis.Z)
                     if edge.center().Y < 20]
    window = fillet(lower_corners, radius=2)
    frame = frame.cut(window)
    # 窓の薄い側の２隅を、外周と同心・同半径の円弧で埋める。
    for x in (3.5, 38.5):
        frame = frame.fuse(Pos(x, 38.5, 9.6) * Cylinder(3.5, 2, align=bottom))
    for x, y in HOLES:
        frame = frame.cut(Pos(x, y, 9.6) * build_bolt_clearance_hole(3, 2))
    frame.label = 'DFR1154 front guard'
    return frame

if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', nargs='?', type=Path, default=Path(__file__).with_suffix('.step'))
    export_step(build_guard(), parser.parse_args().output)
