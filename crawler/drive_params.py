"""クローラ駆動部とフレームで共有する取付仕様。単位は mm。"""

from math import sqrt
from cad_params import BASE_THICKNESS, BOSS_LENGTH, BOSS_TIP_SPACING

HORN_X = 12.5
HORN_POCKET_DEPTH = 0.5
SPROCKET_AXLE_END_Z = 4.0 + 0.25

MOUNT_Z = 15.9  # 参考資料に基づくホーン側取付面
PLATE_THICKNESS = 3.0
SCREW_CLEARANCE_DIAMETER = 2.2  # PA2.0用の通し穴
HOLE_CENTERS_X = (-16.5, 4.2)
HOLE_CENTER_Y = 10.25
# 側面投影で転輪とスプロケットの回転範囲から各 1 mm 以上離す。
BOSS_X = -10.6
BOSS_Y = 4.4
UPPER_BOSS_X = 2.68
UPPER_BOSS_Y = sqrt((BOSS_X - HORN_X)**2 + BOSS_Y**2 - (UPPER_BOSS_X - HORN_X)**2)
_boss_dx = UPPER_BOSS_X - BOSS_X
_boss_dy = UPPER_BOSS_Y - BOSS_Y
LEFT_BOSS_X = (BOSS_X + UPPER_BOSS_X - sqrt(3) * _boss_dy) / 2
LEFT_BOSS_Y = (BOSS_Y + UPPER_BOSS_Y + sqrt(3) * _boss_dx) / 2
BOSS_CENTERS = (
    (BOSS_X, BOSS_Y),
    (LEFT_BOSS_X, LEFT_BOSS_Y),
    (UPPER_BOSS_X, UPPER_BOSS_Y),
)
BOSS_DIAMETER = 9.0
# 組立時の駆動輪原点 Z=33.35 と現在の転輪中心から、
# 奥側車輪フレーム背面（組立座標 Z=0）をサーボ座標に換算。
BOSS_TOP_Z = 33.35 - (BASE_THICKNESS + BOSS_LENGTH + BOSS_TIP_SPACING / 2)

SPROCKET_HOLE_PCD = 17.0
_mounting_offset = SPROCKET_HOLE_PCD / (2 * sqrt(2))
SPROCKET_MOUNTING_POSITIONS = (
    (_mounting_offset, _mounting_offset), (-_mounting_offset, _mounting_offset),
    (-_mounting_offset, -_mounting_offset), (_mounting_offset, -_mounting_offset),
)
