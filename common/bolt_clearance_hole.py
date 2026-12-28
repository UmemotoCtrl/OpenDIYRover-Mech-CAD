# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""ボルト用貫通穴の切削形状（単位: mm）。"""

import argparse
from math import cos, isfinite, radians, sin
from pathlib import Path

from build123d import Align, Box, Cylinder, Polygon, Pos, export_step, extrude


# ISO 273:1979: 細目・中目・粗目の穴径。
HOLE_DIAMETERS = {
    2.0: (2.2, 2.4, 2.6),
    2.5: (2.7, 2.9, 3.1),
    3.0: (3.2, 3.4, 3.6),
    4.0: (4.3, 4.5, 4.8),
}
FITS = ("fine", "medium", "coarse")
SAMPLE_LENGTH = 60.0
SAMPLE_WIDTH = 30.0
SAMPLE_THICKNESS = 3.0
SAMPLE_HOLE_SPACING = 12.0
TEARDROP_ANGLES = (45, 50, 55, 60)


def build_bolt_clearance_hole(size, depth, fit="medium", clearance=0.0):
    """Z=0 から正の Z 方向に伸びる貫通穴の切削形状を返す。

    size はボルトの呼び径、fit は ISO 273 の細目・中目・粗目。
    clearance は穴径への追加値で、depth は部品の厚さに応じて指定する。
    """
    if size not in HOLE_DIAMETERS:
        raise ValueError(f"対応する呼び径: {tuple(HOLE_DIAMETERS)}")
    if fit not in FITS:
        raise ValueError(f"対応する区分: {FITS}")
    if not isfinite(depth) or depth <= 0:
        raise ValueError("depth は正の有限値にしてください")
    if not isfinite(clearance) or clearance < 0:
        raise ValueError("clearance は 0 以上の有限値にしてください")
    diameter = HOLE_DIAMETERS[size][FITS.index(fit)] + clearance
    return Cylinder(diameter / 2, depth, align=(Align.CENTER, Align.CENTER, Align.MIN))


def build_teardrop_bolt_clearance_hole(size, depth, angle=45, fit="medium", clearance=0.0):
    """+Y 側が尖った涙滴形の穴。angle は対称軸に対する傾斜角（度）。

    穴軸は +Z 方向。横穴として使う際は、+Y 側が上になるよう回転する。
    """
    if size not in HOLE_DIAMETERS or fit not in FITS:
        raise ValueError("未対応の呼び径またははめあい")
    diameter = HOLE_DIAMETERS[size][FITS.index(fit)] + clearance
    if not isfinite(clearance) or clearance < 0:
        raise ValueError("clearance は 0 以上の有限値にしてください")
    return build_teardrop_hole(diameter, depth, angle)


def build_teardrop_hole(diameter, depth, angle=45):
    """直径を指定する +Y 方向の涙滴形貫通穴。角度は対称軸基準。"""
    if angle not in TEARDROP_ANGLES:
        raise ValueError(f"対応する角度: {TEARDROP_ANGLES}")
    if not isfinite(diameter) or diameter <= 0 or not isfinite(depth) or depth <= 0:
        raise ValueError("直径と深さは正の有限値にしてください")
    radius = diameter / 2
    hole = Cylinder(radius, depth, align=(Align.CENTER, Align.CENTER, Align.MIN))
    theta = radians(angle)
    x = radius * cos(theta)
    y = radius * sin(theta)
    tip = radius / sin(theta)
    roof = Polygon((-x, y), (x, y), (0, tip), align=None)
    return hole + extrude(roof, amount=depth)


def build_sample_plate():
    """円形穴4種と M3 涙滴形穴4角度を並べたサンプル板。"""
    plate = Box(SAMPLE_LENGTH, SAMPLE_WIDTH, SAMPLE_THICKNESS,
                align=(Align.CENTER, Align.CENTER, Align.MIN))
    first_x = -SAMPLE_HOLE_SPACING * (len(HOLE_DIAMETERS) - 1) / 2
    for index, size in enumerate(HOLE_DIAMETERS):
        x = first_x + index * SAMPLE_HOLE_SPACING
        plate = plate - Pos(x, -7.5, 0) * build_bolt_clearance_hole(size, SAMPLE_THICKNESS)
    for index, angle in enumerate(TEARDROP_ANGLES):
        x = first_x + index * SAMPLE_HOLE_SPACING
        plate = plate - Pos(x, 7.5, 0) * build_teardrop_bolt_clearance_hole(
            3, SAMPLE_THICKNESS, angle
        )
    return plate


def main():
    parser = argparse.ArgumentParser(description="ボルト用貫通穴のサンプル板を STEP で出力")
    parser.add_argument("--sample", action="store_true", help="サンプル板を出力（既定の動作）")
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).with_name("sample_bolt_clearance_hole.step"),
        help="出力先（既定: common/sample_bolt_clearance_hole.step）",
    )
    args = parser.parse_args()
    export_step(build_sample_plate(), args.output)
    print(f"出力: {args.output}")


if __name__ == "__main__":
    main()
