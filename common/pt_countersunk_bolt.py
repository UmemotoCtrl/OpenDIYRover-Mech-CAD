# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""M2〜M4 六角穴付き皿ねじの簡略形状。寸法の単位は mm。"""

import argparse
from math import isfinite
from pathlib import Path
from runpy import run_path

from build123d import Align, Box, Compound, Cone, Cylinder, Pos, export_step

build_hex_prism = run_path(str(Path(__file__).with_name("pt_hex_nut.py")))["build_hex_prism"]
HOLE_DIAMETERS = run_path(str(Path(__file__).with_name("bolt_clearance_hole.py")))["HOLE_DIAMETERS"]


# 簡略モデル用の寸法: 頭径、頭高さ、六角穴の対辺距離、穴深さ。
# ねじ山、面取り、穴底の形状は省略する。
SCREW_DIMENSIONS = {
    2.0: (4.0, 1.0, 1.3, 0.7),
    2.5: (5.0, 1.25, 1.5, 0.9),
    3.0: (6.0, 1.5, 2.0, 1.0),
    4.0: (8.0, 2.0, 2.5, 1.4),
}
AVAILABLE_LENGTHS = {2.0: (10.0,), 2.5: (10.0,), 3.0: (8.0, 10.0, 15.0, 20.0, 30.0), 4.0: (10.0,)}
# 標準皿ザグリの外径。未指定のサイズは個別に寸法を決める。
COUNTERSINK_DIAMETERS = {3.0: 6.5}
ALIGN_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def build_countersink(size):
    """標準皿ザグリの切削形状。上面を Z=0 とする 90° の円錐。"""
    if size not in COUNTERSINK_DIAMETERS:
        raise ValueError(f"標準皿ザグリの対応呼び径: {tuple(COUNTERSINK_DIAMETERS)}")
    hole_diameter = HOLE_DIAMETERS[size][1]  # ISO 273 中目
    diameter = COUNTERSINK_DIAMETERS[size]
    depth = (diameter - hole_diameter) / 2
    return Pos(Z=-depth) * Cone(hole_diameter / 2, diameter / 2, depth, align=ALIGN_BOTTOM)


def build_countersunk_bolt(size, length):
    """頭の円錐底を Z=0 とし、頭を含む全長を length とする。"""
    if size not in SCREW_DIMENSIONS:
        raise ValueError(f"対応する呼び径: {tuple(SCREW_DIMENSIONS)}")
    if length not in AVAILABLE_LENGTHS[size]:
        raise ValueError(f"M{size:g} の対応長さ: {AVAILABLE_LENGTHS[size]} mm")
    head_diameter, head_height, wrench_size, socket_depth = SCREW_DIMENSIONS[size]
    if not isfinite(length) or length <= head_height:
        raise ValueError("length は頭高さより大きい有限値にしてください")
    head = Cone(size / 2, head_diameter / 2, head_height, align=ALIGN_BOTTOM)
    shaft = Pos(Z=-(length - head_height)) * Cylinder(
        size / 2, length - head_height, align=ALIGN_BOTTOM
    )
    socket = Pos(Z=head_height - socket_depth) * build_hex_prism(wrench_size, socket_depth)
    return ((head + shaft) - socket).solid()


def build_sample(sizes, length=None, spacing=12.0):
    """皿ねじと、M3 皿穴の単体・装着状態を並べる。"""
    parts = []
    combinations = [(size, bolt_length) for size in sizes
                    for bolt_length in ((length,) if length is not None else AVAILABLE_LENGTHS[size])]
    for index, (size, bolt_length) in enumerate(combinations):
        bolt = Pos(X=index * spacing) * build_countersunk_bolt(size, bolt_length)
        bolt.label = f"M{size:g} x {bolt_length:g}"
        parts.append(bolt)
    if 3.0 in sizes:
        for index, fitted in enumerate((False, True)):
            x, y = index * spacing, 15
            plate = Pos(x, y, -6) * Box(10, 10, 6, align=ALIGN_BOTTOM)
            through = Pos(x, y, -6) * Cylinder(HOLE_DIAMETERS[3.0][1] / 2, 6, align=ALIGN_BOTTOM)
            plate = plate - through - Pos(x, y, 0) * build_countersink(3.0)
            plate.label = "M3 countersink fitted" if fitted else "M3 countersink empty"
            parts.append(plate)
            if fitted:
                screw_length = length if length is not None else AVAILABLE_LENGTHS[3.0][0]
                head_height = SCREW_DIMENSIONS[3.0][1]
                inset = (COUNTERSINK_DIAMETERS[3.0] - SCREW_DIMENSIONS[3.0][0]) / 2
                bolt = Pos(x, y, -head_height - inset) * build_countersunk_bolt(3.0, screw_length)
                bolt.label = f"M3 x {screw_length:g} fitted countersunk screw"
                parts.append(bolt)
    return Compound(label="Countersunk bolt sample", children=parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=float, choices=SCREW_DIMENSIONS, nargs="+",
                        default=list(SCREW_DIMENSIONS), help="呼び径（既定: 全サイズ）")
    parser.add_argument("--length", type=float, help="全長 mm（省略時: 各径の対応長さすべて）")
    parser.add_argument("--sample", action="store_true", help="ねじを並べたサンプル STEP を出力")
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
        path = args.output_dir / "sample_countersunk_bolt.step"
        export_step(build_sample(sizes, args.length), path)
        print(path)
        return
    for size, length in combinations:
        path = args.output_dir / f"pt_m{size:g}_countersunk_bolt_{length:g}.step"
        export_step(build_countersunk_bolt(size, length), path)
        print(path)


if __name__ == "__main__":
    main()
