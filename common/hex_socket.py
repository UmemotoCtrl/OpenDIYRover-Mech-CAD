# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""六角レンチ用の穴を作るための切削形状（単位: mm）。"""

import argparse
from math import isfinite, sqrt
from pathlib import Path

from build123d import Align, Box, Pos, RegularPolygon, export_step, extrude


WRENCH_SIZES = (1.5, 2.0, 2.5, 3.0, 4.0)
# ISO 4762:2004 の穴の対辺距離 s の許容範囲（mm）。
SOCKET_LIMITS = {
    1.5: (1.52, 1.58),
    2.0: (2.02, 2.08),
    2.5: (2.52, 2.58),
    3.0: (3.02, 3.08),
    4.0: (4.020, 4.095),
}

SAMPLE_LENGTH = 60.0
SAMPLE_WIDTH = 15.0
SAMPLE_THICKNESS = 3.0
SAMPLE_HOLE_SPACING = 12.0


def build_hex_socket(wrench_size, depth, clearance=0.0):
    """Z=0 から正の Z 方向に伸びる六角穴の切削形状を返す。

    wrench_size はレンチの呼び寸法。穴の対辺距離には ISO 4762 の
    許容範囲の中央値を使い、clearance を追加する。戻り値を位置決め
    して部品から差し引く。depth は用途に応じて指定する。
    """
    if wrench_size not in WRENCH_SIZES:
        raise ValueError(f"対応するレンチ寸法: {WRENCH_SIZES}")
    if not isfinite(depth) or depth <= 0:
        raise ValueError("depth は正の有限値にしてください")
    if not isfinite(clearance) or clearance < 0:
        raise ValueError("clearance は 0 以上の有限値にしてください")

    # RegularPolygon の半径は外接円半径。対辺距離 = 半径 × √3。
    minimum, maximum = SOCKET_LIMITS[wrench_size]
    radius = ((minimum + maximum) / 2 + clearance) / sqrt(3)
    return extrude(RegularPolygon(radius, 6), amount=depth)


def build_sample_plate():
    """レンチ呼び寸法の小さい順に貫通穴を並べたサンプル板。"""
    plate = Box(SAMPLE_LENGTH, SAMPLE_WIDTH, SAMPLE_THICKNESS,
                align=(Align.CENTER, Align.CENTER, Align.MIN))
    first_x = -SAMPLE_HOLE_SPACING * (len(WRENCH_SIZES) - 1) / 2
    for index, wrench_size in enumerate(WRENCH_SIZES):
        x = first_x + index * SAMPLE_HOLE_SPACING
        plate = plate - Pos(x, 0, 0) * build_hex_socket(wrench_size, SAMPLE_THICKNESS)
    return plate


def main():
    parser = argparse.ArgumentParser(description="六角穴サンプル板を STEP で出力")
    parser.add_argument("--sample", action="store_true", help="サンプル板を出力（既定の動作）")
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).with_name("sample_hex_socket.step"),
        help="出力先（既定: common/sample_hex_socket.step）",
    )
    args = parser.parse_args()
    export_step(build_sample_plate(), args.output)
    print(f"出力: {args.output}")


if __name__ == "__main__":
    main()
