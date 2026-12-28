# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""タミヤ70229の駆動輪をサーボ接続治具の検討用にモデル化する。単位は mm。"""

from argparse import ArgumentParser

from build123d import Axis, Cylinder, Plane, Polygon, Pos, Rot, export_step, extrude, revolve


# 軸挿入側の実測値。
AXLE_BOSS_DIAMETER = 6.35
AXLE_BORE_DIAMETER = 3.15
AXLE_BOSS_HEIGHT = 10.25
CAP_BOSS_DIAMETER = 6.0
CAP_RIM_PROJECTION = 4.0
AXLE_RIM_PROJECTION = 6.0
MOUNTING_HOLE_DIAMETER = 4.0
MOUNTING_HOLE_PCD = 17.0
MOUNTING_HOLE_COUNT = 8

# 歯・リム・ウェブの寸法と止まり穴の深さは暫定値。
# 別型番の 70100 スプロケットの寸法を参考に、基本図形から概略形状を作成した。
AXLE_BORE_DEPTH = 6.4
CAP_SEAT_Z = -2.91
CAP_WEB_INNER_RADIUS = 4.2
RIM_OUTER_RADIUS = 13.40
RIM_INNER_RADIUS = 12.83
RIM_LOW_Z = -4.90
RIM_HIGH_Z = 4.90
TOOTH_ROOT_RADIUS = 16.0
TOOTH_TIP_RADIUS = 17.85
TOOTH_WIDTH = 2.46
TOOTH_COUNT = 16


def outer_web_z(radius):
    """ウェブのキャップ側にある傾斜面の軸方向座標。"""
    fraction = (radius - CAP_WEB_INNER_RADIUS) / (RIM_INNER_RADIUS - CAP_WEB_INNER_RADIUS)
    return CAP_SEAT_Z + fraction * (-TOOTH_WIDTH / 2 - CAP_SEAT_Z)


def build_sprocket():
    """回転軸を Z 軸、歯幅中央を Z=0 とする単一ソリッド。"""
    tooth_low_z = -TOOTH_WIDTH / 2
    tooth_high_z = TOOTH_WIDTH / 2
    axle_boss_radius = AXLE_BOSS_DIAMETER / 2
    bore_radius = AXLE_BORE_DIAMETER / 2
    axle_tip_z = RIM_HIGH_Z + AXLE_RIM_PROJECTION
    axle_seat_z = axle_tip_z - AXLE_BOSS_HEIGHT
    cap_boss_radius = CAP_BOSS_DIAMETER / 2
    cap_tip_z = RIM_LOW_Z - CAP_RIM_PROJECTION

    # 外側のリムと薄いウェブを一つの半径断面で表す。
    meridian = Plane.XZ * Polygon(
        (0, cap_tip_z),
        (cap_boss_radius, cap_tip_z),
        (cap_boss_radius, CAP_SEAT_Z),
        (CAP_WEB_INNER_RADIUS, CAP_SEAT_Z),
        (RIM_INNER_RADIUS, tooth_low_z),
        (RIM_INNER_RADIUS, RIM_LOW_Z),
        (RIM_OUTER_RADIUS, RIM_LOW_Z),
        (RIM_OUTER_RADIUS, tooth_low_z),
        (TOOTH_ROOT_RADIUS, tooth_low_z),
        (TOOTH_ROOT_RADIUS, tooth_high_z),
        (RIM_OUTER_RADIUS, tooth_high_z),
        (RIM_OUTER_RADIUS, RIM_HIGH_Z),
        (RIM_INNER_RADIUS, RIM_HIGH_Z),
        (RIM_INNER_RADIUS, tooth_high_z),
        (3.6, axle_seat_z),
        (axle_boss_radius, axle_seat_z),
        (axle_boss_radius, axle_tip_z),
        (bore_radius, axle_tip_z),
        (bore_radius, axle_tip_z - AXLE_BORE_DEPTH),
        (0, axle_tip_z - AXLE_BORE_DEPTH),
        align=None,
    )
    body = revolve(meridian, Axis.Z)

    # 歯元を円筒へ重ね、台形の歯を等角度に配置する。
    tooth_profile = Polygon(
        (15.65, -2.08),
        (TOOTH_TIP_RADIUS, -0.29),
        (TOOTH_TIP_RADIUS, 0.29),
        (15.65, 2.08),
        align=None,
    )
    tooth = Pos(0, 0, tooth_low_z) * extrude(tooth_profile, amount=TOOTH_WIDTH)
    teeth = [Rot(Z=index * 360 / TOOTH_COUNT) * tooth for index in range(TOOTH_COUNT)]
    sprocket = body.fuse(*teeth)
    hole = Pos(MOUNTING_HOLE_PCD / 2, 0, (axle_tip_z + cap_tip_z) / 2) * Cylinder(
        MOUNTING_HOLE_DIAMETER / 2, axle_tip_z - cap_tip_z + 2
    )
    holes = [Rot(Z=index * 360 / MOUNTING_HOLE_COUNT) * hole for index in range(MOUNTING_HOLE_COUNT)]
    sprocket = sprocket.cut(*holes)
    sprocket.label = "Tamiya 70229 sprocket"
    return sprocket


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", help="出力先の STEP ファイル")
    args = parser.parse_args()
    export_step(build_sprocket(), args.output)
