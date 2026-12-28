# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""車体フレーム、左右連結ブリッジ、バッテリーと固定部品。車体座標、単位 mm。"""
from argparse import ArgumentParser
from math import atan2, degrees
from pathlib import Path
from runpy import run_path
import sys

from build123d import Color, Compound, Pos, Rot, export_step

DIRECTORY = Path(__file__).resolve().parent
ROOT = DIRECTORY.parent
CRAWLER = ROOT / "crawler"
body_layout = run_path(str(DIRECTORY / "assembly_params.py"))
shared = run_path(str(ROOT / "rover_placement.py"))


def place_parts(shape, transform):
    """子部品の階層と色を保って変換する。"""
    if shape.children:
        return Compound(label=shape.label, children=[place_parts(child, transform) for child in shape.children])
    result = transform(shape)
    result.label, result.color = shape.label, shape.color
    return result


def with_side_inserts(frame, inner_face_x, hole_ys, hole_z, insert, placement=None):
    """左右の側面にインサートを独立した部品として配置する。"""
    placement = placement or Pos()
    parts = [frame]
    for sign in (-1, 1):
        for y in hole_ys:
            part = placement * Pos(sign * abs(inner_face_x), y, hole_z) * Rot(Y=sign * 90) * insert
            part.label = "SB-304550Z brass insert"
            part.color = Color(0.76, 0.54, 0.24)
            parts.append(part)
    return Compound(label=frame.label, children=parts)


def build_bridge_parts(side):
    """クローラ座標で片側のブリッジ、インサートと皿ねじを組み立てる。"""
    bridge_model = run_path(str(DIRECTORY / "pt_pr_frame_insert_bridge.py"))
    insert_model = run_path(str(ROOT / "common/pt_sb_304550z.py"))
    positions = body_layout["frame_nut_positions"](side)
    bridge = bridge_model["build_bridge"](positions)
    bridge.color = Color(0.12, 0.38, 0.78)
    parts = [bridge]
    for x, y, z in positions:
        part = Pos(x, y, z) * insert_model["build_sb_304550z"]()
        part.label = "SB-304550Z brass insert"
        part.color = Color(0.76, 0.54, 0.24)
        parts.append(part)
    xs = sorted({round(p[0], 6) for p in positions})
    ys = sorted({round(p[1], 6) for p in positions})
    z = positions[0][2]
    mounts = [(xs[0], body_layout["UPPER_EDGE_Y"] + 5),
              (xs[1] - 5, body_layout["UPPER_EDGE_Y"] + 5),
              (xs[1] + 5, body_layout["UPPER_EDGE_Y"] + 5),
              (xs[1] + 10, ys[0])]
    bolt_model = run_path(str(ROOT / "common/pt_countersunk_bolt.py"))
    for x, y in mounts:
        bolt = Pos(x, y, z - 6.5) * bolt_model["build_countersunk_bolt"](3.0, 15.0)
        bolt.label = "M3 x 15 countersunk bridge bolt"
        bolt.color = Color(0.33, 0.35, 0.38)
        parts.append(bolt)
    return parts


def build_assembly():
    """全体配置と同じ座標で、車体側の構成部品のみを返す。"""
    sys.path.insert(0, str(CRAWLER))
    try:
        layout = run_path(str(CRAWLER / "sk_crawler.py"))
        side = run_path(str(CRAWLER / "as_road_wheel_row.py"))["build_assembly"]()
        track_model = run_path(str(CRAWLER / "pt_track_envelope.py"))
        width = shared["TRACK_WIDTH"]
        track = Pos(Z=shared["TRACK_AXIAL_CENTER"] - width / 2) * track_model["build_track_envelope"](layout, width)
        placement = shared["left_crawler_placement"](side, layout, track)
        left = Compound(label="Left body bridge", children=[
            place_parts(part, lambda p: placement * p) for part in build_bridge_parts(side)
        ])
        mirror = run_path(str(ROOT / "pt_mirrored_part.py"))["mirror_yz"]
        right = Compound(label="Right body bridge", children=[
            place_parts(place_parts(part, lambda p: placement * p), mirror)
            for part in build_bridge_parts(side)
        ])
        insert = run_path(str(ROOT / "common/pt_sb_304550z.py"))["build_sb_304550z"]()
    finally:
        sys.path.pop(0)

    model = run_path(str(DIRECTORY / "pt_pr_four_point_frame.py"))
    frame = model["build_horizontal_frame"]()
    rear = model["build_rear_frame"]()
    if not frame.is_valid or not rear.is_valid:
        raise ValueError("Frame geometry is invalid")
    frame.label, rear.label = "10x10 four-point frame", "10x10 second four-point frame"
    frame.color = rear.color = Color(0.68, 0.7, 0.72)
    frame = with_side_inserts(frame, 36.0, (27.34652394888115, -22.34652305111885), 58.6, insert)
    top_inserts = []
    for x, y in body_layout["TOP_INSERT_POSITIONS"]:
        part = Pos(x, y, 63.6) * insert
        part.label = "SB-304550Z top insert"
        part.color = Color(0.76, 0.54, 0.24)
        top_inserts.append(part)
    frame = Compound(label=frame.label, children=[*frame.children, *top_inserts])
    rear = with_side_inserts(
        rear, 36.0, (-22.439696967650878, 22.439696967650878), 0, insert,
        Pos(0, -34.84652305111885, 36.3) * Rot(X=degrees(atan2(44.6, 5.0))))
    nut_shape = run_path(str(ROOT / "common/pt_hex_nut.py"))["build_hex_nut"](3.0)
    nut_z = nut_shape.bounding_box().min.Z
    screws = []
    for x, y in body_layout["HOLDER_HOLES"]:
        nut = Pos(x, y, 63.6 - nut_z) * nut_shape
        nut.label = "M3 hex nut - holder"
        nut.color = Color(0.62, 0.64, 0.67)
        screws.append(nut)
    # 全体配置と同じ向き・位置でバッテリーとホルダーを配置する。
    battery = run_path(str(DIRECTORY / "as_makita_bl1015.py"))["build_assembly"]()
    battery = place_parts(battery, lambda part: Rot(Y=180) * part)
    bounds = battery.bounding_box()
    battery_placement = Pos(Y=19.0 - bounds.center().Y, Z=8.0 - bounds.min.Z)
    battery = place_parts(battery, lambda part: battery_placement * part)
    return Compound(label="Body assembly", children=[left, right, battery, frame, rear, *screws])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DIRECTORY)
    parser.add_argument("--bridge-only", action="store_true", help="連結ブリッジの単体 STEP を出力")
    args = parser.parse_args()
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    if args.bridge_only:
        sys.path.insert(0, str(CRAWLER))
        try:
            side = run_path(str(CRAWLER / "as_road_wheel_row.py"))["build_assembly"]()
            bridge_model = run_path(str(DIRECTORY / "pt_pr_frame_insert_bridge.py"))
            bridge = bridge_model["build_bridge"](body_layout["frame_nut_positions"](side))
        finally:
            sys.path.pop(0)
        export_step(bridge, output / "pt_pr_frame_insert_bridge.step")
    else:
        export_step(build_assembly(), output / "as_body.step")


if __name__ == "__main__":
    main()
