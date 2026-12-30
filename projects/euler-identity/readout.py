"""同一份向量數字同時供海報與動畫讀取，所有讀數均取自當幀的相位。"""

from pathlib import Path
from math import sin, cos, pi, tau, degrees
from matplotlib.font_manager import FontProperties
import os
from functools import lru_cache
import json, io
import resvg_py
from PIL import Image
from matplotlib.textpath import TextPath

from matplotlib.path import Path as MplPath

PALETTE = json.loads(
    (Path(__file__).resolve().parent / "assets/palette.json").read_text()
)
G, B, W = [PALETTE[k] for k in ("gold", "ice", "pearl")]
# 三塊局部向量讀值，單位為 1600 × 900 設計像素。
REGIONS = ((161, 400, 166, 50), (716, 832, 169, 49), (724, 675, 153, 39))


def values(theta):
    """θ 從正實軸起算；從正虛軸起算需減 π/2，再折回同一個週期。"""

    def coordinate(v):
        if abs(v) < 0.00005:
            return "0.0000"
        return f"{v:+.4f}".replace("-", "−")

    def radians(v):
        # 防止恰好抵達正軸時，浮點誤差把 0 顯示成 2π。
        v = v % tau
        return f"{0.0 if tau - v < 1e-10 else v:.4f}"

    return (
        coordinate(cos(theta)),
        coordinate(sin(theta)),
        radians(theta),
        radians(theta - pi / 2),
    )


# 用等寬字形做活字，空間不足時仍然維持小數點固定，不會因正負號跳動。

font = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/consola.ttf"
face = (
    FontProperties(fname=str(font))
    if font.is_file()
    else FontProperties(family="DejaVu Sans Mono")
)


@lru_cache(None)
def glyph(char):
    p = TextPath((0, 0), char, size=100, prop=face)
    ref = TextPath((0, 0), "0", size=100, prop=face).get_extents()
    x0, y0 = (ref.x0 + ref.x1) / 2, (ref.y0 + ref.y1) / 2
    d = []
    for coords, kind in p.iter_segments(curves=True, simplify=False):
        if kind == MplPath.CLOSEPOLY:
            d.append("Z")
            continue
        d.append(
            {1: "M", 2: "L", 3: "Q", 4: "C"}[kind]
            + " ".join(f"{u - x0:.2f},{y0 - v:.2f}" for u, v in coords.reshape(-1, 2))
        )
    return "".join(d)


def inscription(x, y, txt, sz, c, radius=0):
    # 圓的南側從左往右讀。每字沿切線轉動，數值改變時弧長固定。
    out = [
        f'<g aria-label="{txt}" fill="{c}" stroke="#080B0E" stroke-width="15" stroke-linejoin="round" paint-order="stroke fill">'
    ]
    for j, ch in enumerate(txt):
        if ch == " ":
            continue
        dx = (j - (len(txt) - 1) / 2) * sz * 0.575
        a = dx / radius if radius else 0
        xx, yy = (x + radius * sin(a), y + radius * cos(a)) if radius else (x + dx, y)
        out.append(
            f'<path transform="translate({xx:.3f} {yy:.3f}) rotate({-degrees(a):.3f}) scale({sz / 100})" d="{glyph(ch)}"/>'
        )
    return "".join(out) + "</g>"


def fragments(theta):
    re, im, a, b = values(theta)
    # 上排為帶正負號的實／虛部，下排為從該正軸逆時針量起的弧度。
    return (
        inscription(244, 415, f"Re(z) = {re:>7}", 16, G)
        + inscription(244, 435, f"θRe = {a} RAD", 13.5, W),
        inscription(800, 846, f"Im(z) = {im:>7}", 16, B)
        + inscription(800, 866, f"θIm = {b} RAD", 13.5, W),
        inscription(800, 450, f"θ = {a} RAD", 15.8, W, 248.7),
    )


def update(texture, theta, width, height):
    """只傳送讀數區塊到 GPU。靜態星盤和字標不需重複上傳。"""
    for region, part in zip(REGIONS, fragments(theta)):
        x, y, w, h = region
        area = (
            round(x * width / 1600),
            round(y * height / 900),
            round(w * width / 1600),
            round(h * height / 900),
        )
        doc = f'<svg xmlns="http://www.w3.org/2000/svg" width="{area[2]}" height="{area[3]}" viewBox="{x} {y} {w} {h}" preserveAspectRatio="none">{part}</svg>'
        png = resvg_py.svg_to_bytes(svg_string=doc, skip_system_fonts=True)
        image = Image.open(io.BytesIO(png)).convert("RGBA")
        texture.write(image.tobytes(), viewport=area)
