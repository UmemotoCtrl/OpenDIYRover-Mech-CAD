# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""左右クローラの組立。車体座標、単位 mm、+Y 前、Z=0 接地面。"""

from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import sys

from build123d import Color, Compound, Pos, export_step

DIRECTORY = Path(__file__).resolve().parent
ROOT = DIRECTORY.parent
shared = run_path(str(ROOT / "rover_placement.py"))


def place_parts(shape, transform, label=None):
    """各部品の階層と色を保って位置を変える。"""
    name = label or shape.label
    if shape.children:
        return Compound(label=name, children=[place_parts(child, transform) for child in shape.children])
    part = transform(shape)
    part.label, part.color = name, shape.color
    return part


def build_assembly():
    """両側のクローラと履帯を車体座標で返す。連結ブリッジは車体側に含める。"""
    sys.path.insert(0, str(DIRECTORY))
    try:
        layout = run_path(str(DIRECTORY / "sk_crawler.py"))
        build_side = run_path(str(DIRECTORY / "as_road_wheel_row.py"))["build_assembly"]
        side = build_side()
        track_model = run_path(str(DIRECTORY / "pt_track_envelope.py"))
        width = shared["TRACK_WIDTH"]
        track = Pos(Z=shared["TRACK_AXIAL_CENTER"] - width / 2) * track_model["build_track_envelope"](layout, width)
        track.label = "70100 track envelope"
        track.color = Color(0.19, 0.22, 0.25)
        placement = shared["left_crawler_placement"](side, layout, track)
        source = Compound(children=[*side.children, track])
        left = place_parts(source, lambda part: placement * part, "Left crawler")
        mirror = run_path(str(ROOT / "pt_mirrored_part.py"))["mirror_yz"]
        right = place_parts(left, mirror, "Right crawler")
    finally:
        sys.path.pop(0)
    return Compound(label="Crawler assembly", children=[left, right])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DIRECTORY)
    output = parser.parse_args().output_dir
    output.mkdir(parents=True, exist_ok=True)
    export_step(build_assembly(), output / "as_crawlers.step")
