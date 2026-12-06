"""完整輸出流程：靜態繪圖 → SVG 分層動畫 → MP4 / GIF。"""

from pathlib import Path
import argparse
import os
import runpy
import subprocess
import sys

P = Path(__file__).resolve().parent
os.chdir(P)
(P / "outputs").mkdir(exist_ok=True)
parser = argparse.ArgumentParser(description=__doc__)
mode = parser.add_mutually_exclusive_group()
mode.add_argument("--static", action="store_true", help="只輸出 PNG / SVG")
mode.add_argument("--animation", action="store_true", help="使用現有 SVG，只重做動畫")
args, animation_args = parser.parse_known_args()
if not args.animation:
    sys.argv = [str(P / "create_orbital_planetary.py")]
    runpy.run_path(sys.argv[0], run_name="__main__")
if not args.static:
    subprocess.run(
        [sys.executable, str(P / "animate.py")] + animation_args, cwd=P, check=True
    )
print("Done: " + str(P / "outputs"))
