# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""M2〜M4 六角ナットの簡略形状、ボルト作成用（単位: mm）。"""

import argparse
from math import isfinite, sqrt
from pathlib import Path

from build123d import Align, Box, Compound, Cylinder, Pos, RegularPolygon, export_step, extrude

# 対辺距離と高さ。既存の M3 ナットモデル（5.5 × 2.4）に合わせる。
NUT_DIMENSIONS = {2.0: (4.0, 1.6), 2.5: (5.0, 2.0),
                  3.0: (5.5, 2.4), 4.0: (7.0, 3.2)}


DEFAULT_CLEARANCE = 0.2  # 対辺距離への追加値（mm）。試作時の基準値。


def build_hex_prism(across_flats, depth):
    """対辺距離と深さを指定した、Z=0 から伸びる六角柱。"""
    if not isfinite(across_flats) or across_flats <= 0:
        raise ValueError("across_flats は正の有限値にしてください")
    if not isfinite(depth) or depth <= 0:
        raise ValueError("depth は正の有限値にしてください")
    return extrude(RegularPolygon(across_flats / sqrt(3), 6), amount=depth)


def build_hex_nut(size):
    """Z=0 を底面とする六角ナット。ねじ山・面取りは省略する。"""
    if size not in NUT_DIMENSIONS:
        raise ValueError(f"対応する呼び径: {tuple(NUT_DIMENSIONS)}")
    across_flats, height = NUT_DIMENSIONS[size]
    body = build_hex_prism(across_flats, height)
    hole = Cylinder(size / 2, height, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return (body - hole).solid()


def build_sample(sizes, spacing=12.0, clearance=DEFAULT_CLEARANCE):
    """指定サイズのナットと穴の試し板を並べる。"""
    parts = []
    for index, size in enumerate(sizes):
        nut = Pos(X=index * spacing) * build_hex_nut(size)
        nut.label = f"M{size:g} hex nut"
        parts.append(nut)
    plate = build_sample_plate(sizes, clearance)
    plate.label = "Nut recess sample plate"
    plate_y = plate.bounding_box().size.Y / 2 + 10.0
    center_x = (len(sizes) - 1) * spacing / 2
    parts.append(Pos(X=center_x, Y=plate_y) * plate)
    fitted_y = plate_y + plate.bounding_box().size.Y + 5.0
    fitted_plate = build_sample_plate(sizes, clearance)
    fitted_plate.label = "Fitted nut recess plate"
    parts.append(Pos(X=center_x, Y=fitted_y) * fitted_plate)
    ordered_sizes = sorted(set(sizes))
    hole_width = max(build_nut_recess(size, clearance=clearance).bounding_box().size.X
                     for size in ordered_sizes)
    hole_spacing = hole_width + 5.0
    thickness = max(NUT_DIMENSIONS[size][1] for size in ordered_sizes) + 2.0
    for index, size in enumerate(ordered_sizes):
        x = center_x + (index - (len(ordered_sizes) - 1) / 2) * hole_spacing
        nut = Pos(x, fitted_y, thickness - NUT_DIMENSIONS[size][1]) * build_hex_nut(size)
        nut.label = f"M{size:g} fitted hex nut"
        parts.append(nut)
    return Compound(label="Hex nut and recess sample", children=parts)


def build_nut_recess(size, depth=None, clearance=DEFAULT_CLEARANCE):
    """Z=0 から正の Z 方向に伸びる六角穴の切削形状を返す。

    depth は穴の深さ（省略時はナット高さ）、clearance は対辺距離への
    追加値（既定 0.2 mm）。ボルト穴や軸方向の余裕は別途設ける。
    """
    if size not in NUT_DIMENSIONS:
        raise ValueError(f"対応する呼び径: {tuple(NUT_DIMENSIONS)}")
    across_flats, height = NUT_DIMENSIONS[size]
    if depth is None:
        depth = height
    if not isfinite(depth) or depth <= 0:
        raise ValueError("depth は正の有限値にしてください")
    if not isfinite(clearance) or clearance < 0:
        raise ValueError("clearance は 0 以上の有限値にしてください")
    return build_hex_prism(across_flats + clearance, depth)


def build_sample_plate(sizes=None, clearance=DEFAULT_CLEARANCE):
    """指定サイズの止まり穴を小さい順に並べた試し板。"""
    sizes = sorted(set(NUT_DIMENSIONS if sizes is None else sizes))
    if not sizes:
        raise ValueError("サイズを1つ以上指定してください")
    # 先に全ての指定値を検証し、穴の寸法に応じた間隔を確保する。
    holes = [build_nut_recess(size, clearance=clearance) for size in sizes]
    max_width = max(h.bounding_box().size.X for h in holes)
    spacing = max_width + 5.0
    thickness = max(NUT_DIMENSIONS[size][1] for size in sizes) + 2.0
    plate = Box(spacing * len(sizes), max_width + 8.0, thickness,
                align=(Align.CENTER, Align.CENTER, Align.MIN))
    for index, (size, hole) in enumerate(zip(sizes, holes)):
        x = (index - (len(sizes) - 1) / 2) * spacing
        plate = plate - Pos(x, 0, thickness - NUT_DIMENSIONS[size][1]) * hole
    return plate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=float, nargs="+", choices=NUT_DIMENSIONS,
                        default=list(NUT_DIMENSIONS), help="呼び径（既定: 全サイズ）")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--sample", action="store_true", help="ナットと穴の試し板を含むサンプル STEP を出力")
    parser.add_argument("--clearance", type=float, default=DEFAULT_CLEARANCE,
                        help="試し板の対辺距離への追加値 mm（既定: 0.2）")
    args = parser.parse_args()
    if args.sample and (not isfinite(args.clearance) or args.clearance < 0):
        parser.error("--clearance は 0 以上の有限値にしてください")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.sample:
        path = args.output_dir / "sample_hex_nut.step"
        export_step(build_sample(list(dict.fromkeys(args.size)), clearance=args.clearance), path)
        print(path)
        return
    for size in dict.fromkeys(args.size):
        path = args.output_dir / f"pt_m{size:g}_hex_nut.step"
        export_step(build_hex_nut(size), path)
        print(path)


if __name__ == "__main__":
    main()
