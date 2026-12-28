# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""フレーム内側の4点をつなぐインサート用ボスと枠。単位 mm。"""

from pathlib import Path
from runpy import run_path

from build123d import Align, Box, Cylinder, Pos


DIRECTORY = Path(__file__).resolve().parent
build_bolt_clearance_hole = run_path(str(DIRECTORY.parent / "common/bolt_clearance_hole.py"))["build_bolt_clearance_hole"]
build_insert_bore = run_path(str(DIRECTORY.parent / "common/pt_sb_304550z.py"))["build_insert_bore"]
build_countersink = run_path(str(DIRECTORY.parent / "common/pt_countersunk_bolt.py"))["build_countersink"]
BOSS_DIAMETER = 10.0
BOSS_LENGTH = 13.0
FRAME_GAP = 5.0
BAR_SIZE = 10.0
# 車体組立で水平フレーム外面 X=±36 mm に合うよう内側面を逃がす。
INNER_FACE_RELIEF = 2.2
LOWER_SERVO_EXTENSION = 10.0
CORNER_RADIUS = 5.0
layout = run_path(str(DIRECTORY / "assembly_params.py"))
UPPER_EDGE_Y = layout["UPPER_EDGE_Y"]


def build_bridge(positions):
    """ボス端面を Z=0、連結棒を Z=-15〜-5 に置く。"""
    xs = sorted({round(p[0], 6) for p in positions})
    ys = sorted({round(p[1], 6) for p in positions})
    zs = {round(p[2], 6) for p in positions}
    if len(positions) != 4 or len(xs) != 2 or len(ys) != 2 or len(zs) != 1:
        raise ValueError("Expected four coplanar rectangular frame fasteners")
    z = zs.pop()
    align = (Align.CENTER, Align.CENTER, Align.MAX)
    bosses = [Pos(x, y, z) * Cylinder(BOSS_DIAMETER / 2, BOSS_LENGTH, align=align)
              for x, y, _ in positions]
    x_mid, y_mid = sum(xs) / 2, sum(ys) / 2
    bar_z = z - FRAME_GAP - BAR_SIZE / 2
    if UPPER_EDGE_Y < ys[1] + BAR_SIZE / 2:
        raise ValueError("Holder top is below the upper frame bar")
    upper_bottom = ys[1] - BAR_SIZE / 2
    upper_height = UPPER_EDGE_Y - upper_bottom
    # サーボ（駆動輪）はクローラ座標の +X 側。
    bars = [Pos(x_mid + LOWER_SERVO_EXTENSION / 2, ys[0], bar_z)
            * Box(xs[1] - xs[0] + BAR_SIZE + LOWER_SERVO_EXTENSION, BAR_SIZE, BAR_SIZE)]
    bars += [Pos(x_mid, (upper_bottom + UPPER_EDGE_Y) / 2, bar_z)
             * Box(xs[1] - xs[0] + BAR_SIZE, upper_height, BAR_SIZE)]
    bars += [Pos(x, y_mid, bar_z) * Box(BAR_SIZE, ys[1] - ys[0], BAR_SIZE) for x in xs]
    # 上面から車体上方へ突出。左側（アイドラ側）を A、駆動側を B とする。
    projections = [
        Pos(xs[0], UPPER_EDGE_Y + 5.0, bar_z) * Box(10.0, 10.0, 10.0),
        Pos(xs[1], UPPER_EDGE_Y + 5.0, bar_z) * Box(20.0, 10.0, 10.0),
    ]
    bridge = bosses[0].fuse(*bosses[1:], *bars, *projections)
    # 正面から見た外周の指定8角。厚み方向の辺にフィレットを施す。
    corners = [(xs[0] - 5, UPPER_EDGE_Y + 10, 1, -1), (xs[0] + 5, UPPER_EDGE_Y + 10, -1, -1),
               (xs[1] - 10, UPPER_EDGE_Y + 10, 1, -1), (xs[1] + 10, UPPER_EDGE_Y + 10, -1, -1),
               (xs[1] + 10, UPPER_EDGE_Y, -1, 1), (xs[0] - 5, ys[0] - 5, 1, 1),
               (xs[1] + 15, ys[0] - 5, -1, 1), (xs[1] + 15, ys[0] + 5, -1, -1)]
    r = CORNER_RADIUS
    cutters = []
    for x, y, dx, dy in corners:
        square = Pos(x + dx * r / 2, y + dy * r / 2, bar_z) * Box(r, r, BAR_SIZE)
        disk = Pos(x + dx * r, y + dy * r, bar_z) * Cylinder(r, BAR_SIZE + 2)
        cutters.append(square.cut(disk))
    bridge = bridge.cut(*cutters)
    bores = [Pos(x, y, z) * build_insert_bore()
             for x, y, _ in positions]
    # 突出部の各 10 mm 角の中心に取付穴を配置する。
    mount_positions = [
        (xs[0], UPPER_EDGE_Y + 5.0),
        (xs[1] - 5.0, UPPER_EDGE_Y + 5.0),
        (xs[1] + 5.0, UPPER_EDGE_Y + 5.0),
        (xs[1] + 10.0, ys[0]),
    ]
    mount_holes = [Pos(x, y, bar_z - (BAR_SIZE + 2.0) / 2) * build_bolt_clearance_hole(3, BAR_SIZE + 2.0)
                   for x, y in mount_positions]
    # クローラ側は連結棒の +Z 面。小径側を下に向けた 90° の皿ザグリ。
    countersinks = [
        Pos(x, y, bar_z + BAR_SIZE / 2) * build_countersink(3)
        for x, y in mount_positions
    ]
    bridge = bridge.cut(*bores, *mount_holes, *countersinks).solid()
    # クローラ座標の -Z 側が車体内側。ボスと取付穴の中心は動かさない。
    bounds = bridge.bounding_box()
    relief = Pos(bounds.center().X, bounds.center().Y, bounds.min.Z + INNER_FACE_RELIEF / 2) * Box(
        bounds.size.X + 2, bounds.size.Y + 2, INNER_FACE_RELIEF
    )
    bridge = bridge.cut(relief).solid()
    bridge.label = "Frame insert bridge"
    return bridge
