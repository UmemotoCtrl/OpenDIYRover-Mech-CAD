"""車体全体で共有する配置。単位 mm、+Y が前、Z=0 が接地面。"""

from build123d import Plane, Pos

TRACK_WIDTH = 17.0
TRACK_AXIAL_CENTER = 7.25
SERVO_CENTER_GAP = 10.0
# 車体上面と上部マウントを固定する4点（車体座標）。
TOP_MOUNT_FORWARD_OFFSET = 8.0
TOP_MOUNT_HOLES = tuple((x, y) for x in (-31.0, 31.0) for y in (-2.05, 57.95))
LEFT_CRAWLER_ORIENTATION = Plane(
    origin=(0, 0, 0), x_dir=(0, -1, 0), z_dir=(-1, 0, 0)
).location


def left_crawler_placement(side, layout, track):
    """片側クローラ座標を車体座標へ変換する位置。"""
    return Pos(side.bounding_box().min.Z - SERVO_CENTER_GAP / 2,
               layout["upper_spacing"] / 2,
               -track.bounding_box().min.Y) * LEFT_CRAWLER_ORIENTATION
