# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""BL1015 近似部品と加工済みホルダーの形状定義。単位 mm。"""

from pathlib import Path
from runpy import run_path
from build123d import Align, Box, Color, Compound, Cylinder, Pos, RectangleRounded, loft

# BL1015 の外形 87 x 64 x 37 mm。ケース輪郭と前後位置は近似値。
# https://www.emax-haustechnik.de/werkzeuge/ersatzakku-makita-bl1015-12v-mit-15ah-li-ion.html
BATTERY_LENGTH = 87.0
BATTERY_WIDTH = 64.0
BATTERY_HEIGHT = 37.0
CASE_CENTER_Y = 6.0

# 元 STEP は X=0 で噛み合う。バッテリーは +Y 側から -Y 向きに差し込む。
# 溝の片側断面は X=18.76〜22.26、Z=1.4〜7.9、奥の止まり面は Y=-14.35。
RAIL_START_Y = -14.05
RAIL_END_Y = 26.65
RAIL_WIDTH = 43.92
NECK_WIDTH = 36.92
RAIL_BOTTOM_Z = 3.0
RAIL_TOP_Z = 7.6
CASE_MATE_Z = 12.65
# 純正品の公開寸法がないため、CP100DZ 分解図の図番18と元 STEP の受けを参照した近似。
# https://www.makita.ca/data/upload/parts_breakdown/CP100DZ%20-%20SEP2024.pdf
# 下段の開口は 35.52 x 34.0、座面 Z=-1.5。上段は 31.2 x 26.8。
TERMINAL_CENTER_Y = 8.55
TERMINAL_SEAT_Z = -1.5
CONTACT_X = (-10.0, 0.0, 10.0)
CONTACT_START_Y = -2.35
CONTACT_LENGTH = 10.0
CONTACT_THICKNESS = 0.8
CONTACT_TOP_Z = 6.0
CONTACT_SLOT_CLEARANCE = 0.3


def build_battery():
    """外形と着脱確認用の簡略バッテリーを、装着時の座標で作る。"""
    case_top_z = RAIL_BOTTOM_Z + BATTERY_HEIGHT
    sections = [
        (CASE_MATE_Z, 3.5, 4.5, 5.0),
        (CASE_MATE_Z + 4.0, 0.0, 0.0, 7.0),
        (case_top_z - 4.0, 0.0, 0.0, 7.0),
        (case_top_z, 3.0, 4.0, 5.0),
    ]
    case = loft(
        [
            Pos(0, CASE_CENTER_Y, z)
            * RectangleRounded(BATTERY_WIDTH - inset_x, BATTERY_LENGTH - inset_y, radius)
            for z, inset_x, inset_y, radius in sections
        ],
        ruled=True,
    )

    rail_length = RAIL_END_Y - RAIL_START_Y
    align = (Align.CENTER, Align.MIN, Align.MIN)
    tongue = Pos(0, RAIL_START_Y, RAIL_BOTTOM_Z) * Box(
        RAIL_WIDTH, rail_length, RAIL_TOP_Z - RAIL_BOTTOM_Z, align=align
    )
    neck = Pos(0, RAIL_START_Y, RAIL_TOP_Z) * Box(
        NECK_WIDTH, rail_length, CASE_MATE_Z - RAIL_TOP_Z, align=align
    )
    # 接点の逃げは差し込み先端（-Y）に開放し、スライド中にも接点を通す。
    slot_start_y = RAIL_START_Y - CONTACT_SLOT_CLEARANCE
    slot_end_y = CONTACT_START_Y + CONTACT_LENGTH + CONTACT_SLOT_CLEARANCE
    slot_top_z = CONTACT_TOP_Z + CONTACT_SLOT_CLEARANCE
    for x in CONTACT_X:
        slot = Pos(x, slot_start_y, RAIL_BOTTOM_Z - CONTACT_SLOT_CLEARANCE) * Box(
            CONTACT_THICKNESS + 2 * CONTACT_SLOT_CLEARANCE,
            slot_end_y - slot_start_y,
            slot_top_z - RAIL_BOTTOM_Z + CONTACT_SLOT_CLEARANCE,
            align=align,
        )
        tongue = tongue - slot
    battery = (case + neck + tongue).solid()
    battery.label = "Makita BL1015 A-59841 - reference approximation"
    battery.color = Color(0.20, 0.22, 0.24)
    return battery


def build_terminal():
    """644813-5 の取付検討用モデルをホルダー中央の段付き開口に置く。"""
    align = (Align.CENTER, Align.CENTER, Align.MIN)
    base_thickness = 2.0
    base = Pos(0, TERMINAL_CENTER_Y, TERMINAL_SEAT_Z - base_thickness) * Box(
        35.12, 33.6, base_thickness, align=align
    )
    boss_top_z = 0.8
    boss = Pos(0, TERMINAL_CENTER_Y, TERMINAL_SEAT_Z) * Box(
        30.8, 26.4, boss_top_z - TERMINAL_SEAT_Z, align=align
    )
    housing = (base + boss).solid()

    # 接点は板状の外形で表す。電気仕様、極性、配線側の詳細は扱わない。
    contacts = []
    contact_bottom_z = -5.1
    for index, x in enumerate(CONTACT_X, start=1):
        contact = Pos(x, CONTACT_START_Y, contact_bottom_z) * Box(
            CONTACT_THICKNESS,
            CONTACT_LENGTH,
            CONTACT_TOP_Z - contact_bottom_z,
            align=(Align.CENTER, Align.MIN, Align.MIN),
        )
        housing = housing - contact
        contact.label = f"Contact {index} - approximate"
        contact.color = Color(0.77, 0.69, 0.47)
        contacts.append(contact)

    housing.label = "Terminal carrier - approximate"
    housing.color = Color(0.28, 0.29, 0.31)
    return Compound(label="Makita 644813-5 terminal - reference approximation", children=[housing, *contacts])
