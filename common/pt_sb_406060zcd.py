# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""SB-406060ZCD M4 インサートと熱圧入用下穴。単位は mm。"""

from argparse import ArgumentParser
from pathlib import Path

from build123d import Align, Color, Compound, Cone, Cylinder, Pos, export_step

# https://www.tokai-mmc.co.jp/insert/catalog/SB.pdf
INSERT_LENGTH = 6.0
BORE_DIAMETER = 6.05
BORE_DEPTH = 6.5
BOSS_DIAMETER = 12.0  # D1 × 2 の下限
ALIGN_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def build_sb_406060zcd():
    """両面取りの概形。ローレットとねじ山を省略し、口元を Z=0 とする。"""
    root_radius, knurl_radius = 6.0 / 2, 6.3 / 2
    chamfer = knurl_radius - root_radius
    lower = Cone(root_radius, knurl_radius, chamfer, align=ALIGN_BOTTOM)
    body = Pos(Z=chamfer) * Cylinder(knurl_radius, INSERT_LENGTH - 2 * chamfer, align=ALIGN_BOTTOM)
    upper = Pos(Z=INSERT_LENGTH - chamfer) * Cone(knurl_radius, root_radius, chamfer, align=ALIGN_BOTTOM)
    hole = Cylinder(2.0, INSERT_LENGTH, align=ALIGN_BOTTOM)
    return Pos(Z=-INSERT_LENGTH) * (lower.fuse(body, upper).cut(hole)).solid()


def build_insert_bore(diameter=BORE_DIAMETER, depth=BORE_DEPTH):
    """口元 Z=0、負の Z 方向に伸びる止まり下穴の切削形状。"""
    if diameter <= 0 or depth <= 0:
        raise ValueError("下穴の径と深さは正の値にしてください")
    return Pos(Z=-depth) * Cylinder(diameter / 2, depth, align=ALIGN_BOTTOM)


def build_sample():
    """左からインサート、下穴付きボス、インサート装着ボスを並べる。"""
    boss = Pos(Z=-8) * Cylinder(BOSS_DIAMETER / 2, 8, align=ALIGN_BOTTOM)
    boss = (boss - build_insert_bore()).solid()
    insert = build_sb_406060zcd()
    insert.label = "SB-406060ZCD insert"
    insert.color = Color(0.76, 0.54, 0.24)
    empty_boss = Pos(X=18) * boss
    empty_boss.label = "Boss with insert bore"
    filled_boss = Pos(X=36) * boss
    filled_boss.label = "Boss with installed insert"
    installed = Pos(X=36) * insert
    installed.label = "Installed SB-406060ZCD insert"
    installed.color = insert.color
    return Compound(label="SB-406060ZCD sample", children=[insert, empty_boss, filled_boss, installed])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--sample", action="store_true", help="3種類のサンプルを出力")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    shape = build_sample() if args.sample else build_sb_406060zcd()
    filename = "sample_sb_406060zcd.step" if args.sample else "pt_sb_406060zcd.step"
    export_step(shape, args.output_dir / filename)


if __name__ == "__main__":
    main()
