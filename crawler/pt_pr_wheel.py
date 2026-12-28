# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""下側転輪と上側アイドラホイールの試作モデル。単位は mm。"""

from argparse import ArgumentParser
from pathlib import Path

from build123d import Cylinder, GeomType, chamfer, export_step
from cad_params import TREAD_TAPER_LENGTH, TREAD_WIDTH, UPPER_DIAMETER
from cad_params import ROAD_DIAMETER as TREAD_DIAMETER


def build_wheel(*, tread_diameter=TREAD_DIAMETER, bore_diameter=4.4, bore_chamfer=0.4):
    """両端面が平らなホイール。回転軸は Z 軸。"""
    tread_radius = tread_diameter / 2
    wheel = Cylinder(tread_radius, TREAD_WIDTH)
    tread_edges = [
        edge
        for edge in wheel.edges().filter_by(GeomType.CIRCLE)
        if abs(edge.radius - tread_radius) < 1e-6
    ]
    wheel = chamfer(tread_edges, TREAD_TAPER_LENGTH)

    wheel -= Cylinder(bore_diameter / 2, TREAD_WIDTH + 2)
    if not bore_chamfer:
        return wheel
    bore_edges = [edge for edge in wheel.edges().filter_by(GeomType.CIRCLE)
                  if abs(edge.radius - bore_diameter / 2) < 1e-6]
    return chamfer(bore_edges, bore_chamfer)


def build_idler_wheel():
    """上側アイドラ。下側転輪と同じ幅・面取りを使う。"""
    return build_wheel(tread_diameter=UPPER_DIAMETER, bore_diameter=4.5)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", help="出力先の STEP ファイル")
    parser.add_argument("--idler", action="store_true", help="上側アイドラを生成")
    parser.add_argument("--all", action="store_true", help="転輪とアイドラの両方を生成")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent,
                        help="--all 指定時の出力先ディレクトリ")
    args = parser.parse_args()
    if args.all:
        if args.output or args.idler:
            parser.error("--all は output または --idler と併用できません")
        args.output_dir.mkdir(parents=True, exist_ok=True)
        export_step(build_wheel(), args.output_dir / "pt_pr_road_wheel.step")
        export_step(build_idler_wheel(), args.output_dir / "pt_pr_idler_wheel.step")
    else:
        if not args.output:
            parser.error("output または --all を指定してください")
        export_step(build_idler_wheel() if args.idler else build_wheel(), args.output)
