# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""下側3輪の内側・外側支持フレーム。単位は mm。"""

from argparse import ArgumentParser
from math import asin, atan2, cos, hypot, pi, radians, sin, sqrt
from pathlib import Path
from runpy import run_path

from build123d import (
    Align, Axis, Box, Compound, Cylinder, Edge, Face, Plane, Pos, Rot, Wire, export_step, extrude,
)
from cad_params import (
    BASE_DIAMETER,
    BASE_THICKNESS,
    BOSS_LENGTH,
    ROAD_DIAMETER,
    ROAD_INSET,
    ROW_DROP,
    SPROCKET_TIP_DIAMETER,
    UPPER_DIAMETER,
)
from drive_params import HORN_X, BOSS_X, BOSS_Y, UPPER_BOSS_X, UPPER_BOSS_Y, BOSS_DIAMETER
from frame_fasteners import frame_fastener_positions, servo_seat_positions, upper_frame_fastener_positions

build_bolt_clearance_hole = run_path(str(Path(__file__).resolve().parent.parent / "common/bolt_clearance_hole.py"))["build_bolt_clearance_hole"]

SPROCKET_CLEARANCE = 2.0
# 歯先の平面両端は公称歯先半径より約 0.003 mm 外側に出る。
SPROCKET_TIP_CORNER_ALLOWANCE = 0.01


def build_seat_arc(extension_bottom_y):
    """サーボ軸と同心の円弧を上側ボス座から直線の延長部までつなぐ。"""
    lower_x = BOSS_X - HORN_X
    upper_x = UPPER_BOSS_X - HORN_X
    radius = hypot(lower_x, BOSS_Y)
    start = atan2(UPPER_BOSS_Y, upper_x)
    outer = radius + BOSS_DIAMETER / 2
    inner = radius - BOSS_DIAMETER / 2
    # 内外の円弧を直線部の下縁まで延ばし、同じ高さで閉じる。
    outer_end = pi - asin(extension_bottom_y / outer)
    inner_end = pi - asin(extension_bottom_y / inner)

    def point(r, angle):
        return (r * cos(angle), r * sin(angle))

    outline = Wire([
        Edge.make_three_point_arc(
            point(outer, start), point(outer, (start + outer_end) / 2), point(outer, outer_end)
        ),
        Edge.make_line(point(outer, outer_end), point(inner, inner_end)),
        Edge.make_three_point_arc(
            point(inner, inner_end), point(inner, (start + inner_end) / 2), point(inner, start)
        ),
        Edge.make_line(point(inner, start), point(outer, start)),
    ])
    return extrude(Face(outline), amount=BASE_THICKNESS, dir=(0, 0, 1))


def build_seat_web(centers, radius, rail_end_x, rail_top_y):
    """左ボス外周から下側の水平フレームへ垂線を下ろす。"""
    lower, left, upper = centers
    dx = upper.X - left.X
    dy = upper.Y - left.Y
    scale = radius / hypot(dx, dy)
    left_edge_x = left.X - radius
    outline = Wire.make_polygon([
        (left_edge_x, rail_top_y, 0),
        (left_edge_x, left.Y, 0),
        (left.X - dy * scale, left.Y + dx * scale, 0),
        (upper.X - dy * scale, upper.Y + dx * scale, 0),
        upper,
        lower,
        (rail_end_x, rail_top_y, 0),
    ])
    return extrude(Face(outline), amount=BASE_THICKNESS, dir=(0, 0, 1))


def build_idler_guide_mount(idler_model, left_wheel):
    """ガイド取付座から左転輪フレームまで、外接線とその平行線でつなぐ。"""
    diameter = idler_model["GUIDE_MOUNT_RING_DIAMETER"]
    radius = diameter / 2
    origin = Pos(idler_model["GUIDE_CENTER_X"], 0, BASE_THICKNESS / 2)
    left, right = [origin * position for position in idler_model["guide_mount_hole_positions"]()]
    left_center, right_center = left.position, right.position
    link = Pos((left_center.X + right_center.X) / 2, left_center.Y, left_center.Z) * Box(
        right_center.X - left_center.X, diameter, BASE_THICKNESS,
    )
    end = Cylinder(radius, BASE_THICKNESS)

    wheel_center = left_wheel.position
    wheel_radius = BASE_DIAMETER / 2
    dx, dy = left_center.X - wheel_center.X, left_center.Y - wheel_center.Y
    distance = hypot(dx, dy)
    radial = (wheel_radius - radius) / distance
    lateral = sqrt(1 - radial**2)
    normal_x = (dx * radial - dy * lateral) / distance
    normal_y = (dy * radial + dx * lateral) / distance
    left_top = (left_center.X + radius * normal_x, left_center.Y + radius * normal_y)
    left_bottom = (wheel_center.X + wheel_radius * normal_x, wheel_center.Y + wheel_radius * normal_y)
    right_top = (right_center.X - radius * normal_x, right_center.Y - radius * normal_y)
    slope = (left_top[0] - left_bottom[0]) / (left_top[1] - left_bottom[1])
    right_bottom = (right_top[0] + (left_bottom[1] - right_top[1]) * slope, left_bottom[1])
    web = extrude(
        Face(Wire.make_polygon([left_top, left_bottom, right_bottom, right_top])),
        amount=BASE_THICKNESS,
        dir=(0, 0, 1),
    )

    bore = Cylinder(idler_model["GUIDE_MOUNT_HOLE_DIAMETER"] / 2, BASE_THICKNESS + 2)
    return link.fuse(left * end, right * end, web).cut(left * bore, right * bore)


def build_rack_mount(idler_model, frame, row_y, right_x):
    """ラック右側の取付座を、下フレームと右側フレームへつなぐ。"""
    radius = idler_model["GUIDE_MOUNT_RING_DIAMETER"] / 2
    bottom, top = idler_model["rack_mount_hole_positions"]()
    center_x = bottom.position.X
    center_y = (bottom.position.Y + top.position.Y) / 2
    vertical = Pos(center_x, (row_y + top.position.Y) / 2) * Box(
        2 * radius, top.position.Y - row_y, BASE_THICKNESS,
    )
    horizontal = Pos((center_x + right_x) / 2, center_y) * Box(
        right_x - center_x, 2 * radius, BASE_THICKNESS,
    )
    end = Cylinder(radius, BASE_THICKNESS)
    bore = Cylinder(idler_model["GUIDE_MOUNT_HOLE_DIAMETER"] / 2, BASE_THICKNESS + 2)
    mount = vertical.fuse(horizontal, bottom * end, top * end).cut(bottom * bore, top * bore)

    # 元フレームの外形内には足さず、止まり穴や取付穴を保持する。
    back_face, = frame.faces().filter_by_position(Axis.Z, 0, 0)
    footprint = extrude(Face(back_face.outer_wire()), amount=BASE_THICKNESS, dir=(0, 0, 1))
    return (Pos(Z=BASE_THICKNESS / 2) * mount).cut(footprint)


def build_frame():
    """クローラ側面図のXY座標に合わせ、支持部背面をZ=0とする。"""
    directory = Path(__file__).resolve().parent
    layout = run_path(str(directory / "sk_crawler.py"))

    pitch = layout["road_spacing"]
    row_y = -ROW_DROP
    drive_x = layout["upper_spacing"]
    middle_x = drive_x / 2
    rail_end_x = middle_x + pitch
    rail_radius = BASE_DIAMETER / 2
    align = (Align.CENTER, Align.CENTER, Align.MIN)

    # 両端の丸みは既存ボスの根元で形成する。
    frame = Pos(middle_x, row_y) * Box(
        2 * pitch, BASE_DIAMETER, BASE_THICKNESS, align=align
    )
    # サーボの長手側面と平行に伸ばし、駆動軸と同心の円弧で先端を切り欠く。
    extension_angle = layout["servo_body_angle"](
        ROAD_INSET, ROW_DROP, (UPPER_DIAMETER - ROAD_DIAMETER) / 2
    ) + 180
    angle = radians(extension_angle)
    shaft_along = ROAD_INSET * cos(angle) + ROW_DROP * sin(angle)
    extension_center_y = ROAD_INSET * sin(angle) - ROW_DROP * cos(angle)
    clearance_radius = (
        SPROCKET_TIP_DIAMETER / 2 + SPROCKET_TIP_CORNER_ALLOWANCE + SPROCKET_CLEARANCE
    )
    extension = (
        Pos(rail_end_x, row_y)
        * Rot(Z=extension_angle)
        * Box(
            shaft_along,
            BASE_DIAMETER,
            BASE_THICKNESS,
            align=(Align.MIN, Align.CENTER, Align.MIN),
        )
    )
    drive_clearance = Pos(drive_x, 0, -1) * Cylinder(
        clearance_radius, BASE_THICKNESS + 2, align=align
    )
    frame += extension.cut(drive_clearance)
    support = Cylinder(BASE_DIAMETER / 2, BASE_THICKNESS, align=align)
    bore = Pos(Z=-1) * build_bolt_clearance_hole(3, BASE_THICKNESS + BOSS_LENGTH + 2)
    # 水平フレームと結合した部分も含め、軸穴を切り抜く。
    for offset in (-pitch, 0, pitch):
        center = Pos(middle_x + offset, row_y)
        frame += center * support
        frame -= center * bore

    seat_alignment = Pos(drive_x, 0) * Rot(Z=extension_angle)
    seat_radius = BOSS_DIAMETER / 2
    seat = Cylinder(seat_radius, BASE_THICKNESS, align=align)
    seat_positions = servo_seat_positions(seat_alignment)
    seat_web = build_seat_web(
        [position.position for position in seat_positions],
        seat_radius,
        rail_end_x,
        row_y + rail_radius,
    )
    frame = frame.fuse(
        seat_alignment * build_seat_arc(extension_center_y - rail_radius),
        seat_web,
        *(position * seat for position in seat_positions),
    )

    # 取付穴を開ける前に、背面に残る三角形の隙間を埋める。
    back_face, = frame.faces().filter_by_position(Axis.Z, 0, 0)
    openings = back_face.inner_wires()
    opening = max(openings, key=lambda wire: Face(wire).area)
    # 右転輪付近、サーボ取付座との接続部に残る小さな隙間も埋める。
    gaps = [wire for wire in openings if wire != opening
            and drive_x - 23 < Face(wire).center().X < drive_x - 18
            and -23 < Face(wire).center().Y < -18]
    fills = [extrude(Face(wire), amount=BASE_THICKNESS, dir=(0, 0, 1))
             for wire in [opening, *gaps]]
    frame = Compound(frame.fuse(*fills).solids())

    seat_bore = build_bolt_clearance_hole(3, BASE_THICKNESS)
    link_bore = build_bolt_clearance_hole(3, BASE_THICKNESS)
    link_positions = frame_fastener_positions(middle_x, pitch)
    # ブリッジ下側の皿ねじへ工具を通す穴。
    bridge_tool_hole = Pos(middle_x + pitch / 2 + 10.0, row_y, -1) * Cylinder(
        1.5, BASE_THICKNESS + 2, align=align
    )
    frame = frame.cut(
        *(position * seat_bore for position in seat_positions),
        *(position * link_bore for position in link_positions),
    )
    # アイドラから上辺、左転輪、中央転輪へ幅10 mmの3本でつなぐ。
    def bar(x1, y1, x2, y2):
        length = hypot(x2 - x1, y2 - y1)
        return (Pos(x1, y1) * Rot(Z=atan2(y2 - y1, x2 - x1) * 180 / pi)
                * Box(length, 10.0, BASE_THICKNESS,
                      align=(Align.MIN, Align.CENTER, Align.MIN)))

    frame = frame.fuse(
        support,
        bar(0, 0, rail_end_x, 0),
        bar(0, 0, middle_x - pitch, row_y),
        bar(middle_x, 0, middle_x, row_y),
    )
    # バーとの結合で埋まった車軸穴とフレーム締結穴を再加工する。
    return frame.cut(
        bore, *(Pos(middle_x + offset, row_y) * bore for offset in (-pitch, 0, pitch)),
        *(position * seat_bore for position in seat_positions),
        *(position * link_bore for position in link_positions),
        *(position * link_bore for position in upper_frame_fastener_positions(middle_x, pitch)),
        bridge_tool_hole,
        drive_clearance,
    )


def build_inner_frame():
    """サーボ固定ボルトを通す内側フレーム。"""
    return build_frame()


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent,
                        help="共通フレームの STEP の出力先ディレクトリ")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    export_step(build_inner_frame(), args.output_dir / "pt_pr_road_wheel_inner_frame.step")
