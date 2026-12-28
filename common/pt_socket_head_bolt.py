# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""M2〜M4 六角穴付きボルトの簡略形状。寸法の単位は mm。"""

import argparse
from math import isfinite
from pathlib import Path
from runpy import run_path

from build123d import Align, Box, Color, Compound, Cylinder, Pos, export_step
build_hex_socket = run_path(str(Path(__file__).with_name("hex_socket.py")))["build_hex_socket"]


# ISO 4762:2004 表1: 頭径・頭高さの呼び寸法、レンチ呼び寸法、穴深さの最小値。
# ねじ山、面取り、頭下の丸みは省略する。
BOLT_DIMENSIONS = {
    2.0: (3.8, 2.0, 1.5, 1.0),
    2.5: (4.5, 2.5, 2.0, 1.1),
    3.0: (5.5, 3.0, 2.5, 1.3),
    4.0: (7.0, 4.0, 3.0, 2.0),
}
AVAILABLE_LENGTHS = {2.0: (4.0, 6.0, 25.0), 2.5: (10.0,), 3.0: (7.0, 18.0, 25.0), 4.0: (10.0,)}
ALIGN_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def build_socket_head_recess(size, depth, fit="medium", clearance=0.0, head_clearance=0.5, recess_extra=0.0):
    """上面 Z=0 の座ぐり付き貫通穴。depth は板厚、余裕は直径と深さへの追加値。"""
    if size not in BOLT_DIMENSIONS:
        raise ValueError(f"対応する呼び径: {tuple(BOLT_DIMENSIONS)}")
    if any(not isfinite(v) or v < 0 for v in (head_clearance, recess_extra)):
        raise ValueError("座ぐりの余裕は 0 以上の有限値にしてください")
    diameter, height, _, _ = BOLT_DIMENSIONS[size]
    recess_depth = height + recess_extra
    if not isfinite(depth) or depth <= recess_depth:
        raise ValueError("板厚は座ぐり深さより大きくしてください")
    build_hole = run_path(str(Path(__file__).with_name("bolt_clearance_hole.py")))["build_bolt_clearance_hole"]
    shaft = Pos(Z=-depth) * build_hole(size, depth, fit, clearance)
    head = Pos(Z=-recess_depth) * Cylinder((diameter + head_clearance) / 2, recess_depth, align=ALIGN_BOTTOM)
    return shaft + head


def build_socket_head_bolt(size, length):
    """頭の座面を Z=0、軸先端を Z=-length とするボルトを返す。"""
    if size not in BOLT_DIMENSIONS:
        raise ValueError(f"対応する呼び径: {tuple(BOLT_DIMENSIONS)}")
    if not isfinite(length) or length <= 0:
        raise ValueError("length は正の有限値にしてください")
    if length not in AVAILABLE_LENGTHS[size]:
        raise ValueError(f"M{size:g} の対応長さ: {AVAILABLE_LENGTHS[size]} mm")
    head_diameter, head_height, wrench_size, socket_depth = BOLT_DIMENSIONS[size]
    head = Cylinder(head_diameter / 2, head_height, align=ALIGN_BOTTOM)
    shaft = Pos(Z=-length) * Cylinder(size / 2, length, align=ALIGN_BOTTOM)
    socket = Pos(Z=head_height - socket_depth) * build_hex_socket(wrench_size, socket_depth)
    return ((head + shaft) - socket).solid()


def build_sample(sizes, length, spacing=12.0):
    """指定したボルトを X 方向に並べたサンプルを返す。"""
    parts = []
    for index, size in enumerate(sizes):
        bolt = Pos(X=index * spacing) * build_socket_head_bolt(size, length)
        bolt.label = f"M{size:g} x {length:g}"
        parts.append(bolt)
    return Compound(label="Socket head bolt sample", children=parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=float, choices=BOLT_DIMENSIONS, nargs="+",
                        default=list(BOLT_DIMENSIONS), help="呼び径（既定: 全サイズ）")
    parser.add_argument("--length", type=float, help="首下長さ mm（省略時: 各径の対応長さすべて）")
    parser.add_argument("--sample", action="store_true", help="ボルトを並べたサンプル STEP を出力")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent,
                        help="STEP の出力先（既定: common）")
    args = parser.parse_args()
    sizes = list(dict.fromkeys(args.size))
    if args.length is not None:
        for size in sizes:
            if args.length not in AVAILABLE_LENGTHS[size]:
                parser.error(f"M{size:g} の対応長さ: {AVAILABLE_LENGTHS[size]} mm")
    combinations = [(size, length) for size in sizes
                    for length in (AVAILABLE_LENGTHS[size] if args.length is None else (args.length,))]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.sample:
        parts = []
        for index, (size, length) in enumerate(combinations):
            x = index * 12.0
            plate = Pos(x, 0, -6) * Box(10, 10, 6, align=ALIGN_BOTTOM)
            plate = plate - Pos(x, 0, 0) * build_socket_head_recess(size, 6)
            plate.label = f"M{size:g} counterbore sample"
            plate.color = Color(0.65, 0.75, 0.8)
            empty_plate = Pos(Y=12) * plate
            empty_plate.label = f"M{size:g} counterbore empty"
            bolt = Pos(x, 0, -BOLT_DIMENSIONS[size][1]) * build_socket_head_bolt(size, length)
            bolt.label = f"M{size:g} x {length:g}"
            standalone_bolt = Pos(x, -12, 0) * build_socket_head_bolt(size, length)
            standalone_bolt.label = f"M{size:g} x {length:g} standalone"
            parts.extend((plate, bolt, empty_plate, standalone_bolt))
        path = args.output_dir / "sample_pt_socket_head_bolt.step"
        export_step(Compound(label="Bolt sample", children=parts), path)
        print(path)
        return
    for size, length in combinations:
        path = args.output_dir / f"pt_m{size:g}_socket_head_bolt_{length:g}.step"
        export_step(build_socket_head_bolt(size, length), path)
        print(path)


if __name__ == "__main__":
    main()
