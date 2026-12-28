"""PA2 × 5 なべ頭タッピングねじ。寸法は mm、頭部下面を Z=0 とする。"""

from pathlib import Path

from build123d import Align, Box, Cone, Cylinder, Pos, export_step


def build_pa2_tapping_screw():
    """既存のねじ参照形状を再現する。ねじ山は省略。"""
    bottom = (Align.CENTER, Align.CENTER, Align.MIN)
    shank = Pos(Z=-4.0) * Cylinder(1.0, 4.0, align=bottom)
    point = Pos(Z=-5.0) * Cone(0.0, 1.0, 1.0, align=bottom)
    head = Cylinder(1.75, 0.91, align=bottom)
    crown = Pos(Z=0.91) * Cone(1.75, 1.3475, 0.39, align=bottom)
    cross = (Pos(Z=0.585) * Box(2.205, 0.49, 0.715, align=bottom)).fuse(
        Pos(Z=0.585) * Box(0.49, 2.205, 0.715, align=bottom)
    )
    return shank.fuse(point, head, crown).cut(cross).solid()


if __name__ == "__main__":
    export_step(build_pa2_tapping_screw(), Path(__file__).with_name("pt_pa2_tapping_screw_5.step"))
