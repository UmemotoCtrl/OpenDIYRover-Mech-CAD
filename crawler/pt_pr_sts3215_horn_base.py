# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""STS3215-C044の円形ホーンに被せる治具ベース。単位は mm。"""

from argparse import ArgumentParser
from math import hypot
from pathlib import Path
from runpy import run_path

from build123d import Align, Cone, Cylinder, Pos, export_step
from drive_params import HORN_POCKET_DEPTH, SPROCKET_AXLE_END_Z, SPROCKET_HOLE_PCD, SPROCKET_MOUNTING_POSITIONS


build_bolt_clearance_hole = run_path(str(Path(__file__).resolve().parent.parent / "common/bolt_clearance_hole.py"))["build_bolt_clearance_hole"]

BASE_THICKNESS = 4.0
HORN_POCKET_DIAMETER = 20.25  # 呼び外径19.95に対する直径すきま0.30
# サーボ参照STEPの出力軸から近い側のフレーム固定穴までのオフセット。
FRAME_SCREW_AXIS_RADIUS = hypot(8.3, 10.25)
FRAME_SCREW_HEAD_DIAMETER = 6.0
FRAME_SCREW_PROTRUSION = 3.0  # サーボ取付耳の出力軸側の面から頭の先端まで。
HORN_FACE_ABOVE_MOUNTING_EAR = 2.8
FRAME_SCREW_CLEARANCE = 1.0
HORN_HOLE_PCD = 14.0
CENTER_ACCESS_DIAMETER = 7.0
SPROCKET_MOUNT_DIAMETER = 22.5  # PCD 17 の旧φ5.5ボスの外周に合わせる。
HORN_TOOL_ACCESS_DIAMETER = 6.5  # ホーン固定ねじの頭と工具を通す試作寸法。
M3_TAPPING_PILOT_DIAMETER = 2.5  # 試作用。使用するビスと造形条件で調整する。
M3_TAPPING_PILOT_DEPTH = 7.0
M3_TAPPING_ENTRY_CHAMFER = 0.4
SPROCKET_MOUNT_EDGE_CHAMFER = 0.5
SPROCKET_LOCATOR_DIAMETER = 6.65  # 実測φ6.35に対する直径すきま0.30
# 駆動輪モデルの軸端からウェブまでの距離。ウェブ断面は暫定形状。
SPROCKET_WEB_INNER_RADIUS = 3.6
SPROCKET_WEB_INNER_DISTANCE = 10.25
SPROCKET_WEB_OUTER_RADIUS = 12.83
SPROCKET_WEB_OUTER_DISTANCE = 9.67


def build_base(pilot_diameter=M3_TAPPING_PILOT_DIAMETER):
    """ホーン側を Z=0、接続部材側を +Z とする。"""
    bottom = (Align.CENTER, Align.CENTER, Align.MIN)
    # 固定ビスとのすきまを取れる高さから、胴部外径まで45°で広げる。
    mount_radius = SPROCKET_MOUNT_DIAMETER / 2
    relief_radius = (
        FRAME_SCREW_AXIS_RADIUS - FRAME_SCREW_HEAD_DIAMETER / 2 - FRAME_SCREW_CLEARANCE
    )
    relief_height = (
        FRAME_SCREW_PROTRUSION + FRAME_SCREW_CLEARANCE
        - HORN_FACE_ABOVE_MOUNTING_EAR + HORN_POCKET_DEPTH
    )
    taper_height = mount_radius - relief_radius
    taper_top = relief_height + taper_height
    base = Cylinder(relief_radius, relief_height, align=bottom).fuse(
        Pos(0, 0, relief_height) * Cone(
            relief_radius, mount_radius, taper_height, align=bottom,
        ),
        Pos(0, 0, taper_top) * Cylinder(
            mount_radius, BASE_THICKNESS - taper_top, align=bottom,
        ),
    )
    pocket = Cylinder(HORN_POCKET_DIAMETER / 2, HORN_POCKET_DEPTH, align=bottom)
    access = Cylinder(CENTER_ACCESS_DIAMETER / 2, BASE_THICKNESS, align=bottom)
    screw_hole = build_bolt_clearance_hole(3, BASE_THICKNESS)
    radius = HORN_HOLE_PCD / 2
    positions = [(radius, 0), (0, radius), (-radius, 0), (0, -radius)]
    holes = [Pos(x, y) * screw_hole for x, y in positions]
    base = base.cut(pocket, access, *holes)

    # 70229 の8穴を一つおきに使用し、ホーンの4穴から45°ずらす。
    # 面取り後の平面外周がウェブに当たる高さに合わせる。
    seating_radius = mount_radius - SPROCKET_MOUNT_EDGE_CHAMFER
    web_fraction = (seating_radius - SPROCKET_WEB_INNER_RADIUS) / (
        SPROCKET_WEB_OUTER_RADIUS - SPROCKET_WEB_INNER_RADIUS
    )
    mount_top_z = SPROCKET_AXLE_END_Z + SPROCKET_WEB_INNER_DISTANCE + web_fraction * (
        SPROCKET_WEB_OUTER_DISTANCE - SPROCKET_WEB_INNER_DISTANCE
    )
    mount_height = mount_top_z - BASE_THICKNESS
    straight_height = mount_height - SPROCKET_MOUNT_EDGE_CHAMFER
    mount = Cylinder(mount_radius, straight_height, align=bottom).fuse(
        Pos(0, 0, straight_height) * Cone(
            mount_radius, seating_radius,
            SPROCKET_MOUNT_EDGE_CHAMFER, align=bottom,
        )
    )
    locator_bore = Cylinder(SPROCKET_LOCATOR_DIAMETER / 2, mount_height, align=bottom)
    transition_height = (CENTER_ACCESS_DIAMETER - SPROCKET_LOCATOR_DIAMETER) / 2
    locator_transition = Cone(
        CENTER_ACCESS_DIAMETER / 2, SPROCKET_LOCATOR_DIAMETER / 2,
        transition_height, align=bottom,
    )
    tool_access = Cylinder(HORN_TOOL_ACCESS_DIAMETER / 2, mount_height, align=bottom)
    tool_holes = [Pos(x, y) * tool_access for x, y in positions]
    base = base.fuse(
        Pos(0, 0, BASE_THICKNESS) * mount.cut(locator_bore, locator_transition, *tool_holes)
    )

    pilot_bottom_z = mount_top_z - M3_TAPPING_PILOT_DEPTH
    pilot = Cylinder(pilot_diameter / 2, M3_TAPPING_PILOT_DEPTH, align=bottom)
    pilots = [Pos(x, y, pilot_bottom_z) * pilot for x, y in SPROCKET_MOUNTING_POSITIONS]
    entry = Cone(
        pilot_diameter / 2, pilot_diameter / 2 + M3_TAPPING_ENTRY_CHAMFER,
        M3_TAPPING_ENTRY_CHAMFER, align=bottom,
    )
    entries = [
        Pos(x, y, mount_top_z - M3_TAPPING_ENTRY_CHAMFER) * entry
        for x, y in SPROCKET_MOUNTING_POSITIONS
    ]
    base = base.cut(*pilots, *entries)

    base.label = "STS3215-C044 horn to Tamiya 70229 adapter"
    return base


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", help="出力先の STEP ファイル")
    parser.add_argument("--pilot-diameter", type=float, default=M3_TAPPING_PILOT_DIAMETER,
                        help="M3 タッピングビス用下穴の直径 (mm)")
    args = parser.parse_args()
    if not 0 < args.pilot_diameter < 3:
        parser.error("--pilot-diameter は 0 mm より大きく 3 mm 未満にしてください")
    export_step(build_base(args.pilot_diameter), args.output)
