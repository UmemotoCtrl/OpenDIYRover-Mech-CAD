# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""DFR1154 とガード、M3 ボルト・ナットの組立。単位 mm。

基板穴径は M3 対応の仮寸法。
"""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import sys

from build123d import Color, Compound, Pos, export_step

ROOT = Path(__file__).resolve().parent
HOLES = run_path(str(Path(__file__).resolve().parent / "layout.py"))["CAMERA_HOLES"]
BOLT_SEAT_Z = 11.6
BOLT_LENGTH = 25.0
# Hフレーム裏面の座面はカメラ座標で約 Z=-10.090877。
NUT_BOTTOM_Z = -12.4908770918208


def build_fasteners(x, y):
    """common の M3 ボルトとナットを座面に合わせる。"""
    common = ROOT.parent / "common"
    sys.path.insert(0, str(common))
    try:
        build_bolt = run_path(str(common / "pt_socket_head_bolt.py"))["build_socket_head_bolt"]
    finally:
        sys.path.pop(0)
    build_nut = run_path(str(common / "pt_hex_nut.py"))["build_hex_nut"]
    bolt = Pos(x, y, BOLT_SEAT_Z) * build_bolt(3.0, BOLT_LENGTH)
    bolt.label = "M3 x 25 socket head bolt"
    nut = Pos(x, y, NUT_BOTTOM_Z) * build_nut(3.0)
    nut.label = "M3 hex nut"
    bolt.color = nut.color = Color(0.65, 0.67, 0.70)
    return bolt, nut


def place_speaker(shape):
    """子部品ごとに配置し、STEP の組立階層と色を保つ。"""
    # STEP の単一 SOLID ラッパーは親側に配置を持つため、座標を保持して扱う。
    if len(shape.children) == 1 and shape.children[0].label == "SOLID":
        solid = shape.solid()
        solid.label, solid.color = shape.label, shape.color
        shape = solid
    if shape.children:
        return Compound(label=shape.label, children=[place_speaker(child) for child in shape.children])
    part = Pos(21, 9, 11.6) * shape
    part.label = shape.label
    part.color = shape.color
    return part


def build_assembly(include_speaker=False):
    board = run_path(str(ROOT / "pt_dfr1154.py"))["build_dfr1154"]()
    guard = run_path(str(ROOT / "pt_pr_dfr1154_front_guard.py"))["build_guard"]()
    build_spacer = run_path(str(ROOT / "pt_pr_dfr1154_spacer.py"))["build_spacer"]
    spacers = ([Pos(x, y, 1.6) * build_spacer(8.0) for x, y in HOLES]
               + [Pos(x, y, -7.0) * build_spacer(7.0) for x, y in HOLES])
    fasteners = [part for x, y in HOLES for part in build_fasteners(x, y)]
    parts = [board, guard, *spacers, *fasteners]
    if include_speaker:
        speaker = place_speaker(run_path(str(ROOT / "pt_tr_ws_2014b_speaker.py"))["build_speaker"]())
        speaker.label = "DFR1154 speaker - provisional"
        parts.append(speaker)
    return Compound(label="DFR1154 guarded assembly", children=parts)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=Path(__file__).with_suffix(".step"))
    args = parser.parse_args()
    export_step(build_assembly(), args.output)
