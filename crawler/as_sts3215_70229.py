# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""STS3215サーボ、固定治具、ホーン治具、タミヤ70229駆動輪の組立。単位は mm。"""

from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from build123d import Align, Box, Color, Compound, Cylinder, Pos, Rot, export_step
from drive_params import (HORN_X, HORN_POCKET_DEPTH, SPROCKET_AXLE_END_Z,
                          MOUNT_Z, PLATE_THICKNESS, HOLE_CENTER_Y, HOLE_CENTERS_X,
                          BOSS_CENTERS, BOSS_TOP_Z, SPROCKET_MOUNTING_POSITIONS)
from frame_fasteners import (
    M3_TAPPING_SCREW_LENGTH,
    PA2_TAPPING_SCREW_LENGTH,
    build_sb_304550z,
)


# 参照STEPのホーン中心は (12.5, 0)、外側端面は Z=18.7。
# ホーンのPCD14の4穴は参照STEPのXY軸に対して45°ずれている。
HORN_FACE_Z = 18.7
HORN_ANGLE = 45.0


def build_servo_approximation():
    """ST-3215-C044 寸法図を参照した配置確認用の概略形状。単位 mm。"""
    # 本体 45.23 x 24.73 x 29。ホーン、コネクタ形状は概略。
    body = Pos(0, 0, -13.1) * Box(45.23, 24.73, 29.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    holes = [Pos(x, y, z) * Cylinder(1.0, 4.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
             for x in (-16.5, 4.2) for y in (-10.25, 10.25) for z in (-13.1, 11.9)]
    body = body.cut(*holes)
    horn = Pos(HORN_X, 0, 15.9) * Cylinder(2.95, 0.3, align=(Align.CENTER, Align.CENTER, Align.MIN))
    rear_horn = Pos(HORN_X, 0, -17.2) * Cylinder(3.0, 4.1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    connectors = [Pos(0, y, -14.1) * Box(4.0, 8.0, 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
                  for y in (-4.3, 4.3)]
    return body.fuse(horn, rear_horn, *connectors)


def build_front_horn():
    """C044 出力軸用ホーンの概略。ねじ山とセレーションは省略。"""
    bottom = (Align.CENTER, Align.CENTER, Align.MIN)
    horn = Pos(HORN_X, 0, HORN_FACE_Z - 2.5) * Cylinder(19.95 / 2, 2.5, align=bottom)
    holes = [Pos(HORN_X, 0, HORN_FACE_Z - 2.5) * Cylinder(1.6, 2.5, align=bottom)]
    holes += [Pos(HORN_X, 0, HORN_FACE_Z - 2.5) * Rot(Z=HORN_ANGLE + angle) * Pos(7, 0, 0)
              * Cylinder(1.5, 2.5, align=bottom) for angle in (0, 90, 180, 270)]
    horn = horn.cut(*holes)
    horn.label = "STS3215 front horn - approximate"
    horn.color = Color(0.7, 0.7, 0.7)
    return horn


def build_rear_horn():
    """C044 裏軸用ホーンの概略。ねじ山は省略。"""
    bottom = (Align.CENTER, Align.CENTER, Align.MIN)
    horn = (Pos(HORN_X, 0, -17.2) * Cylinder(19.95 / 2, 2.1, align=bottom)).fuse(
        Pos(HORN_X, 0, -15.1) * Cylinder(4.5, 1.0, align=bottom))
    holes = [Pos(HORN_X, 0, -17.2) * Cylinder(6.05 / 2, 3.1, align=bottom)]
    holes += [Pos(HORN_X, 0, -17.2) * Rot(Z=HORN_ANGLE + angle) * Pos(7, 0, 0)
              * Cylinder(1.5, 2.1, align=bottom) for angle in (0, 90, 180, 270)]
    horn = horn.cut(*holes)
    horn.label = "STS3215 rear horn - approximate"
    horn.color = Color(0.7, 0.7, 0.7)
    return horn


def build_assembly():
    """サーボの座標系で、駆動輪をホーンの +Z 側に配置する。"""
    directory = Path(__file__).resolve().parent
    servo = build_servo_approximation()
    mount_model = run_path(str(directory / "pt_pr_sts3215_mount.py"))
    mount = mount_model["build_mount"](*mount_model["build_plates"]())
    adapter_model = run_path(str(directory / "pt_pr_sts3215_horn_base.py"))
    sprocket_model = run_path(str(directory / "pt_tamiya_70229_sprocket.py"))
    screw_model = run_path(str(directory.parent / "common/pt_countersunk_tapping_screw.py"))

    adapter_z = HORN_FACE_Z - HORN_POCKET_DEPTH
    adapter_placement = Pos(HORN_X, 0, adapter_z) * Rot(Z=HORN_ANGLE)
    adapter = adapter_placement * adapter_model["build_base"]()

    axle_tip = sprocket_model["RIM_HIGH_Z"] + sprocket_model["AXLE_RIM_PROJECTION"]
    sprocket_z = adapter_z + SPROCKET_AXLE_END_Z + axle_tip
    sprocket = Pos(HORN_X, 0, sprocket_z) * Rot(X=180) * sprocket_model["build_sprocket"]()

    servo_solids = servo.solids()
    for solid in servo_solids:
        solid.color = Color(0.18, 0.18, 0.18)
    servo = Compound(label="STS3215 servo and horn reference", children=servo_solids)
    mount.label = "STS3215 mounting bracket"
    adapter.label = "STS3215-C044 horn adapter"
    sprocket.label = "Tamiya 70229 sprocket"
    adapter.color = Color(0.82, 0.52, 0.21)
    sprocket.color = Color(0.24, 0.25, 0.27)

    if PA2_TAPPING_SCREW_LENGTH != 5.0:
        raise ValueError("Only the PA2 x 5 screw is modeled")
    bracket_screw = run_path(str(directory.parent / "common/pt_pa2_tapping_screw.py"))["build_pa2_tapping_screw"]()
    steel = Color(0.60, 0.62, 0.66)
    seat_z = MOUNT_Z + PLATE_THICKNESS
    hole_y = HOLE_CENTER_Y
    screws = []
    for x in HOLE_CENTERS_X:
        for y in (-hole_y, hole_y):
            installed = Pos(x, y, seat_z) * bracket_screw
            installed.label = f"PA2.0 x {PA2_TAPPING_SCREW_LENGTH:g} pan head screw"
            installed.color = steel
            screws.append(installed)
    bracket_fasteners = Compound(label="Servo bracket tapping screws", children=screws)

    inserts = []
    for x, y in BOSS_CENTERS:
        insert = Pos(x, y, BOSS_TOP_Z) * build_sb_304550z()
        insert.label = "SB-304550Z brass insert"
        insert.color = Color(0.76, 0.54, 0.24)
        inserts.append(insert)

    # 未加工の直穴と傾斜ウェブでは皿頭は穴縁の一点でしか接しない。
    # 穴縁の最も高い位置に 90° の皿頭を合わせる（適合は実物確認が必要）。
    hole_diameter = sprocket_model["MOUNTING_HOLE_DIAMETER"]
    inner_radius = (sprocket_model["MOUNTING_HOLE_PCD"] - hole_diameter) / 2
    contact_z = sprocket_z - sprocket_model["outer_web_z"](inner_radius)
    head_diameter = screw_model["SCREW_DIMENSIONS"][3.0][0]
    screw_top_z = contact_z + (head_diameter - hole_diameter) / 2
    screw = screw_model["build_countersunk_tapping_screw"](3, M3_TAPPING_SCREW_LENGTH)
    fasteners = []
    for x, y in SPROCKET_MOUNTING_POSITIONS:
        position = adapter_placement * Pos(x, y, screw_top_z - adapter_z)
        installed = position * screw
        installed.label = f"M3 x {M3_TAPPING_SCREW_LENGTH:g} countersunk tapping screw"
        installed.color = steel
        fasteners.append(installed)
    sprocket_fasteners = Compound(label="Sprocket countersunk tapping screws", children=fasteners)
    return Compound(
        label="STS3215 and Tamiya 70229",
        children=[servo, build_front_horn(), build_rear_horn(), adapter, sprocket, mount, *inserts, bracket_fasteners, sprocket_fasteners],
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", help="出力先の STEP ファイル")
    args = parser.parse_args()
    export_step(build_assembly(), args.output)
