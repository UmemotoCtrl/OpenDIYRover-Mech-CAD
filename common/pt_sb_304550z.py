# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""SB-304550Z M3 インサートの簡略形状。単位は mm。"""
"""MBIS3-4.5-5も内側の面取り以外は同一形状。"""

from argparse import ArgumentParser
from pathlib import Path

from build123d import Align, Color, Compound, Cone, Cylinder, Pos, export_step

INSERT_LENGTH = 5.0
# 東海物産 SB カタログ: D1 + 0.05、熱圧入時の深さ L + 0.5 以上。
# https://www.tokai-mmc.co.jp/insert/catalog/SB.pdf
BORE_DIAMETER = 4.55
BORE_DEPTH = 5.5
BOSS_DIAMETER = 9.0  # カタログの目安 D1 × 2 の下限
ALIGN_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def build_sb_304550z():
    """ローレットとねじ山を省略し、口元を Z=0 とする。"""
    root_radius, knurl_radius = 4.5 / 2, 4.8 / 2
    chamfer = knurl_radius - root_radius
    lower = Cone(root_radius, knurl_radius, chamfer, align=ALIGN_BOTTOM)
    body = Pos(Z=chamfer) * Cylinder(knurl_radius, INSERT_LENGTH - 2 * chamfer, align=ALIGN_BOTTOM)
    upper = Pos(Z=INSERT_LENGTH - chamfer) * Cone(knurl_radius, root_radius, chamfer, align=ALIGN_BOTTOM)
    thread = Cylinder(1.5, INSERT_LENGTH, align=ALIGN_BOTTOM)
    return Pos(Z=-INSERT_LENGTH) * (lower.fuse(body, upper).cut(thread)).solid()


def build_insert_bore(diameter=BORE_DIAMETER, depth=BORE_DEPTH):
    """口元 Z=0、負の Z 方向に伸びる止まり下穴の切削形状。"""
    if diameter <= 0 or depth <= 0:
        raise ValueError("下穴の径と深さは正の値にしてください")
    return Pos(Z=-depth) * Cylinder(diameter / 2, depth, align=ALIGN_BOTTOM)


def build_sample():
    """左からインサート、下穴付きボス、インサート装着ボスを並べる。"""
    boss = Pos(Z=-7) * Cylinder(BOSS_DIAMETER / 2, 7, align=ALIGN_BOTTOM)
    boss = (boss - build_insert_bore()).solid()
    insert = build_sb_304550z()
    insert.label = "SB-304550Z insert"
    insert.color = Color(0.76, 0.54, 0.24)
    empty_boss = Pos(X=15) * boss
    empty_boss.label = "Boss with insert bore"
    filled_boss = Pos(X=30) * boss
    filled_boss.label = "Boss with installed insert"
    installed = Pos(X=30) * insert
    installed.label = "Installed SB-304550Z insert"
    installed.color = insert.color
    return Compound(label="SB-304550Z sample", children=[insert, empty_boss, filled_boss, installed])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--sample", action="store_true", help="3種類のサンプルを出力")
    args = parser.parse_args()
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    shape = build_sample() if args.sample else build_sb_304550z()
    filename = "sample_sb_304550z.step" if args.sample else "pt_sb_304550z.step"
    export_step(shape, output / filename)


if __name__ == "__main__":
    main()
