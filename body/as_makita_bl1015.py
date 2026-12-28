# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""Makita BL1015、左右ホルダー、644813-5 ターミナルの組立。単位は mm。"""

from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from build123d import Color, Compound, Pos, export_step


DIRECTORY = Path(__file__).resolve().parent

model = run_path(str(DIRECTORY / "pt_makita_bl1015_parts.py"))
build_countersunk_bolt = run_path(str(DIRECTORY.parent / "common/pt_countersunk_bolt.py"))["build_countersunk_bolt"]
layout = run_path(str(DIRECTORY / "assembly_params.py"))
HOLDER_SLIDE_Y = layout["HOLDER_SLIDE_Y"]
HOLDER_FASTENERS = layout["HOLDER_FASTENERS"]


def build_holders():
    """加工済みの再構成ホルダーを組立座標で返す。"""
    holder_model = run_path(str(DIRECTORY / "pt_pr_makita_holder.py"))
    holders = []
    # 再構成版の左右名は、元のフィレット付き STEP の左右名と逆。
    for builder, label, color in (
        (holder_model["build_holder_right"], "Makita 10.8 V holder - left", Color(0.37, 0.60, 0.66)),
        (holder_model["build_holder_left"], "Makita 10.8 V holder - right", Color(0.54, 0.70, 0.73)),
    ):
        holder = Pos(Y=HOLDER_SLIDE_Y) * builder()
        holder.label, holder.color = label, color
        holders.append(holder)
    return holders

def build_holder_fasteners():
    """分割ホルダー中央の2穴にM3皿ねじと板ナットを配置する。"""
    plate_nut = run_path(str(DIRECTORY.parent / "common/pt_m3_plate_nut_6x1.6.py"))["build_plate_nut"]()
    parts = []
    for index, (x, y, top_z, length) in enumerate(HOLDER_FASTENERS, start=1):
        # 板ナットの上面を凹部の底面 Z=-3.6 に合わせる。
        nut = Pos(x, y, -4.4) * plate_nut
        nut.label = f"M3 plate nut 6 x 1.6 - holder {index}"
        nut.color = Color(0.62, 0.64, 0.67)
        # 座ぐりは上側が広い90度の皿穴。呼び長さは頭頂から測る。
        # φ6.5 の皿座にφ6の頭を合わせ、頭頂を取付面より 0.25 mm 下げる。
        screw = Pos(x, y, top_z - 1.5 - 0.25) * build_countersunk_bolt(3, length)
        screw.label = f"M3 x {length:g} countersunk screw"
        screw.color = Color(0.33, 0.35, 0.38)
        parts.extend((nut, screw))
    return Compound(label="Holder center fasteners", children=parts)


def slide_holder(part):
    """組立階層の各部品にホルダーの移動を適用する。"""
    if part.children:
        return Compound(label=part.label, children=[slide_holder(child) for child in part.children])
    moved = Pos(Y=HOLDER_SLIDE_Y) * part
    moved.label = part.label
    moved.color = part.color
    return moved


def build_assembly(include_battery=True):
    parts = [*build_holders(),
             *[slide_holder(part) for part in (model["build_terminal"](), build_holder_fasteners())]]
    for x, y, top_z, length in layout["FRAME_FASTENERS"]:
        # φ6.5 の皿座にφ6の頭を合わせ、頭頂を 0.25 mm 下げる。
        screw = Pos(x, y, top_z - 1.5 - 0.25) * build_countersunk_bolt(3, length)
        screw.label = f"M3 x {length:g} countersunk frame screw"
        screw.color = Color(0.33, 0.35, 0.38)
        parts.append(screw)
    label = "Makita 10.8 V holder and terminal"
    if include_battery:
        parts.append(model["build_battery"]())
        label = "Makita 10.8 V BL1015 assembly"

    return Compound(label=label, children=parts)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, help="出力先の STEP ファイル")
    parser.add_argument("--without-battery", action="store_true", help="ホルダーと端子のみを出力")
    args = parser.parse_args()
    filename = "as_makita_cxt_holder.step" if args.without_battery else "as_makita_bl1015.step"
    export_step(build_assembly(include_battery=not args.without_battery), args.output or DIRECTORY / filename)
