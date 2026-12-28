# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""M3 板ナット 6 × 6 × 1.6 mm の簡略形状。"""

from argparse import ArgumentParser
from math import isfinite
from pathlib import Path

from build123d import Align, Box, Color, Compound, Cylinder, Pos, export_step

DEFAULT_CLEARANCE = 0.2


def build_plate_nut():
    """中心を原点とし、ねじ山を省略した直径 3 mm の穴を設ける。"""
    return (Box(6, 6, 1.6) - Cylinder(1.5, 1.6)).solid()


def build_plate_nut_groove(depth=1.6, clearance=DEFAULT_CLEARANCE):
    """ナットを軸方向から入れる四角い止まり穴の切削形状（単位 mm）。

    穴底を Z=0 とし、正の Z 方向に depth だけ伸びる。
    clearance は縦横の寸法への追加値。ボルト穴や深さ方向の余裕は別途設ける。
    """
    if not isfinite(clearance) or clearance < 0:
        raise ValueError("clearance は 0 以上の有限値にしてください")
    if not isfinite(depth) or depth <= 0:
        raise ValueError("depth は正の有限値にしてください")
    return Box(6 + clearance, 6 + clearance, depth,
               align=(Align.CENTER, Align.CENTER, Align.MIN))


def build_sample():
    """板ナット、溝付きブロック、ナットを収めたブロックを並べる。"""
    block = (Box(20, 14, 6) - Pos(Z=1.4) * build_plate_nut_groove()
             - Cylinder(1.7, 6)).solid()
    nut = build_plate_nut()
    nut.label = "M3 plate nut"
    nut.color = Color(0.75, 0.75, 0.75)
    empty = Pos(X=25) * block
    empty.label = "Block with plate nut groove"
    filled = Pos(X=50) * block
    filled.label = "Block with installed plate nut"
    installed = Pos(X=50, Z=2.2) * nut
    installed.label = "Installed M3 plate nut"
    installed.color = nut.color
    return Compound(label="M3 plate nut sample", children=[nut, empty, filled, installed])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--sample", action="store_true", help="溝と装着状態のサンプルを出力")
    args = parser.parse_args()
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    shape = build_sample() if args.sample else build_plate_nut()
    filename = "sample_m3_plate_nut_6x1.6.step" if args.sample else "pt_m3_plate_nut_6x1.6.step"
    export_step(shape, output / filename)


if __name__ == "__main__":
    main()
