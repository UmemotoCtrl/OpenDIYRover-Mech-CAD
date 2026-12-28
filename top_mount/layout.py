"""上部搭載部で共有する配置と取付位置。寸法は mm。"""
from math import cos, radians, sin, tan
from pathlib import Path
from runpy import run_path
from build123d import Plane, Pos

shared = run_path(str(Path(__file__).resolve().parent.parent / "rover_placement.py"))
CAMERA_TILT = 15.0
CAMERA_OFFSET_Y = -14.0
CAMERA_BOTTOM_CENTER = (0.0, 65.0 + CAMERA_OFFSET_Y, 75.0)
CAMERA_HOLES = ((3.5, 3.5), (38.5, 3.5), (3.5, 38.5), (38.5, 38.5))
FRAME_HOLES = [(x, y - shared["TOP_MOUNT_FORWARD_OFFSET"]) for x, y in shared["TOP_MOUNT_HOLES"]]
SERVO_HOLES = [(x, y) for x in (2.5, 39.5) for y in (2.5, 30.5)]
SWITCH_X, SWITCH_Y = 0.0, 15.0
# USB ケーブルの通り道を確保するため車体前方へ移す。
MOUNT_FORWARD_OFFSET = shared["TOP_MOUNT_FORWARD_OFFSET"]


def servo_placement(camera_tilt=CAMERA_TILT):
    angle = radians(camera_tilt)
    body_rear_end_y = -22.34652305111885 - 5.0 + 0.5
    board_z = 71.0
    wall_y = body_rear_end_y + 3.0 / cos(angle) + (board_z - 66.6) * tan(angle)
    return Plane(origin=(-16.5, wall_y, board_z),
                 x_dir=(0, sin(angle), cos(angle)),
                 z_dir=(0, cos(angle), -sin(angle))).location * Pos(0, 0, 8.1)
