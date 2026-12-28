# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""既製品のワッシャとスペーサの簡略形状。寸法は内径・外径・長さ（mm）。"""

import argparse
from pathlib import Path

from build123d import Compound, Cylinder, Pos, export_step

PARTS = {
    "washer_3.2x6x0.5": (3.2, 6.0, 0.5),
    "washer_3.3x8x0.5": (3.3, 8.0, 0.5),
    "spacer_3x4x6.5": (3.0, 4.0, 6.5),
    "spacer_3x4x7.5": (3.0, 4.0, 7.5),
    "spacer_2x4.5x6.5": (2.0, 4.5, 6.5),
}


def build_ring(inner, outer, length):
    """中心を原点とする円筒形の貫通部品。"""
    if not 0 < inner < outer or length <= 0:
        raise ValueError("内径、外径、長さを確認してください")
    return (Cylinder(outer / 2, length) - Cylinder(inner / 2, length)).solid()


def build_washer_spacer(name):
    """登録済みの部品を生成する。ねじ山は省略する。"""
    return build_ring(*PARTS[name])


def build_sample(names):
    """指定部品を X 方向に並べたサンプルを返す。"""
    parts = []
    for index, name in enumerate(names):
        part = Pos(X=index * 12.0) * build_washer_spacer(name)
        part.label = name
        parts.append(part)
    return Compound(label="Washer and spacer sample", children=parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", nargs="+", choices=PARTS, default=list(PARTS))
    parser.add_argument("--sample", action="store_true", help="選択した部品を並べた STEP を出力")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    names = list(dict.fromkeys(args.part))
    if args.sample:
        path = args.output_dir / "sample_washer_spacer.step"
        export_step(build_sample(names), path)
        print(path)
        return
    for name in names:
        path = args.output_dir / f"pt_{name}.step"
        export_step(build_washer_spacer(name), path)
        print(path)


if __name__ == "__main__":
    main()
