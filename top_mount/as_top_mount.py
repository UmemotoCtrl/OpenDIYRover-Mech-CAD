# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""上部フレームとカメラ、仮配置のサーボドライバの組立。車体座標、単位 mm。"""

from argparse import ArgumentParser
from math import cos, radians, sin, tan
from pathlib import Path
from runpy import run_path
import sys

from build123d import Color, Compound, Plane, Pos, Rot, export_step


DIRECTORY = Path(__file__).resolve().parent
ROOT = DIRECTORY.parent
layout = run_path(str(DIRECTORY / "layout.py"))
CAMERA_TILT = layout["CAMERA_TILT"]
CAMERA_OFFSET_Y = layout["CAMERA_OFFSET_Y"]
CAMERA_BOTTOM_CENTER = layout["CAMERA_BOTTOM_CENTER"]


def place_parts(shape, transform, label=None):
    """子部品の階層と色を保ちながら位置を変える。"""
    name = label or shape.label
    # STEP の単一 SOLID ラッパーは親側に配置を持つため、座標を保持して扱う。
    if len(shape.children) == 1 and shape.children[0].label == "SOLID":
        solid = shape.solid()
        solid.label, solid.color = shape.label, shape.color
        shape = solid
    if shape.children:
        return Compound(label=name, children=[place_parts(child, transform) for child in shape.children])
    part = transform(shape)
    part.label = name
    part.color = shape.color
    return part


def build_servo_fasteners(placement, holes):
    parts = []
    sys.path.insert(0, str(ROOT / "common"))
    try:
        build_bolt = run_path(str(ROOT / "common/pt_socket_head_bolt.py"))["build_socket_head_bolt"]
        build_washer_spacer = run_path(str(ROOT / "common/pt_washer_spacer.py"))["build_washer_spacer"]
    finally:
        sys.path.pop(0)
    for x, y in holes:
        mount = placement * Pos(x, y, 0)
        spacer = mount * Pos(0, 0, -4.85) * build_washer_spacer("spacer_2x4.5x6.5")
        spacer.label = 'M2 threaded spacer OD4.5 x 6.5'
        screw = mount * Pos(Z=-11.1) * Rot(X=180) * build_bolt(2.0, 6.0)
        screw.label = 'M2 x 6 wall screw'
        board_screw = mount * build_bolt(2.0, 4.0)
        board_screw.label = 'M2 x 4 board screw'
        parts.extend((spacer, screw, board_screw))
    return parts


def build_frame_bolts():
    sys.path.insert(0, str(ROOT / "common"))
    try:
        build_bolt = run_path(str(ROOT / "common/pt_socket_head_bolt.py"))["build_socket_head_bolt"]
    finally:
        sys.path.pop(0)
    bolts = []
    for x, y in layout["FRAME_HOLES"]:
        bolt = Pos(x, y, 66.6) * build_bolt(3.0, 7.0)
        bolt.label = "M3 x 7 socket head bolt"
        bolt.color = Color(0.3, 0.32, 0.35)
        bolts.append(bolt)
    return bolts


def build_assembly():
    """全体配置と同一の車体座標で上部搭載部を返す。"""
    frame_model = run_path(str(DIRECTORY / "pt_pr_h_frame.py"))
    frame = frame_model["build_h_frame"](CAMERA_TILT, CAMERA_OFFSET_Y)
    bolts = build_frame_bolts()

    camera = run_path(str(DIRECTORY / "as_dfr1154_guard.py"))["build_assembly"](include_speaker=False)
    angle = radians(CAMERA_TILT)
    orientation = Plane(origin=(0, 0, 0), x_dir=(-1, 0, 0),
                        z_dir=(0, cos(angle), sin(angle))).location
    placement = Pos(*CAMERA_BOTTOM_CENTER) * orientation * Pos(-21, 0, 0)
    camera = place_parts(camera, lambda part: placement * part)

    # DFR1154 側から見て左上。ケースを縦向きにし、配線を下へ向ける。
    top_z = frame.bounding_box().max.Z
    front_top = 52.3 + CAMERA_OFFSET_Y - (top_z - 95) * tan(angle)
    speaker_z = top_z - 19.0
    speaker_plane = Plane(origin=(28, front_top + (top_z - speaker_z) * tan(angle), speaker_z),
                          x_dir=(0, sin(angle), -cos(angle)),
                          z_dir=(0, cos(angle), sin(angle))).location
    speaker = place_parts(run_path(str(DIRECTORY / "pt_tr_ws_2014b_speaker.py"))["build_speaker"](),
                          lambda part: speaker_plane * part,
                          "DFR1154 speaker - front left")

    driver = run_path(str(DIRECTORY / "pt_bus_servo_adapter_a.py"))["build_adapter"]()
    # Local +X is up the sloping wall and local -Y points to vehicle left.
    # The simplified PCB extends from z=-1.6 to 0 in its local coordinates.
    placement = layout['servo_placement'](CAMERA_TILT)
    driver = place_parts(driver, lambda part: placement * part,
                         "Bus Servo Adapter A - vertical")
    servo_fasteners = build_servo_fasteners(placement, layout['SERVO_HOLES'])
    switch, switch_assembly = run_path(str(DIRECTORY / 'as_osw16f13_t.py'))['build']()
    switch_position = Pos(layout['SWITCH_X'], layout['SWITCH_Y'], top_z - 5.0)
    switch = place_parts(switch, lambda part: switch_position * part)
    nut = switch_position * Pos(Z=2.0) * switch_assembly.children[-1]
    nut.label = 'Switch retaining nut'
    assembly = Compound(label="Top mount assembly", children=[frame, *bolts, camera, speaker, driver, *servo_fasteners, switch, nut])
    return place_parts(assembly, lambda part: Pos(Y=layout['MOUNT_FORWARD_OFFSET']) * part)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=Path(__file__).with_suffix(".step"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    export_step(build_assembly(), args.output)
