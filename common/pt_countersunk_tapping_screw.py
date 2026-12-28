# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""十字穴付き皿頭タッピングビスの簡略形状。寸法の単位は mm。"""

import argparse
from pathlib import Path
from runpy import run_path

from build123d import Align, Box, Compound, Cone, Cylinder, Pos, export_step


ALIGN_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
# 簡略モデルの頭径、頭高さ、十字穴の幅・長さ・深さ。実物の規格寸法ではない。
# ねじ山、十字穴のテーパ、面取りは省略する。
# FDM 造形樹脂への直接ねじ込み用の設計出発点（CAD 上の下穴径 / 有効ねじ山深さ）:
# M2: φ1.6〜1.7 / 約4 mm、M3: φ2.4〜2.6 / 約6 mm、M4: φ3.2〜3.4 / 約8 mm。
# https://drmaker3d.com/blogs/news/screw-hole-sizes-for-3d-printed-parts
# 深さはねじ山が樹脂にかかる長さで、先端や入口の面取り、止まり穴の底すきまは含まない。
# 材料、ビスの種類、造形方向・条件で適正径は変わるため、実物で試して調整する。
# 下穴の周囲には壁を3周以上確保し、硬く割れやすい材料では大きめの穴から試す。
SCREW_DIMENSIONS = {
    2.0: (4.0, 1.0, 0.45, 2.0, 0.5),
    3.0: (6.0, 1.5, 0.65, 3.0, 0.8),
    4.0: (8.0, 2.0, 0.9, 4.0, 1.1),
}
AVAILABLE_LENGTHS = {size: (6.0, 10.0, 16.0, 20.0) for size in SCREW_DIMENSIONS}


def build_countersunk_tapping_screw(size, length):
    """頭の上面を Z=0、先端を Z=-length とする。length は頭を含む全長。"""
    if size not in SCREW_DIMENSIONS:
        raise ValueError(f"対応する呼び径: {tuple(SCREW_DIMENSIONS)}")
    if length not in AVAILABLE_LENGTHS[size]:
        raise ValueError(f"M{size:g} の対応長さ: {AVAILABLE_LENGTHS[size]} mm")
    diameter, height, slot_width, slot_length, slot_depth = SCREW_DIMENSIONS[size]
    tip_length = size / 2
    shaft_length = length - height - tip_length
    head = Pos(Z=-height) * Cone(size / 2, diameter / 2, height, align=ALIGN_BOTTOM)
    shaft = Pos(Z=-length + tip_length) * Cylinder(size / 2, shaft_length, align=ALIGN_BOTTOM)
    tip = Pos(Z=-length) * Cone(0, size / 2, tip_length, align=ALIGN_BOTTOM)
    slot_x = Pos(Z=-slot_depth) * Box(slot_length, slot_width, slot_depth, align=ALIGN_BOTTOM)
    slot_y = Pos(Z=-slot_depth) * Box(slot_width, slot_length, slot_depth, align=ALIGN_BOTTOM)
    return ((head + shaft + tip) - (slot_x + slot_y)).solid()


def build_sample(sizes, length=None, spacing=12.0):
    """全ねじの単体と M3 皿穴の単体・装着状態を並べる。"""
    combinations = [(size, screw_length) for size in sizes
                    for screw_length in ((length,) if length is not None else AVAILABLE_LENGTHS[size])]
    parts = []
    for index, (size, screw_length) in enumerate(combinations):
        screw = Pos(X=index * spacing) * build_countersunk_tapping_screw(size, screw_length)
        screw.label = f"M{size:g} x {screw_length:g} countersunk tapping screw"
        parts.append(screw)
    if 3.0 in sizes:
        bolt_helpers = run_path(str(Path(__file__).with_name("pt_countersunk_bolt.py")))
        hole_diameter = bolt_helpers["HOLE_DIAMETERS"][3.0][1]
        for index, fitted in enumerate((False, True)):
            x, y = index * spacing, 15
            plate = Pos(x, y, -6) * Box(10, 10, 6, align=ALIGN_BOTTOM)
            through = Pos(x, y, -6) * Cylinder(hole_diameter / 2, 6, align=ALIGN_BOTTOM)
            plate = plate - through - Pos(x, y, 0) * bolt_helpers["build_countersink"](3.0)
            plate.label = "M3 countersink fitted" if fitted else "M3 countersink empty"
            parts.append(plate)
            if fitted:
                screw_length = length if length is not None else 10.0
                inset = (bolt_helpers["COUNTERSINK_DIAMETERS"][3.0] - SCREW_DIMENSIONS[3.0][0]) / 2
                screw = Pos(x, y, -inset) * build_countersunk_tapping_screw(3.0, screw_length)
                screw.label = f"M3 x {screw_length:g} fitted tapping screw"
                parts.append(screw)
    return Compound(label="Countersunk tapping screw sample", children=parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=float, choices=SCREW_DIMENSIONS, nargs="+",
                        default=list(SCREW_DIMENSIONS), help="呼び径（既定: 全サイズ）")
    parser.add_argument("--length", type=float, choices=(6.0, 10.0, 16.0, 20.0),
                        help="頭を含む全長 mm（省略時: 全長さ）")
    parser.add_argument("--sample", action="store_true", help="サンプル STEP を出力")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent,
                        help="STEP の出力先（既定: common）")
    args = parser.parse_args()
    sizes = list(dict.fromkeys(args.size))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.sample:
        path = args.output_dir / "sample_countersunk_tapping_screw.step"
        export_step(build_sample(sizes, args.length), path)
        print(path)
        return
    for size in sizes:
        for length in ((args.length,) if args.length is not None else AVAILABLE_LENGTHS[size]):
            path = args.output_dir / f"pt_m{size:g}_countersunk_tapping_screw_{length:g}.step"
            export_step(build_countersunk_tapping_screw(size, length), path)
            print(path)


if __name__ == "__main__":
    main()
