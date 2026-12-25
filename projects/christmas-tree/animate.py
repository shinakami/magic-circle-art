"""以專案本身的 SVG 幾何建立非生成式 12 秒循環影片。"""

from pathlib import Path
import argparse
from loop_renderer import render_animation

P = Path(__file__).resolve().parent
# 靜態與動態共用六層法陣定位。
CENTERS = [
    (800, 176, 139),
    (660, 346, 67),
    (940, 339, 62),
    (571, 461, 55),
    (800, 456, 62),
    (1023, 452, 53),
    (477, 573, 47),
    (707, 565, 38),
    (887, 563, 44),
    (1128, 572, 40),
    (375, 670, 33),
    (575, 657, 40),
    (800, 658, 31),
    (1019, 663, 33),
    (1228, 657, 36),
    (260, 762, 26),
    (475, 750, 24),
    (683, 765, 29),
    (902, 748, 24),
    (1113, 760, 26),
    (1343, 752, 30),
]

# 【時間、解析度】MP4 使用 4K/25fps；GIF 使用 720p/12.5fps，降低檔案大小。
DURATION = 12
FPS = 25
WIDTH = 3840
GIF_WIDTH = 1280
GIF_FPS = 12.5
# 【旋轉與背景】弧度振幅；0.16 約 9.2 度。FLOW 控制背景位移幅度。
ROTATION = 0.16
FLOW = 1.0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration", type=float, default=DURATION)
    parser.add_argument("--fps", type=float, default=FPS)
    parser.add_argument("--width", type=int, default=WIDTH)
    parser.add_argument("--gif-width", type=int, default=GIF_WIDTH)
    parser.add_argument("--gif-fps", type=float, default=GIF_FPS)
    args = parser.parse_args()
    render_animation(
        P, "Christmas_Tree", CENTERS, rotation=ROTATION, flow=FLOW, **vars(args)
    )


if __name__ == "__main__":
    main()
