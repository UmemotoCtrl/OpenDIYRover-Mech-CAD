"""転輪フレームの締結仕様と組立位置。単位は mm。"""

from pathlib import Path
import sys

from build123d import Pos

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
from pt_hex_nut import build_hex_nut
from pt_sb_304550z import build_sb_304550z
from pt_socket_head_bolt import build_socket_head_bolt
from pt_washer_spacer import PARTS, build_washer_spacer

from cad_params import BASE_THICKNESS, BOSS_LENGTH, BOSS_TIP_SPACING, ROW_DROP
from drive_params import HORN_X, BOSS_CENTERS


M3_CLEARANCE_DIAMETER = 3.3
FRAME_SPACER = "spacer_3x4x7.5"
SPACER_LENGTH = PARTS[FRAME_SPACER][2]
FRAME_BOLT_LENGTH = 18.0
SERVO_BOLT_LENGTH = FRAME_BOLT_LENGTH
PA2_TAPPING_SCREW_LENGTH = 5.0
M3_TAPPING_SCREW_LENGTH = 10.0


def frame_fastener_positions(center_x, pitch):
    """転輪間の2点に配置する。"""
    return (
        Pos(center_x - pitch / 2, -ROW_DROP),
        Pos(center_x + pitch / 2, -ROW_DROP),
    )


def upper_frame_fastener_positions(center_x, pitch):
    """上側バーの左右2点を前後方向に締結する。"""
    return (Pos(center_x - pitch / 2, 0), Pos(center_x + pitch / 2, 0))


def build_m3_bolt(length):
    """六角穴付きボルト。頭の座面をZ=0とし、ねじ部は呼び径で表す。"""
    return build_socket_head_bolt(3.0, length)


def build_fastener_set(length=FRAME_BOLT_LENGTH):
    """奥側フレームの背面をZ=0として、連結1か所分の部品を作る。"""
    if SPACER_LENGTH != BOSS_TIP_SPACING + 2 * BOSS_LENGTH:
        raise ValueError("フレーム間隔とスペーサ長が一致しません")
    spacer = Pos(Z=BASE_THICKNESS + SPACER_LENGTH / 2) * build_washer_spacer(FRAME_SPACER)

    bolt = Pos(Z=2 * BASE_THICKNESS + SPACER_LENGTH) * build_m3_bolt(length)

    nut = Pos(Z=-2.4) * build_hex_nut(3.0)
    return spacer.solid(), bolt.solid(), nut.solid()


def build_road_spacer():
    return build_washer_spacer("spacer_3x4x6.5")


def build_road_washer():
    return build_washer_spacer("washer_3.3x8x0.5")


def servo_seat_positions(seat_alignment):
    """サーボ取付治具のボス中心をフレーム座標に変換する。"""
    boss_alignment = seat_alignment * Pos(-HORN_X, 0)
    return [boss_alignment * Pos(x, y) for x, y in BOSS_CENTERS]
