"""生成元のある STEP を依存順に再生成する。リポジトリ内の出力は上書きする。"""

from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent

# 外部から取得した STEP は入力として使用し、出力対象には含めない。
# common はサンプルと、生成元のある PA2 ねじを出力する。
COMMANDS = [
    *((f"common/{name}.py", "--sample") for name in (
        "bolt_clearance_hole", "hex_socket", "pt_m3_plate_nut_6x1.6",
        "pt_sb_304550z", "pt_sb_406060zcd",
        "pt_washer_spacer", "pt_hex_nut", "pt_socket_head_bolt",
        "pt_countersunk_bolt", "pt_countersunk_tapping_screw",
    )),
    ("common/pt_pa2_tapping_screw.py",),
    ("crawler/pt_pr_wheel_frame.py",),
    ("crawler/pt_pr_wheel.py", "--all"),
    ("crawler/pt_pr_sts3215_mount.py", "crawler"),
    ("crawler/pt_pr_sts3215_horn_base.py", "crawler/pt_pr_sts3215_horn_base.step"),
    ("crawler/pt_tamiya_70229_sprocket.py", "crawler/pt_tamiya_70229_sprocket.step"),
    ("crawler/as_sts3215_70229.py", "crawler/as_sts3215_70229.step"),
    ("crawler/as_road_wheel_row.py", "crawler/as_road_wheel_row.step"),
    ("crawler/as_crawlers.py",),
    ("body/pt_pr_four_point_frame.py",),
    ("body/as_body.py", "--bridge-only"),
    ("body/as_makita_bl1015.py",),
    ("body/as_makita_bl1015.py", "--without-battery"),
    ("body/as_body.py",),
    ("top_mount/pt_tr_ws_2014b_speaker.py",),
    ("top_mount/pt_dfr1154.py",),
    ("top_mount/pt_pr_dfr1154_front_guard.py",),
    ("top_mount/pt_pr_dfr1154_spacer.py",),
    ("top_mount/pt_bus_servo_adapter_a.py",),
    ("top_mount/as_osw16f13_t.py",),
    ("top_mount/as_dfr1154_guard.py",),
    ("top_mount/as_top_mount.py",),
    ("as_rover_layout.py",),
    ("top_mount/pt_pr_h_frame.py",),
]


def main():
    for index, command in enumerate(COMMANDS, 1):
        print(f"[{index}/{len(COMMANDS)}] {' '.join(command)}", flush=True)
        try:
            subprocess.run([sys.executable, *command], cwd=ROOT, check=True)
        except subprocess.CalledProcessError as error:
            print(f"生成に失敗しました: {command[0]} (終了コード {error.returncode})", file=sys.stderr)
            return error.returncode or 1
    print("STEP の再生成が完了しました。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
