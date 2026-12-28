# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""下側3輪と試作アイドラの実形状を描く側面図。単位は mm。"""

from argparse import ArgumentParser
from math import acos, atan2, hypot, sqrt
from pathlib import Path
from runpy import run_path

from build123d.exporters import Drawing
from cad_params import LINK_PITCH, ROAD_DIAMETER, ROAD_INSET, ROW_DROP, UPPER_DIAMETER


IDLER_TRAVEL = 6.0
GUIDE_LENGTH = 30.0
GUIDE_HEIGHT = 12.0
SLIDER_LENGTH = 35.0
SLIDER_HEIGHT = 8.0
CLAMP_SLOT_WIDTH = 3.4
ADJUSTER_LENGTH = 20.0


def track_length_change(outward):
    """左アイドラ単独の水平移動による履帯基準線周長の変化。左向きを正とする。"""
    radius_difference = (UPPER_DIAMETER - ROAD_DIAMETER) / 2

    def left_flank(inset):
        distance = hypot(inset, ROW_DROP)
        contact_angle = atan2(-ROW_DROP, inset) - acos(radius_difference / distance)
        return sqrt(distance**2 - radius_difference**2) + radius_difference * contact_angle

    return outward + left_flank(ROAD_INSET + outward) - left_flank(ROAD_INSET)


def project_side_outline(assembly):
    """組立を外側（+Z）から見た可視輪郭。"""
    projection = Drawing(
        assembly,
        look_at=(0, 0, 0),
        look_from=(0, 0, 1),
        look_up=(0, 1, 0),
        with_hidden=False,
    )
    # 接線とシルエットの両方として得られる同一の輪郭は一度だけ描く。
    outlines = {}
    for edge in projection.visible_lines.edges():
        samples = [
            tuple(round(value, 7) for value in edge.position_at(fraction))
            for fraction in (0, 0.5, 1)
        ]
        key = (round(edge.length, 7), min(tuple(samples), tuple(reversed(samples))))
        outlines.setdefault(key, edge)
    return list(outlines.values())


def build_side_view():
    """クローラの側面図に、下側3輪と左上アイドラの実形状を合わせる。"""
    directory = Path(__file__).resolve().parent
    crawler = run_path(str(directory / "sk_crawler.py"))
    row = run_path(str(directory / "as_road_wheel_row.py"))["build_assembly"](
        include_drive=False, include_idler=True,
    )
    # アイドラの締結部も含めた組立全体を投影し、簡略円は描かない。
    return crawler, project_side_outline(row), []


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--svg", metavar="PATH", help="側面図のSVG出力先")
    parser.add_argument("--idler-spec", action="store_true", help="調整機構の試作寸法と周長変化を表示")
    args = parser.parse_args()
    if args.idler_spec:
        inward = track_length_change(-IDLER_TRAVEL / 2)
        outward = track_length_change(IDLER_TRAVEL / 2)
        print(f"アイドラ軸の水平移動量 {IDLER_TRAVEL:g} mm（公称位置から ±{IDLER_TRAVEL / 2:g} mm）")
        print(f"固定ガイド {GUIDE_LENGTH:g} × {GUIDE_HEIGHT:g} mm、可動プレート {SLIDER_LENGTH:g} × {SLIDER_HEIGHT:g} mm（側面寸法）")
        print(f"M3クランプ長穴 {IDLER_TRAVEL + CLAMP_SLOT_WIDTH:g} × {CLAMP_SLOT_WIDTH:g} mm、押しねじ M3 × {ADJUSTER_LENGTH:g} mm")
        print(f"履帯周長の変化 {inward:+.1f} ～ {outward:+.1f} mm、全幅 {outward - inward:.1f} mm（約 {(outward - inward) / LINK_PITCH:.1f} コマ分）")
    if args.svg:
        crawler, road_outline, idler_outline = build_side_view()
        crawler["export_side_view"](args.svg, road_outline, idler_outline=idler_outline)
