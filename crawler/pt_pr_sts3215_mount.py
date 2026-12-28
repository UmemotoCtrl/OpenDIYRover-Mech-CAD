# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""STS3215のホーン側に付ける固定板。単位は mm。"""

from argparse import ArgumentParser
from math import acos, asin, atan2, degrees, hypot
from pathlib import Path
from runpy import run_path

from build123d import Align, Box, Compound, Cylinder, Edge, Face, Plane, Pos, Rot, Wire, export_step, extrude
from drive_params import (MOUNT_Z, PLATE_THICKNESS, SCREW_CLEARANCE_DIAMETER, HOLE_CENTERS_X, HOLE_CENTER_Y, HORN_X, BOSS_X, BOSS_Y, UPPER_BOSS_X, UPPER_BOSS_Y, LEFT_BOSS_X, LEFT_BOSS_Y, BOSS_CENTERS, BOSS_DIAMETER, BOSS_TOP_Z)

build_insert_bore = run_path(str(Path(__file__).resolve().parent.parent / "common/pt_sb_304550z.py"))["build_insert_bore"]

STEP_CLEARANCE = 0.5
INNER_Y = 7.0 + STEP_CLEARANCE
REAR_STEP_Z = 17.0  # 参考STEPの連結部直下にある段の上面
BRIDGE_CLEARANCE = 0.3
REAR_X = -22.298076
FRONT_X = 6.798076
OUTER_Y = 11.998076
HORN_RELIEF_RADIUS = 11.0052558883 + STEP_CLEARANCE
REINFORCEMENT_X = -8.5
REINFORCEMENT_WIDTH = 10.0
REINFORCEMENT_THICKNESS = 4.0
ALIGN_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def build_boss_ear_face():
    """固定板の角からボス外周への接線で耳の輪郭を作る。"""
    radius = BOSS_DIAMETER / 2
    front = (FRONT_X, OUTER_Y)
    rear = (REAR_X, OUTER_Y)
    upper = (UPPER_BOSS_X, UPPER_BOSS_Y)
    left = (LEFT_BOSS_X, LEFT_BOSS_Y)

    def tangent_angle(corner, center, side):
        dx = corner[0] - center[0]
        dy = corner[1] - center[1]
        return degrees(atan2(dy, dx) + side * acos(radius / hypot(dx, dy)))

    common_angle = degrees(atan2(upper[0] - left[0], left[1] - upper[1]))
    upper_arc = Edge.make_circle(
        radius, Plane(origin=(*upper, 0)),
        start_angle=tangent_angle(front, upper, 1),
        end_angle=common_angle,
    )
    left_arc = Edge.make_circle(
        radius, Plane(origin=(*left, 0)),
        start_angle=common_angle,
        end_angle=tangent_angle(rear, left, -1) % 360,
    )
    return Face(Wire([
        Edge.make_line((*front, 0), upper_arc.position_at(0)),
        upper_arc,
        Edge.make_line(upper_arc.position_at(1), left_arc.position_at(0)),
        left_arc,
        Edge.make_line(left_arc.position_at(1), (*rear, 0)),
        Edge.make_line((*rear, 0), (*front, 0)),
    ]))


def build_plates():
    """ホーン側から軸を上にして見たときの左右の板を返す。"""
    # 取付面の外縁にあるビス穴周りのふくらみは直線でつなぐ。
    horn_relief = Edge.make_circle(
        HORN_RELIEF_RADIUS,
        Plane(origin=(HORN_X, 0, MOUNT_Z)),
        start_angle=degrees(acos((FRONT_X - HORN_X) / HORN_RELIEF_RADIUS)),
        end_angle=180 - degrees(asin(INNER_Y / HORN_RELIEF_RADIUS)),
    )
    outer = Wire.make_polygon(
        [
            horn_relief.position_at(0),
            (FRONT_X, OUTER_Y, MOUNT_Z),
            (REAR_X, OUTER_Y, MOUNT_Z),
            (REAR_X, INNER_Y, MOUNT_Z),
            horn_relief.position_at(1),
        ],
        close=False,
    )
    outline = Wire([horn_relief, *outer.edges()])
    plate = extrude(Face(outline), amount=PLATE_THICKNESS, dir=(0, 0, 1))
    holes = [
        Pos(x, HOLE_CENTER_Y, MOUNT_Z)
        * Cylinder(
            SCREW_CLEARANCE_DIAMETER / 2,
            PLATE_THICKNESS,
            align=ALIGN_BOTTOM,
        )
        for x in HOLE_CENTERS_X
    ]
    left = plate.cut(*holes)
    right = left.mirror(Plane.XZ)
    left.label = "STS3215 left mounting plate"
    right.label = "STS3215 right mounting plate"
    return left, right


def build_mount(left_plate, right_plate):
    """左右の板に連結部、補強、ボスを付けて固定治具を作る。"""
    # 左右の板の内側を埋め、板と同じ高さまで連結する。
    bridge_z = REAR_STEP_Z + BRIDGE_CLEARANCE
    bridge_thickness = MOUNT_Z + PLATE_THICKNESS - bridge_z
    bridge = Pos((REAR_X + FRONT_X) / 2, 0, bridge_z) * Box(
        FRONT_X - REAR_X, 2 * INNER_Y + 1, bridge_thickness, align=ALIGN_BOTTOM
    )
    bridge -= Pos(HORN_X, 0, bridge_z) * Cylinder(
        HORN_RELIEF_RADIUS, bridge_thickness, align=ALIGN_BOTTOM
    )
    ear_face = build_boss_ear_face()
    ear = Pos(Z=MOUNT_Z) * extrude(ear_face, amount=PLATE_THICKNESS, dir=(0, 0, 1))
    # 元の幅と厚さのまま伸ばし、先端は耳の外周に合わせる。
    reinforcement = Pos(REINFORCEMENT_X, 0, bridge_z) * Box(
        REINFORCEMENT_WIDTH, 2 * OUTER_Y, REINFORCEMENT_THICKNESS, align=ALIGN_BOTTOM
    )
    ear_support = Pos(Z=bridge_z) * extrude(
        ear_face, amount=REINFORCEMENT_THICKNESS, dir=(0, 0, 1)
    )
    strip = Pos(REINFORCEMENT_X, 0, bridge_z) * Box(
        REINFORCEMENT_WIDTH, LEFT_BOSS_Y + BOSS_DIAMETER,
        REINFORCEMENT_THICKNESS, align=(Align.CENTER, Align.MIN, Align.MIN),
    )
    reinforcement = reinforcement.fuse(*ear_support.intersect(strip).solids())

    # 上ボスと左ボスの間をボス径の幅でつなぎ、補強バーと同じ高さにする。
    boss_span_x = UPPER_BOSS_X - LEFT_BOSS_X
    boss_span_y = UPPER_BOSS_Y - LEFT_BOSS_Y
    boss_link = (
        Pos(LEFT_BOSS_X, LEFT_BOSS_Y, bridge_z)
        * Rot(Z=degrees(atan2(boss_span_y, boss_span_x)))
        * Box(
            hypot(boss_span_x, boss_span_y),
            BOSS_DIAMETER,
            REINFORCEMENT_THICKNESS,
            align=(Align.MIN, Align.CENTER, Align.MIN),
        )
    )
    mount = left_plate.fuse(bridge, right_plate, reinforcement, boss_link, ear)
    boss_base_z = MOUNT_Z + PLATE_THICKNESS
    boss = Cylinder(
        BOSS_DIAMETER / 2, BOSS_TOP_Z - boss_base_z, align=ALIGN_BOTTOM
    )
    bore = Pos(Z=BOSS_TOP_Z) * build_insert_bore()
    for x, y in BOSS_CENTERS:
        mount = Compound(mount.fuse(Pos(x, y, boss_base_z) * boss).solids())
        mount = mount.cut(Pos(x, y) * bore)
    mount.label = "STS3215 mounting bracket"
    return mount


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output_directory", type=Path, help="STEPの出力先ディレクトリ")
    args = parser.parse_args()
    left, right = build_plates()
    export_step(left, args.output_directory / "pt_pr_sts3215_mount_left.step")
    export_step(right, args.output_directory / "pt_pr_sts3215_mount_right.step")
    export_step(build_mount(left, right), args.output_directory / "pt_pr_sts3215_mount.step")
