# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""左右の足回りとBL1015の配置検討用CAD。単位 mm、+Y が前、Z=0 が接地面。"""

from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
from xml.etree import ElementTree

from build123d import Color, Compound, ExportDXF, ExportSVG, LineType
from build123d import Align, Cone, Cylinder, Pos, Rot, export_step
from build123d.exporters import Drawing


ROOT = Path(__file__).resolve().parent
VIEW_GAP = 22.0


def build_axes():
    """車体の左後方に表示する、車体座標系と平行な座標軸。"""
    origin = Pos(-100, -110, 0)
    bottom = (Align.CENTER, Align.CENTER, Align.MIN)
    parts = []
    for name, rotation, color in (
        ('X axis', Rot(Y=90), Color(1, 0, 0)),
        ('Y axis', Rot(X=-90), Color(0, 0.7, 0)),
        ('Z axis', Rot(), Color(0, 0.3, 1)),
    ):
        arrow = Cylinder(0.7, 16, align=bottom).fuse(
            Pos(0, 0, 16) * Cone(2, 0, 4, align=bottom))
        arrow = origin * rotation * arrow.solid()
        arrow.label, arrow.color = name, color
        parts.append(arrow)
    return Compound(label='Coordinate axes (offset from origin)', children=parts)


def build_assembly():
    """同一の車体座標で定義された3つのアセンブリをまとめる。"""
    crawler = run_path(str(ROOT / "crawler/as_crawlers.py"))["build_assembly"]()
    body = run_path(str(ROOT / "body/as_body.py"))["build_assembly"]()
    top_mount = run_path(str(ROOT / "top_mount/as_top_mount.py"))["build_assembly"]()
    battery = next(part for part in body.children
                   if part.label.replace("_", " ").replace(".", " ").startswith("Makita 10 8"))
    assembly = Compound(label="OpenDIYRover layout", children=[crawler, body, top_mount])
    return assembly, battery


def project(shape, look_from, look_up):
    return Drawing(
        shape, look_at=(0, 0, 0), look_from=look_from,
        look_up=look_up, with_hidden=False,
    ).visible_lines


def label_svg(path, views):
    namespace = "http://www.w3.org/2000/svg"
    ElementTree.register_namespace("", namespace)
    tree = ElementTree.parse(path)
    root = tree.getroot()
    x, y, width, height = map(float, root.attrib["viewBox"].split())
    root.set("viewBox", f"{x} {y - 11} {width} {height + 15}")
    root.set("height", f"{height + 15}mm")

    def write_label(x, y, text, size, anchor="start"):
        label = ElementTree.SubElement(root, f"{{{namespace}}}text", {
            "x": str(x), "y": str(y), "font-size": str(size), "text-anchor": anchor,
            "font-family": "Meiryo, sans-serif", "fill": "#162a38",
        })
        label.text = text

    write_label(x + 4, y - 4, "OpenDIYRover 足回り・バッテリ配置", 5)
    for text, edges in views:
        bounds = edges.bounding_box()
        write_label(bounds.center().X, -bounds.min.Y + 6, text, 4, "middle")
    tree.write(path, encoding="utf-8", xml_declaration=True)


def export_views(assembly, battery, output):
    """第三角法で、同一寸法の上面・正面・左側面を一枚に配置する。"""
    bounds = assembly.bounding_box()
    top_position = Pos(Y=bounds.max.Z + bounds.max.Y + VIEW_GAP)
    side_position = Pos(X=bounds.min.X + bounds.min.Y - VIEW_GAP)
    side_direction = (-1, 0, 0)
    up = (0, 0, 1)

    battery_case = next(part for part in battery.children
                        if part.label.replace("_", " ").startswith("Makita BL1015"))
    views = [
        ("TOP", top_position * project(assembly, up, (0, -1, 0))),
        ("FRONT", project(assembly, (0, 1, 0), up)),
        ("LEFT", side_position * project(assembly, side_direction, up)),
        ("BL1015_REFERENCE", side_position * project(battery_case, side_direction, up)),
    ]

    svg = ExportSVG(margin=4)
    dxf = ExportDXF()
    for name, edges in views:
        reference = name == "BL1015_REFERENCE"
        line_type = LineType.DASHED if reference else LineType.CONTINUOUS
        svg.add_layer(name, line_type=line_type, line_color="#A05519" if reference else "#162A38")
        dxf.add_layer(name, line_type=line_type, color="yellow" if reference else "black")
        svg.add_shape(edges, layer=name)
        dxf.add_shape(edges, layer=name)
    svg_path = output / "rover_layout.svg"
    svg.write(svg_path)
    label_svg(svg_path, [
        ("上面図（下が進行方向）", views[0][1]),
        ("正面図", views[1][1]),
        ("左側面図（橙の破線＝BL1015）", views[2][1]),
    ])
    dxf.write(output / "rover_layout.dxf")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT)
    output = parser.parse_args().output_dir
    output.mkdir(parents=True, exist_ok=True)
    assembly, battery = build_assembly()
    export_step(Compound(label="OpenDIYRover layout", children=[assembly, build_axes()]),
                output / "as_rover_layout.step")
    export_views(assembly, battery, output)


if __name__ == "__main__":
    main()
