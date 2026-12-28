# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""DFR1154 の干渉検討用モデル。単位 mm、カメラ面を +Z とする。

原点はカメラ面から見た基板の左下、Z=0 は基板下面。
外形・穴ピッチ・板厚: DFRobot V1.0.0 寸法図
https://dfimg.dfrobot.com/5d57611a3416442fa39bffca/wiki/7ad8fd0712eca1c4262661adf1d29723.pdf
LED とカメラの位置は V1.1 の正面写真を 42 mm 幅で換算した概算。
https://agelectronica.lat/pdfs/textos/D/DFR1154.PDF
穴径は M3 標準クリアランスのモデル値。LED寸法、高さ、レンズ形状は仮寸法。
裏面コネクタは図面から水平位置と外形を概算、高さは仮寸法。
その他の裏面部品は省略。
"""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from build123d import Align, Box, Color, Compound, Cylinder, Pos, RectangleRounded, extrude, export_step

BOARD_SIZE = 42.0
BOARD_THICKNESS = 1.6
CORNER_RADIUS = 3.5  # 図面からの概算
build_bolt_clearance_hole = run_path(str(Path(__file__).resolve().parent.parent / "common/bolt_clearance_hole.py"))["build_bolt_clearance_hole"]
HOLE_CENTERS = run_path(str(Path(__file__).resolve().parent / "layout.py"))["CAMERA_HOLES"]
# 写真上のLEDの発光面中心を基板外形で換算。数値は公称値ではない。
IR_LED_CENTERS = ((5.5, 31.0), (36.5, 31.0), (5.5, 22.0), (36.5, 22.0))
CAMERA_CENTER = (21.0, 29.0)
ALIGN_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
# 基板の背面図をカメラ面側の座標へ左右反転した概算。
# (名称, 中心X, 中心Y, 幅X, 幅Y, 基板裏面からの高さ)
REAR_CONNECTORS = (
    ("UART connector approximate", 15.0, 3.8, 12.0, 7.6, 6.0),
    ("USB-C connector approximate", 28.0, 3.8, 8.6, 7.6, 3.2),
    ("DC input connector approximate", 38.25, 13.7, 7.5, 7.6, 7.0),
)


def build_dfr1154():
    board = Pos(21, 21) * extrude(RectangleRounded(BOARD_SIZE, BOARD_SIZE, CORNER_RADIUS), BOARD_THICKNESS)
    for x, y in HOLE_CENTERS:
        board = board.cut(Pos(x, y) * build_bolt_clearance_hole(3, BOARD_THICKNESS))
    board.label = "DFR1154 PCB"
    board.color = Color(0.08, 0.08, 0.08)
    parts = [board]
    for i, (x, y) in enumerate(IR_LED_CENTERS, 1):
        led = Pos(x, y, BOARD_THICKNESS) * Box(3.0, 4.5, 1.2, align=ALIGN_BOTTOM)
        led.label = f"IR LED {i} approximate"
        led.color = Color(0.9, 0.85, 0.72)
        parts.append(led)
    lens = Pos(*CAMERA_CENTER, BOARD_THICKNESS) * Cylinder(5.0, 9.0, align=ALIGN_BOTTOM)
    lens.label = "Camera approximate"
    lens.color = Color(0.16, 0.16, 0.16)
    parts.append(lens)
    for name, x, y, width, depth, height in REAR_CONNECTORS:
        connector = Pos(x, y, -height) * Box(width, depth, height, align=ALIGN_BOTTOM)
        connector.label = name
        connector.color = Color(0.65, 0.65, 0.65) if name.startswith("USB") else Color(0.85, 0.85, 0.82)
        parts.append(connector)
    return Compound(children=parts, label="DFR1154 approximate")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=Path(__file__).with_suffix(".step"))
    args = parser.parse_args()
    export_step(build_dfr1154(), args.output)
