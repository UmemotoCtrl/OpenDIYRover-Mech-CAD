"""車体内で共有する組立位置・取付位置。単位 mm。"""
from pathlib import Path
from runpy import run_path

shared = run_path(str(Path(__file__).resolve().parent.parent / "rover_placement.py"))

# ホルダー外側とケース奥端を合わせる差し込み位置。
HOLDER_SLIDE_Y = -6.15
HOLDER_FASTENERS = ((0.0, -27.85, 12.4, 20.0), (0.0, 43.1, 1.4, 8.0))
FRAME_HOLES = ((22.76, -34.0), (-22.76, -34.0), (23.01, 36.95), (-22.76, 36.95))
FRAME_FASTENERS = tuple((x, y, 12.4, 30.0) if y < 0 else (x, y, 1.4, 20.0)
                        for x, y in FRAME_HOLES)
HOLDER_HOLES = ((-22.76, -21.0), (22.76, -21.0), (-23.01, 49.95), (22.76, 49.95))
TOP_INSERT_POSITIONS = shared["TOP_MOUNT_HOLES"]
# ホルダー上面 Z=53.6、クローラ座標の接地補正 Z=44.0。
UPPER_EDGE_Y = 53.6 - 44.0


def frame_nut_positions(side):
    """片側クローラの矩形四隅のフレーム外面位置を返す。"""
    sets = [part for part in side.children if part.label.replace("_", " ") == "Frame fastener set"]
    if len(sets) != 4:
        raise ValueError(f"Expected four frame fastener sets, got {len(sets)}")
    positions = []
    for group in sets:
        spacers = [part for part in group.children if "frame spacer" in part.label.replace("_", " ")]
        if len(spacers) != 1:
            raise ValueError("Expected one spacer per frame fastener set")
        bounds = spacers[0].bounding_box()
        positions.append((bounds.center().X, bounds.center().Y, bounds.min.Z - 3.0))
    return positions

