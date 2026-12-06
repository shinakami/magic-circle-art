"""以專案本身的 SVG 幾何建立非生成式 12 秒循環影片。"""

from pathlib import Path
import argparse
from loop_renderer import render_animation

P = Path(__file__).resolve().parent
# 【動態構圖】各法陣 (中心 x, 中心 y, 半徑)，使用原始 SVG viewBox 座標。
# 修改主繪圖程式的法陣位置後，請同步更新此列表；最前方是主法陣。
CENTERS = [
    (800, 450, 270),
    (300, 150, 44),
    (540, 185, 32),
    (1175, 235, 108),
    (1390, 148, 31),
    (1435, 655, 70),
    (1130, 755, 25),
    (295, 740, 51),
    (165, 555, 28),
    (514, 237, 23),
    (1190, 492, 67),
    (635, 744, 22),
    (1052, 340, 48),
    (1084, 389, 34),
    (1093, 427, 23),
    (1370, 480, 36),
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
        P, "Tree_of_Life", CENTERS, rotation=ROTATION, flow=FLOW, **vars(args)
    )


if __name__ == "__main__":
    main()
