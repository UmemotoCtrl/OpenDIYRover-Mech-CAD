# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""タミヤ70100のクローラ側面スケッチ。単位は mm。"""

from argparse import ArgumentParser
from math import acos, asin, atan2, cos, hypot, isfinite, pi, sin, sqrt

from build123d import (
    BuildSketch,
    Circle,
    Edge,
    ExportSVG,
    Face,
    LineType,
    Locations,
    Plane,
    Pos,
    Rot,
    Vector,
    Wire,
    add,
)
from cad_params import (
    GUIDE_BASE_WIDTH,
    GUIDE_DEPTH,
    GUIDE_TIP_WIDTH,
    LINK_COUNT,
    LINK_PITCH,
    ROAD_DIAMETER,
    ROAD_INSET,
    ROW_DROP,
    SPROCKET_TIP_DIAMETER,
    TRACK_THICKNESS,
    UPPER_DIAMETER,
)


SPROCKET_TEETH = 16  # 側面図用の簡略形状
WHEEL_CENTER_DOT_RADIUS = 0.35


def build_layout(link_count, link_pitch, upper_diameter, road_diameter, drop, inset):
    """履帯輪郭と車輪を別の Sketch として返す。左上軸を原点とする。"""
    if not isinstance(link_count, int) or link_count <= 0:
        raise ValueError("コマ数には正の整数を指定してください。")
    if any(
        not isfinite(value) or value <= 0
        for value in (link_pitch, upper_diameter, road_diameter, drop)
    ) or not isfinite(inset) or inset < 0:
        raise ValueError("ピッチ・径・段差は正、下段の内寄せ量は0以上にしてください。")

    upper_radius = upper_diameter / 2
    road_radius = road_diameter / 2
    radius_difference = upper_radius - road_radius
    if drop <= abs(radius_difference):
        raise ValueError("段差は上段と下段の半径差より大きくしてください。")

    flank_distance = hypot(inset, drop)
    if flank_distance < upper_radius + road_radius:
        raise ValueError("上段の車輪と下段の外側の車輪が重なります。")

    # 外接線の外向き法線の角度。左上の頂点から反時計回り。
    left_angle = 2 * pi + atan2(-drop, inset) - acos(radius_difference / flank_distance)
    angles = (pi / 2, left_angle, 3 * pi / 2, 3 * pi - left_angle, 5 * pi / 2)
    radii = (upper_radius, road_radius, road_radius, upper_radius)
    arc_length = sum(
        radius * (end - start)
        for radius, start, end in zip(radii, angles, angles[1:])
    )
    flank_length = sqrt(flank_distance**2 - radius_difference**2)
    # 上辺は span、下辺は span - 2 * inset。
    span = (link_count * link_pitch - arc_length - 2 * flank_length) / 2 + inset
    road_spacing = span / 2 - inset
    if span < upper_diameter or road_spacing < road_diameter:
        raise ValueError("車輪が重なります。コマ数を増やすか車輪径・配置を調整してください。")

    centers = ((0, 0), (inset, -drop), (span - inset, -drop), (span, 0))

    def contact(index, angle):
        x, y = centers[index]
        radius = radii[index]
        return (x + radius * cos(angle), y + radius * sin(angle))

    edges = []
    for index, (start, end) in enumerate(zip(angles, angles[1:])):
        exit_point = contact(index, end)
        edges.append(
            Edge.make_three_point_arc(
                contact(index, start), contact(index, (start + end) / 2), exit_point
            )
        )
        edges.append(Edge.make_line(exit_point, contact((index + 1) % 4, end)))

    with BuildSketch() as track:
        add(Face(Wire(edges)))

    with BuildSketch() as wheels:
        with Locations(centers[0], centers[3]):
            Circle(upper_radius)
        with Locations(centers[1], (span / 2, -drop), centers[2]):
            Circle(road_radius)

    return track.sketch, wheels.sketch, span, road_spacing


def servo_body_angle(inset, drop, radius_difference):
    """右側の外接線に沿う、出力軸から本体側への角度を度で返す。"""
    return (atan2(-drop, -inset) - asin(radius_difference / hypot(inset, drop))) * 180 / pi


def build_servo_drive_face(shaft_x, inset, drop, radius_difference):
    """ST-3215-C044の出力軸側の外形線。出力軸を右上の駆動輪に合わせる。"""
    # 仕様書6ページの外形寸法。軸から端までの距離や細部は図から概算。
    length, half_width = 45.23, 24.73 / 2
    shaft_end = -10.2
    body_end = shaft_end + length
    outline = Wire.make_polygon(
        [
            (shaft_end, -half_width + 3), (shaft_end + 3, -half_width),
            (body_end - 1, -half_width), (body_end, -half_width + 1),
            (body_end, half_width - 1), (body_end - 1, half_width),
            (shaft_end + 3, half_width), (shaft_end, half_width - 3),
        ]
    )
    panel = Wire.make_polygon([(14.5, -5.5), (30.5, -5.5), (30.5, 5.5), (14.5, 5.5)])
    cover_seam = Edge.make_three_point_arc((6, -half_width), (11.5, 0), (6, half_width))
    shaft = [Edge.make_circle(radius) for radius in (5.2, 3.0, 1.5)]
    screws = [
        Edge.make_circle(radius, Plane(origin=(x, side * y)))
        for x, y, radius in ((-7.2, 9.4, 1.7), (8.3, 10.3, 0.9),
                             (29, 10.3, 0.9), (32.7, 10, 1.7))
        for side in (-1, 1)
    ]
    placement = Pos(shaft_x, 0) * Rot(Z=servo_body_angle(inset, drop, radius_difference))
    return [placement * shape for shape in [outline, panel, cover_seam, *shaft, *screws]]


track_sketch, wheel_sketch, upper_spacing, road_spacing = build_layout(
    LINK_COUNT, LINK_PITCH, UPPER_DIAMETER, ROAD_DIAMETER, ROW_DROP, ROAD_INSET
)

track_outline = track_sketch.faces()[0].outer_wire()
drive_sprocket_outline = Wire.make_polygon(
    [
        (upper_spacing + radius * cos(angle), radius * sin(angle))
        for index in range(SPROCKET_TEETH)
        for fraction, radius in (
            (0.0, UPPER_DIAMETER / 2),
            (0.25, SPROCKET_TIP_DIAMETER / 2),
            (0.55, SPROCKET_TIP_DIAMETER / 2),
            (0.8, UPPER_DIAMETER / 2),
        )
        for angle in ((index + fraction) * 2 * pi / SPROCKET_TEETH,)
    ]
)
track_outer_line = track_outline.offset_2d(TRACK_THICKNESS)


guide_tip_line = track_outline.offset_2d(-GUIDE_DEPTH)
servo_drive_face = build_servo_drive_face(
    upper_spacing, ROAD_INSET, ROW_DROP, (UPPER_DIAMETER - ROAD_DIAMETER) / 2
)

# 各コマの中央に、基準線から内側へ伸びる台形のガイド突起を描く。
guide_profiles = []
guide_base_half_span = GUIDE_BASE_WIDTH / (2 * track_outline.length)
for index in range(LINK_COUNT):
    center = (index + 0.5) / LINK_COUNT
    position = track_outline.position_at(center)
    tangent = track_outline.tangent_at(center)
    inward = Vector(-tangent.Y, tangent.X)
    tip = position + inward * GUIDE_DEPTH
    guide_profiles.append(
        Wire.make_polygon(
            [
                track_outline.position_at(center - guide_base_half_span),
                tip - tangent * (GUIDE_TIP_WIDTH / 2),
                tip + tangent * (GUIDE_TIP_WIDTH / 2),
                track_outline.position_at(center + guide_base_half_span),
            ],
            close=False,
        )
    )

def export_side_view(path, road_outline=None, *, idler_outline=None):
    """側面図を描き、指定された車輪の簡略円を実形状で置き換える。"""
    drawing = ExportSVG(margin=2)
    drawing.add_layer("guide-tip-reference", line_type=LineType.DASHED)
    drawing.add_layer("sprocket-diameter-reference", line_type=LineType.DASHED)
    drawing.add_layer("servo-drive-face", line_color=(20, 89, 144), line_weight=0.22)
    drawing.add_layer("wheel-centers", fill_color=(0, 0, 0), line_color=None)
    drawing.add_shape(guide_tip_line, layer="guide-tip-reference")
    drawing.add_shape([track_outline, track_outer_line, *guide_profiles])
    wheel_faces = wheel_sketch.faces()
    drawing.add_shape(
        [
            face.outer_wire()
            for face in wheel_faces
            if abs(face.center().X - upper_spacing) > 1e-6
            and (road_outline is None or abs(face.center().Y) < 1e-6)
            and (idler_outline is None or abs(face.center().X) > 1e-6)
        ]
    )
    if road_outline is not None:
        drawing.add_shape(road_outline)
    drawing.add_shape(drive_sprocket_outline)
    drawing.add_shape(
        [
            Edge.make_circle(diameter / 2, Plane(origin=(upper_spacing, 0)))
            for diameter in (UPPER_DIAMETER, SPROCKET_TIP_DIAMETER)
        ],
        layer="sprocket-diameter-reference",
    )
    drawing.add_shape(servo_drive_face, layer="servo-drive-face")
    if idler_outline is not None:
        drawing.add_layer("idler-prototype", line_color=(178, 75, 15), line_weight=0.22)
        drawing.add_shape(idler_outline, layer="idler-prototype")
    drawing.add_shape(
        [
            Edge.make_circle(WHEEL_CENTER_DOT_RADIUS, Plane(origin=face.center()))
            for face in wheel_faces
        ],
        layer="wheel-centers",
    )
    drawing.write(path)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--svg", metavar="PATH", help="側面図のSVG出力先")
    args = parser.parse_args()
    print(f"上段軸間 {upper_spacing:.3f} mm、下段軸間 {road_spacing:.3f} mm")
    print(f"履帯周長 {track_outline.length:.3f} mm")

    if args.svg:
        export_side_view(args.svg)
