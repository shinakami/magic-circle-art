"""以專案本身的 SVG 幾何建立非生成式 12 秒循環影片。"""

from pathlib import Path
import argparse, json
from loop_renderer import render_animation

P = Path(__file__).resolve().parent
# 【座標】設計畫布為 1600 × 900，主盤、i 的冪次盤、半周盤與遠處衛星。
# 首項為單位圓的 (中心 x, 中心 y, 半徑)，幾何、動畫與預覽程式共用。
# 沿用 05 的連線順序，重新布置 18 個節點。節點 8 位於畫面正中央。
# pygame-console 會直接解析此陣列。與圓心共用的節點也從這裡取得位置。
CENTERS = [
    (800.0, 450.0, 237.5),
    (326.0, 132.0, 50),
    (1350.0, 176.0, 123.75),
    (1152.0, 178.0, 36),
    (96.875, 587.5, 32.5),
    (1082.0, 738.0, 38.75),
    (1143.75, 807.2916666667, 23.75),
    (1496.0, 404.0, 42.5),
]
ORBITS = json.loads((P / "assets/orbits.json").read_text(encoding="utf8"))
NODES = [
    CENTERS[node["center"]][:2]
    if isinstance(node, dict)
    else (node[0] * 25 / 24, node[1] * 25 / 24)
    for node in ORBITS["nodes"]
]
# 【時間、解析度】MP4 使用 4K/25fps；GIF 使用 720p/12.5fps，降低檔案大小。
DURATION = 12
FPS = 25
WIDTH = 3840
GIF_WIDTH = 1280
GIF_FPS = 12.5
# 【旋轉與背景】弧度振幅；0.32 約 18.3 度。FLOW 控制星雲明暗起伏。
ROTATION = 0.32
FLOW = 0.62


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration", type=float, default=DURATION)
    parser.add_argument("--fps", type=float, default=FPS)
    parser.add_argument("--width", type=int, default=WIDTH)
    parser.add_argument("--gif-width", type=int, default=GIF_WIDTH)
    parser.add_argument("--gif-fps", type=float, default=GIF_FPS)
    args = parser.parse_args()
    render_animation(
        P, "Euler_Identity", CENTERS, rotation=ROTATION, flow=FLOW, **vars(args)
    )


if __name__ == "__main__":
    main()
