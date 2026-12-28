"""H frame: base rails and side-profile cover, in rover coordinates (mm)."""
from math import cos, radians, sin, sqrt, tan
from pathlib import Path
from runpy import run_path

from build123d import Rot, Box, Color, Cylinder, Plane, Polygon, Pos, export_step, extrude

ROOT = Path(__file__).resolve().parent
layout = run_path(str(ROOT / "layout.py"))


def build_h_frame(camera_tilt=layout["CAMERA_TILT"], camera_offset_y=layout["CAMERA_OFFSET_Y"]):
    angle = radians(camera_tilt)
    slope = tan(angle)
    thickness = 3.0
    bottom_z, rail_top = 63.6, 66.6
    top_z = 75 + 44 * cos(angle) - 8 * sin(angle) + 2.0
    front_top = 52.3 + camera_offset_y - (top_z - 95) * slope
    rear_end = -22.34652305111885 - 5.0 + 0.5
    wall_width = thickness / cos(angle)
    rear_inner_bottom = rear_end + wall_width - thickness * slope
    rear_top = rear_inner_bottom - wall_width + (top_z - rail_top) * slope
    rear_outer_root = rear_top - (top_z - thickness - bottom_z) * slope
    rail_start = rear_outer_root + thickness * slope
    rear_outer_at_rail = rear_top - (top_z - thickness - rail_top) * slope
    front_outer_at_rail = front_top + (top_z - rail_top) * slope
    front_inner_bottom = front_top - wall_width + (top_z - rail_top) * slope
    front_inner_top = front_top - wall_width + thickness * slope
    rear_inner_top = rear_top + wall_width
    rear_inner_root = rear_inner_top - (top_z - thickness - rail_top) * slope

    rails = [Pos(x, (rail_start + 54.95) / 2, 65.1)
             * Box(10, 54.95 - rail_start, thickness) for x in (-31, 31)]
    # 上面から見た前方の突出端の各角を C2 にする。
    for index, x in enumerate((-31, 31)):
        for side in (-1, 1):
            corner = Polygon((x + side * 5, 54.95),
                             (x + side * 3, 54.95),
                             (x + side * 5, 52.95), align=None)
            rails[index] = rails[index].cut(Pos(0, 0, bottom_z) * extrude(corner, amount=thickness, dir=(0, 0, 1)))
    # One closed YZ outline produces the front, ceiling and rear walls together.
    outline = Plane.YZ * Polygon(
        (rear_outer_at_rail, rail_top), (rear_top, top_z - thickness),
        (rear_top + thickness * slope, top_z), (front_top, top_z),
        (front_outer_at_rail, rail_top), (front_inner_bottom, rail_top),
        (front_inner_top, top_z - thickness), (rear_inner_top, top_z - thickness),
        (rear_inner_root, rail_top), align=None,
    )
    cover = Pos(-36, 0, 0) * extrude(outline, amount=72, dir=(1, 0, 0))
    camera_plane = Plane(origin=(0, 65.0 + camera_offset_y, 75.0),
                         x_dir=(-1, 0, 0), z_dir=(0, cos(angle), sin(angle)))
    camera_location = camera_plane.location * Pos(-21, 0, 0)
    # DFR1154 固定穴の尖りは車体座標 +X 方向。
    standard_hole = run_path(str(ROOT.parent / "common/bolt_clearance_hole.py"))["build_teardrop_bolt_clearance_hole"]
    switch_hole = run_path(str(ROOT.parent / "common/bolt_clearance_hole.py"))["build_teardrop_hole"](16.2, 5, angle=50)
    camera_hole = standard_hole(3, 30, angle=55)
    camera_holes = [camera_location * Pos(x, y, -24) * Rot(Z=90) * camera_hole
                    for x, y in layout["CAMERA_HOLES"]]
    servo_holes = [layout["servo_placement"](camera_tilt) * Pos(x, y, -13.6) *
                   (Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(0, 0, 1)).location * Rot(Z=-90) * standard_hole(2, 8, angle=55))
                   for x, y in layout["SERVO_HOLES"]]
    dc_profile = Polygon((46, 7.7), (33, 7.7), (27, 13.7),
                         (33, 19.7), (46, 19.7), align=None)
    dc_cut = camera_location * Pos(0, 0, -20) * extrude(dc_profile, amount=20, dir=(0, 0, 1))
    # The opening starts at the inner edges of the bars (x = ±26),
    # rises 2 mm at 45 degrees and runs across the center of both walls.
    opening = Plane.XZ * Polygon((-26, rail_top), (-24, rail_top + 2),
                                 (24, rail_top + 2), (26, rail_top), align=None)
    opening_cut = Pos(0, -100, 0) * extrude(opening, amount=200, dir=(0, 1, 0))
    joined = cover.fuse(*rails).cut(
        *[Pos(x, y, 62.6) * Rot(Z=-90) * standard_hole(3, 5, angle=55) for x, y in layout["FRAME_HOLES"]],
        *camera_holes, *servo_holes,
        Pos(layout["SWITCH_X"], layout["SWITCH_Y"], top_z - 4) * Rot(Z=-90) * switch_hole,
        dc_cut, opening_cut,
    )
    # C8 corners in front view; close the sloping faces with 3 mm walls.
    corner_cuts = []
    for side in (-1, 1):
        triangle = Plane.XZ * Polygon((side * 36, top_z - 8),
                                      (side * 36, top_z),
                                      (side * 28, top_z), align=None)
        corner_cuts.append(Pos(0, -100, 0) * extrude(triangle, amount=200, dir=(0, 1, 0)))
    joined = joined.cut(*corner_cuts)
    z_low = top_z - 13.0
    rear_low = rear_top + (z_low - (top_z - thickness)) * slope
    front_low = front_top + (top_z - z_low) * slope
    span = Plane.YZ * Polygon((rear_low, z_low),
                              (rear_top + thickness * slope, top_z),
                              (front_top, top_z), (front_low, z_low), align=None)
    span_solid = Pos(-36, 0, 0) * extrude(span, amount=72, dir=(1, 0, 0))
    offset = thickness * sqrt(2.0)
    diagonal_bottom_z = top_z - 8 - offset + 2.0
    diagonal_walls = []
    for side in (-1, 1):
        strip = Plane.XZ * Polygon((side * 28, top_z), (side * 36, top_z - 8),
                                  (side * 36, diagonal_bottom_z),
                                  (side * 34, diagonal_bottom_z),
                                  (side * (28 - offset), top_z), align=None)
        diagonal_walls.append((Pos(0, -100, 0) * extrude(strip, amount=200, dir=(0, 1, 0))) & span_solid)
    joined = joined.fuse(*diagonal_walls)
    if len(joined.solids()) != 1 or not joined.is_valid:
        raise ValueError('H frame must be one valid solid')
    part = joined.solid()
    part.label = 'H frame 10x3'
    part.color = Color(0.2, 0.45, 0.8)
    return part


if __name__ == '__main__':
    export_step(build_h_frame(), ROOT / 'pt_pr_h_frame.step')
# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
