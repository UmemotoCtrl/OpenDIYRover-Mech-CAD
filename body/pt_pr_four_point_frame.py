"""10 mm角の四辺フレーム。座標は車体座標、単位 mm。"""
from build123d import Box, Color, Compound, Cone, Cylinder, GeomType, Pos, Rot
from math import atan2, degrees, hypot
from pathlib import Path
from runpy import run_path

build_bolt_clearance_hole = run_path(str(Path(__file__).resolve().parent.parent / "common/bolt_clearance_hole.py"))["build_bolt_clearance_hole"]
insert_model = run_path(str(Path(__file__).resolve().parent.parent / "common/pt_sb_304550z.py"))
build_insert_bore = insert_model["build_insert_bore"]

BAR_SIZE = 10.0
M3_TAP_DRILL = 2.5  # M3ねじ用の下穴。ねじ山はモデル化しない。
TAP_DEPTH = 8.0
INSERT_BORE_DIAMETER = insert_model["BORE_DIAMETER"]
INSERT_DEPTH = insert_model["BORE_DEPTH"]
layout = run_path(str(Path(__file__).resolve().parent / "assembly_params.py"))
HOLDER_HOLES = layout["HOLDER_HOLES"]
TOP_INSERT_POSITIONS = layout["TOP_INSERT_POSITIONS"]

def add_x_brace(frame, y_min, y_max, z, placement=None):
    """内側開口の対角線に10 mm角の筋交いを一体化する。"""
    half_width = 26.0
    mid_y = (y_min + y_max) / 2
    length = hypot(2 * half_width, y_max - y_min) + 20
    angle = degrees(atan2(y_max - y_min, 2 * half_width))
    limit = Pos(0, mid_y, z) * Box(2 * half_width + 0.4, y_max - y_min + 0.4, BAR_SIZE)
    bars = [(Pos(0, mid_y, z) * Rot(Z=a) * Box(length, BAR_SIZE, BAR_SIZE)) & limit
            for a in (angle, -angle)]
    if placement is not None:
        bars = [placement * bar for bar in bars]
    return frame.fuse(*bars).solid()


def cut_side_holes(frame, inner_face_x, hole_ys, hole_z):
    """側面のインサート下穴と奥側のねじ逃げを加工する。"""
    x = abs(inner_face_x)
    cutters = []
    for sign in (-1, 1):
        for y in hole_ys:
            cutters.append(Pos(sign * (x - TAP_DEPTH / 2), y, hole_z) * Rot(Y=90)
                           * Cylinder(M3_TAP_DRILL / 2, TAP_DEPTH))
            cutters.append(Pos(sign * x, y, hole_z) * Rot(Y=sign * 90) * build_insert_bore())
    return frame.cut(*cutters).solid()


def build_frame(inner_face_x, hole_y_a, hole_y_b, hole_z, extension=0.0):
    """左右の支持部の内面と、2列の取付穴中心から枠を作る。"""
    x = abs(inner_face_x)
    y_min, y_max = sorted((hole_y_a, hole_y_b))
    if x <= BAR_SIZE or y_max - y_min <= BAR_SIZE:
        raise ValueError('Frame is too small for 10 mm bars')
    if extension < 0:
        raise ValueError('Frame extension must be nonnegative')
    y_mid = (y_min + y_max + extension) / 2
    # 四辺が同一平面にある10 mm角材の一体枠。
    frame = Pos(0, y_mid, hole_z) * Box(2*x, y_max-y_min+BAR_SIZE+extension, BAR_SIZE)
    opening = Pos(0, y_mid, hole_z) * Box(2*x-2*BAR_SIZE, y_max-y_min-BAR_SIZE+extension, BAR_SIZE+2)
    frame = frame - opening
    frame = cut_side_holes(frame, x, (y_min, y_max), hole_z)
    frame.label = '10x10 four-point frame'
    return frame


def build_horizontal_frame():
    """ホルダー取付穴、逃げ、突出端を加工する。"""
    inner_face_x, hole_z = 36.0, 58.6
    frame = build_frame(inner_face_x, 27.34652394888115, -22.34652305111885, hole_z, extension=45.0)
    # ホルダー上面の4穴に合わせて横桟と仮の貫通穴を設ける。
    holder_holes = HOLDER_HOLES
    crossbars = [Pos(0, y, hole_z) * Box(2 * abs(inner_face_x), 10, 10)
                 for y in (-21.0, 49.95)]
    frame = frame.fuse(*crossbars).cut(*[
        Pos(x, y, hole_z - 6) * build_bolt_clearance_hole(3, 12) for x, y in holder_holes
    ]).solid()
    frame.label = "10x10 four-point frame"
    # ホルダー中央の固定ねじ頭に、下面から 0.5 mm の余裕を設ける。
    pocket = Pos(0, 14.475, 55.10000005) * Box(7.0, 77.95, 4.0000001)
    frame = (frame - pocket).solid()
    frame.label = "10x10 four-point frame"
    # 対向する水平フレームの後面を 0.5 mm 逃がす。
    bounds = frame.bounding_box()
    clearance = 0.5
    relief = Pos(bounds.center().X, bounds.min.Y - 0.5 + clearance / 2, bounds.center().Z) * Box(
        bounds.size.X + 2, 1 + clearance, bounds.size.Z + 2
    )
    frame = frame.cut(relief).solid()
    # 突出端の幅方向エッジを、上面 C3・下面 R5 にする。
    bounds = frame.bounding_box()
    end_edges = [edge for edge in frame.edges()
                 if edge.geom_type == GeomType.LINE
                 and abs(edge.length - bounds.size.X) < 1e-6
                 and abs(edge.center().Y - bounds.max.Y) < 1e-6]
    if len(end_edges) != 2:
        raise ValueError("Expected two full-width edges at the frame extension end")
    frame = frame.chamfer(3.0, None, [max(end_edges, key=lambda edge: edge.center().Z)])
    lower_edges = [edge for edge in frame.edges()
                   if edge.geom_type == GeomType.LINE
                   and abs(edge.length - bounds.size.X) < 1e-6
                   and abs(edge.center().Y - bounds.max.Y) < 1e-6
                   and abs(edge.center().Z - bounds.min.Z) < 1e-6]
    if len(lower_edges) != 1:
        raise ValueError("Expected one lower edge at the frame extension end")
    frame = frame.fillet(5.0, lower_edges)
    # 同じ横桟の開口側にも上面 C3・下面 R5 を設ける。
    inner_y = bounds.max.Y - BAR_SIZE
    inner_width = bounds.size.X - 2 * BAR_SIZE
    def inner_edge(z):
        edges = [edge for edge in frame.edges()
                 if edge.geom_type == GeomType.LINE
                 and abs(edge.length - inner_width) < 1e-6
                 and abs(edge.center().Y - inner_y) < 1e-6
                 and abs(edge.center().Z - z) < 1e-6]
        if len(edges) != 1:
            raise ValueError("Expected one inner edge on the frame extension bar")
        return edges

    frame = frame.chamfer(3.0, None, inner_edge(bounds.max.Z))
    inner_edge(bounds.min.Z)  # 対象の辺が残っていることを確認する。
    radius = 5.0
    corner = Pos(0, inner_y + radius / 2, bounds.min.Z + radius / 2) * Box(
        inner_width, radius, radius
    )
    round_keep = Pos(0, inner_y + radius, bounds.min.Z + radius) * Rot(Y=90) * Cylinder(
        radius, inner_width + 2
    )
    frame = frame.cut(corner - round_keep).solid()
    frame = add_x_brace(frame, -16.0, 44.95, hole_z)
    # 前側横桟の端面をホルダー前端 Y=53.45 に合わせる。
    frame = frame.cut(Pos(0, 54.2, hole_z) * Box(52.0, 1.5, BAR_SIZE + 2)).solid()
    # 筋交い追加後に再加工し、上面から 90 度の皿座を設ける。
    cutters = []
    for x, y in HOLDER_HOLES:
        cutters.append(Pos(x, y, hole_z - 6) * build_bolt_clearance_hole(3, 12))
    frame = frame.cut(*cutters).solid()
    frame = cut_side_holes(frame, inner_face_x, (27.34652394888115, -22.34652305111885), hole_z)
    # 上面の左右の10 mm角セル中心にインサート穴を設ける。
    # 円筒部の奥は、軸に対し45°の円錐（頂角90°）で閉じる。
    radius = INSERT_BORE_DIAMETER / 2
    top = hole_z + BAR_SIZE / 2
    cutters = []
    for x, y in TOP_INSERT_POSITIONS:
        cutters.extend((
            Pos(x, y, top) * build_insert_bore(),
            Pos(x, y, top - INSERT_DEPTH - radius / 2) * Cone(0, radius, radius),
        ))
    return frame.cut(*cutters).solid()


def finish_rear_frame(frame_rear):
    """傾斜枠の前後の角を加工する。"""
    # 前側の上下角を R5、後側の上下角を C2 とする。
    width = frame_rear.bounding_box().size.X
    cross_edges = [edge for edge in frame_rear.edges()
                   if edge.geom_type == GeomType.LINE and abs(edge.length - width) < 1e-6]
    if len(cross_edges) != 4:
        raise ValueError("Expected four full-width edges on the second frame")
    by_height = sorted(cross_edges, key=lambda edge: edge.center().Z)
    rounded_edges = [max(pair, key=lambda edge: edge.center().Y)
                     for pair in (by_height[:2], by_height[2:])]
    chamfered_edges = [edge for edge in cross_edges if edge not in rounded_edges]
    frame_rear = frame_rear.fillet(5.0, rounded_edges)
    # 面取り対象は位置で取り直す（フィレット後にエッジが再生成される）。
    chamfer_points = [edge.center() for edge in chamfered_edges]
    chamfer_edges = [edge for edge in frame_rear.edges()
                     if edge.geom_type == GeomType.LINE
                     and abs(edge.length - width) < 1e-6
                     and any((edge.center() - point).length < 1e-6 for point in chamfer_points)]
    if len(chamfer_edges) != 2:
        raise ValueError("Expected two full-width edges for C2 chamfers")
    frame_rear = frame_rear.chamfer(2.0, None, chamfer_edges)
    return frame_rear


def build_rear_frame():
    """加工済み傾斜枠を、取付位置に合わせた車体座標で返す。"""
    frame = build_frame(36.0, -22.439696967650878, 22.439696967650878, 0)
    placement = Pos(0, -34.84652305111885, 36.3) * Rot(X=degrees(atan2(44.6, 5.0)))
    frame = finish_rear_frame(placement * frame)
    return add_x_brace(frame, -17.439696967650878, 17.439696967650878, 0, placement)


if __name__ == "__main__":
    from argparse import ArgumentParser
    from pathlib import Path
    from build123d import export_step

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    export_step(build_horizontal_frame(), args.output_dir / "pt_pr_four_point_frame.step")
    export_step(build_rear_frame(), args.output_dir / "pt_pr_second_four_point_frame.step")
