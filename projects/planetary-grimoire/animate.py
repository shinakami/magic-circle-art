"""以專案本身的 SVG 幾何建立非生成式 12 秒循環影片。"""

from pathlib import Path
import argparse
from loop_renderer import render_animation

P = Path(__file__).resolve().parent
# 【動態構圖】各法陣 (中心 x, 中心 y, 半徑)，使用原始 SVG viewBox 座標。
# 修改主繪圖程式的法陣位置後，請同步更新此列表；最前方是主法陣。
CENTERS = [
    (607.2916666666666, 510.4166666666667, 218.75),
    (96.875, 587.5, 27.083333333333332),
    (346.875, 116.66666666666667, 45.833333333333336),
    (195.83333333333334, 790.625, 51.041666666666664),
    (898.9583333333334, 746.875, 33.333333333333336),
    (1182.2916666666667, 275.0, 113.54166666666667),
    (1041.6666666666667, 494.7916666666667, 66.66666666666667),
    (1481.25, 663.5416666666666, 72.91666666666667),
    (1390.625, 475.0, 36.458333333333336),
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
        P, "Planetary_Grimoire", CENTERS, rotation=ROTATION, flow=FLOW, **vars(args)
    )


if __name__ == "__main__":
    main()
