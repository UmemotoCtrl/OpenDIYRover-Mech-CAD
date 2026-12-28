# /// script
# requires-python = ">=3.12,<=3.15.2"
# dependencies = ["build123d==0.15.0"]
# ///
"""クローラ片側の下側3輪、駆動ユニット、左アイドラのアセンブリ。単位は mm。"""

from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from build123d import Color, Compound, Plane, Pos, Rot, export_step
from cad_params import (
    BASE_THICKNESS,
    BOSS_LENGTH,
    BOSS_TIP_SPACING,
    ROAD_DIAMETER,
    ROAD_INSET,
    ROW_DROP,
    UPPER_DIAMETER,
)
from frame_fasteners import (
    FRAME_BOLT_LENGTH,
    SERVO_BOLT_LENGTH,
    SPACER_LENGTH,
    build_fastener_set,
    build_m3_bolt,
    build_road_spacer,
    build_road_washer,
    servo_seat_positions,
    frame_fastener_positions,
    upper_frame_fastener_positions,
)


def build_assembly(*, include_drive=True, include_idler=True):
    """クローラ側面図のXY座標に合わせ、奥側フレーム背面をZ=0とする。"""
    directory = Path(__file__).resolve().parent
    layout = run_path(str(directory / "sk_crawler.py"))
    frame_model = run_path(str(directory / "pt_pr_wheel_frame.py"))
    wheel_model = run_path(str(directory / "pt_pr_wheel.py"))

    center_z = BASE_THICKNESS + BOSS_LENGTH + BOSS_TIP_SPACING / 2
    drive_x = layout["upper_spacing"]
    center_x = drive_x / 2
    pitch = layout["road_spacing"]
    body_angle = layout["servo_body_angle"](
        ROAD_INSET, ROW_DROP, (UPPER_DIAMETER - ROAD_DIAMETER) / 2
    )
    drive_alignment = Pos(drive_x, 0) * Rot(Z=body_angle + 180)
    inner = frame_model["build_inner_frame"]()
    outer = frame_model["build_inner_frame"]().mirror(Plane(origin=(0, 0, center_z)))
    frame_color = Color(0.12, 0.38, 0.78)
    parts = []
    for label, frame in (("Inner frame", inner), ("Outer frame", outer)):
        solids = frame.solids()
        for solid in solids:
            solid.color = frame_color
        parts.append(Compound(label=label, children=solids))
    wheel = wheel_model["build_wheel"]().solid()
    spacer = build_road_spacer()
    washer = build_road_washer()
    _, _, wheel_nut = build_fastener_set()
    for offset in (-pitch, 0, pitch):
        position = Pos(center_x + offset, -ROW_DROP, center_z)
        placed_wheel = position * wheel
        placed_wheel.label = "Road wheel"
        placed_wheel.color = Color(0.24, 0.25, 0.27)
        placed_spacer = position * spacer
        placed_spacer.label = "Steel spacer 3 x 4 x 6.5"
        placed_spacer.color = Color(0.70, 0.72, 0.75)
        wheel_x = center_x + offset
        wheel_y = -ROW_DROP
        bolt = Pos(wheel_x, wheel_y, 2 * center_z) * build_m3_bolt(FRAME_BOLT_LENGTH)
        bolt.label = f"M3 x {FRAME_BOLT_LENGTH:g} road wheel bolt"
        nut = Pos(wheel_x, wheel_y) * wheel_nut
        nut.label = "M3 road wheel nut"
        washers = []
        for z in (-3.5, 3.5):
            placed_washer = position * Pos(Z=z) * washer
            placed_washer.label = "M3 washer 3.3 x 8 x 0.5"
            washers.append(placed_washer)
        parts.extend((placed_wheel, placed_spacer, bolt, nut, *washers))

    seat_positions = servo_seat_positions(drive_alignment)
    left_link, right_link = frame_fastener_positions(center_x, pitch)
    for position, length in (
        (left_link, FRAME_BOLT_LENGTH),
        (right_link, FRAME_BOLT_LENGTH),
        *((position, FRAME_BOLT_LENGTH) for position in upper_frame_fastener_positions(center_x, pitch)),
    ):
        spacer, bolt, nut = build_fastener_set(length)
        fasteners = []
        for model, label, color in (
            (spacer, f"{SPACER_LENGTH:g} mm frame spacer", Color(0.73, 0.75, 0.78)),
            (bolt, f"M3 x {length:g} socket head bolt", Color(0.33, 0.35, 0.38)),
            (nut, "M3 hex nut", Color(0.55, 0.57, 0.60)),
        ):
            if label == "M3 hex nut":
                continue
            part = position * model
            part.label = label
            part.color = color
            fasteners.append(part)
        parts.append(Compound(label="Frame fastener set", children=fasteners))

    if include_drive:
        drive = run_path(str(directory / "as_sts3215_70229.py"))["build_assembly"]()
        sprocket = next(part for part in drive.children if part.label.replace("_", " ") == "Tamiya 70229 sprocket")
        sprocket_center = sprocket.location.position
        # サーボ本体は出力軸から -X 側に伸びる。
        placement = (
            Pos(Z=center_z)
            * drive_alignment
            * Pos(-sprocket_center)
        )
        drive_parts = []
        for part in drive.children:
            if part.label.replace("_", " ") == "STS3215 servo and horn reference" and len(part.solids()) == 1:
                servo = part.solid()
                servo.label = part.label
                servo.color = part.children[0].color if part.children else part.color
                drive_parts.append(placement * servo)
            elif part.children:
                drive_parts.append(Compound(
                    label=part.label, children=[placement * child for child in part.children],
                ))
            else:
                drive_parts.append(placement * part)
        parts.append(Compound(label=drive.label, children=drive_parts))

        servo_spacer, servo_bolt, _ = build_fastener_set(SERVO_BOLT_LENGTH)
        servo_fasteners = []
        for position in seat_positions:
            installed_spacer = position * servo_spacer
            installed_spacer.label = f"{SPACER_LENGTH:g} mm servo mount spacer"
            installed_spacer.color = Color(0.73, 0.75, 0.78)
            installed_bolt = position * servo_bolt
            installed_bolt.label = f"M3 x {SERVO_BOLT_LENGTH:g} socket head bolt"
            installed_bolt.color = Color(0.33, 0.35, 0.38)
            servo_fasteners.extend((installed_spacer, installed_bolt))
        parts.append(Compound(label="Servo mount fasteners", children=servo_fasteners))

    if include_idler:
        # アイドラ軸のXY原点を保ち、車輪の幅方向の中心をそろえる。
        idler_wheel = Pos(Z=center_z) * wheel_model["build_idler_wheel"]().solid()
        idler_wheel.label = "Idler wheel"
        idler_wheel.color = Color(0.24, 0.25, 0.27)
        parts.append(idler_wheel)
        idler_spacer = Pos(Z=center_z) * build_road_spacer()
        idler_spacer.label = "Idler steel spacer 3 x 4 x 6.5"
        idler_spacer.color = Color(0.70, 0.72, 0.75)
        bolt = Pos(Z=2 * center_z) * build_m3_bolt(FRAME_BOLT_LENGTH)
        bolt.label = f"M3 x {FRAME_BOLT_LENGTH:g} idler bolt"
        nut = Pos() * wheel_nut
        nut.label = "M3 idler nut"
        washers = []
        for z in (-3.5, 3.5):
            placed_washer = Pos(Z=center_z + z) * washer
            placed_washer.label = "M3 idler washer 3.3 x 8 x 0.5"
            washers.append(placed_washer)
        parts.extend((idler_spacer, bolt, nut, *washers))

    return Compound(label="Road wheel row", children=parts)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", help="出力先の STEP ファイル")
    args = parser.parse_args()
    export_step(build_assembly(), args.output)
