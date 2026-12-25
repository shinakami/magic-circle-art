"""冬至星圖。每一層共用同一組幾何參數，索引由樹頂往下。"""

from pathlib import Path
from math import sin, cos, pi, tau
import random
import json
import io
import base64
import moderngl
import resvg_py
from PIL import Image

P = Path(__file__).resolve().parent
OUT = P / "outputs"
palette = json.loads((P / "assets/palette.json").read_text())
G, L, M, T, R, K = [
    palette[k] for k in ("gold", "light", "mint", "pine", "ruby", "ink")
]
# 由樹頂向下，每層比上一層多一座法陣。與動畫、預覽器共用座標。
from animate import CENTERS

TIERS = [CENTERS[i * (i + 1) // 2 : (i + 1) * (i + 2) // 2] for i in range(6)]
WEIGHT = 1.0
svg = []
layer = "network"
rng = random.Random(1225)


def background():
    # GPU 著色器繪製底色，嵌入 SVG 後可直接移動成品。
    ctx = moderngl.create_standalone_context(require=330)
    fb = ctx.simple_framebuffer((2400, 1350))
    fb.use()
    prog = ctx.program(
        vertex_shader="""#version 330
    out vec2 uv;
    void main(){
        uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
        gl_Position=vec4(uv*2.-1.,0.,1.);
    }""",
        fragment_shader=(P / "background.glsl").read_text(encoding="utf8"),
    )
    ctx.vertex_array(prog, []).render(vertices=3)
    im = Image.frombytes("RGB", fb.size, fb.read(alignment=1))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    ctx.release()
    return base64.b64encode(buf.getvalue()).decode()


def emit(s):
    svg.append(s[:-2] + f' data-layer="{layer}"/>')


def circle(x, y, r, c=G, w=0.7, a=1, fill="none"):
    emit(
        f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" stroke="{c}" stroke-width="{w * WEIGHT:.2f}" opacity="{a:.3f}" fill="{fill}"/>'
    )


def dot(x, y, r, c=L, a=1):
    circle(x, y, r, "none", 0, a, c)


def path(pts, c=G, w=0.65, a=1, closed=False, fill="none"):
    d = "M" + " ".join(f"{x:.2f},{y:.2f}" for x, y in pts) + ("Z" if closed else "")
    emit(
        f'<path d="{d}" stroke="{c}" stroke-width="{w * WEIGHT:.2f}" opacity="{a:.3f}" fill="{fill}"/>'
    )


def polar(x, y, r, t):
    return x + r * sin(t), y - r * cos(t)


def arc(x, y, r, t0, t1, w=0.56, a=0.68):
    path([polar(x, y, r, t0 + (t1 - t0) * j / 280) for j in range(281)], M, w, a)


def code(x, y, r, t, txt, size=10):
    # 依圓周的切線逐字旋轉，文字在動畫中維持靜止。
    for j, ch in enumerate(txt):
        q = t + j * size * 0.61 / r
        xx, yy = polar(x, y, r, q)
        svg.append(
            f'<text data-layer="labels" transform="translate({xx:.3f},{yy:.3f}) rotate({q * 180 / pi:.3f})" font-family="Consolas" font-size="{size}" fill="{L}" opacity=".86">{ch}</text>'
        )


def orbit(x, y, a, b, angle, opacity=0.5):
    # 以旋轉矩陣將橢圓軌道斜置。
    pts = []
    for j in range(721):
        t = tau * j / 720
        u, v = a * cos(t), b * sin(t)
        pts.append(
            (x + u * cos(angle) - v * sin(angle), y + u * sin(angle) + v * cos(angle))
        )
    path(pts, R if b == 49 or a in (235, 394, 560) else G, 1.05 if a in (235, 394, 560) else 0.72, opacity)


def chart():
    # 畫外圓心與不同半徑的大圓弧，延續原始參考圖的取景。
    for x, y, r in [
        (719, 513, 771),
        (719, 513, 752),
        (719, 513, 725),
        (719, 513, 557),
        (1720, 648, 388),
        (1720, 648, 395),
        (105, 996, 258),
        (105, 996, 264),
        (78, 97, 257),
        (78, 97, 265),
        (1495, -139, 330),
    ]:
        circle(x, y, r, G if r in (752, 395, 264, 265) else M, 0.72, 0.49 if r != 771 else 0.82)
    for _ in range(1250):
        dot(
            rng.random() * 1600,
            rng.random() * 900,
            rng.uniform(0.14, 0.61),
            M,
            rng.uniform(0.15, 0.66),
        )
    # 遠處的衛星與細線。外圍組合保持疏落，避免干擾樹形。
    nodes = [
        (78, 408, 32),
        (210, 252, 61),
        (411, 103, 22),
        (520, 300, 18),
        (1087, 87, 26),
        (1251, 245, 93),
        (1504, 133, 21),
        (1420, 496, 54),
        (1540, 701, 18),
    ]
    for ids in [(0, 1, 2, 3, 0), (4, 5, 6, 7, 8), (5, 7), (1, 3)]:
        path([nodes[j][:2] for j in ids], M, 0.67, 0.55)
    for j, k in [(0, 15), (3, 3), (2, 0), (4, 2), (5, 5), (7, 14), (8, 20)]:
        path([nodes[j][:2], CENTERS[k][:2]], T, 0.6, 0.53)
    for x, y, r in nodes:
        circle(x, y, r, M, 0.78, 0.81)
        circle(x, y, r - 4, G, 0.65, 0.78)
        dot(x, y, 1.8, L)
    for j in range(3):
        circle(1251 + j * 18, 245 - j * 15, 42 + j * 8, M, 0.55, 0.68)
    orbit(1251, 245, 155, 33, -0.71)
    orbit(210, 252, 111, 30, -0.39)
    code(1251, 245, 103, -1.94, "u, v = a*cos(t), b*sin(t)", 10)
    code(210, 252, 72, -1.54, "t = tau*j/720", 10)
    code(719, 513, 569, -1.89, "x + u*cos(angle) - v*sin(angle)", 11)


def structure():
    # 逐層接到上方兩個節點，另以折返的長線刻出三層枝尖。
    for i, row in enumerate(TIERS[1:], 1):
        for j, (x, y, r) in enumerate(row):
            for px, py, _ in TIERS[i - 1][max(0, j - 1) : j + 1]:
                path([(px, py), (x, y)], T, 1.0, 0.86)
    for sign in [-1, 1]:
        outline = [
            (0, 41),
            (302, 391),
            (201, 366),
            (430, 588),
            (301, 548),
            (610, 791),
            (0, 748),
        ]
        pts = [(800 + sign * u, v) for u, v in outline]
        path(pts, T, 1.65, 1)
        for j, (x, y) in enumerate(pts[1:-1]):
            dot(x, y, 2.3, G)
            circle(x, y, 6 if j % 2 else 10, R, 1.3, 1)
            path([(x, y), TIERS[j + 1][0 if sign < 0 else -1][:2]], G, 0.82, 0.92)
        for j in [1, 3, 5]:
            path([pts[j], (800, pts[j][1] - 86)], G, 0.71, 0.72)
        path(
            [(800 + sign * 60, 755), (800 + sign * 30, 851), (800, 865)], G, 0.99, 0.94
        )
    path([(800, 41), (800, 865)], M, 0.67, 0.62)
    for r in (24, 29, 37):
        circle(800, 825, r, G if r != 29 else R, 0.67, 0.75)
    orbit(800, 825, 131, 23, -0.04, 0.86)
    for i in [1, 3, 5]:
        orbit(
            800,
            TIERS[i][0][1] + 4,
            [0, 235, 0, 394, 0, 560][i],
            30 + i * 5,
            -0.045,
            0.86,
        )
    orbit(800, 176, 254, 49, -0.45, 0.68)
    orbit(800, 176, 254, 57, -0.45, 0.53)
    code(800, 176, 154, -1.57, "t = tau*j/ticks", 11)
    code(800, 176, 154, 0.31, "rank = 6 - i", 11)
    code(571, 461, 69, -1.79, "ticks = 16*rank", 10)
    code(1128, 572, 54, -0.85, "n = 5 + 2*j", 9)
    code(800, 456, 74, -1.34, "step = 2", 10)


def seal(x, y, r, i):
    # 越往上，增加軌道、刻度、星形與內擺線。各層保持透明。
    rank = 6 - i
    # 樹頂主環用暖金，其他圓環交錯使用紅色與松綠色。
    column = TIERS[i].index((x, y, r))
    rim = G if i == 0 else (R if (column + i) % 2 else T)
    circle(x, y, r, rim, 1.38, 1)
    circle(x, y, r - 4, G, 0.78, 0.92)
    for j in range(rank - 1):
        circle(x, y, r * [0.79, 0.64, 0.4, 0.88, 0.18][j], (T, G, R, M, G)[j], 0.78, 0.9)
    if rank > 1:
        ticks = 16 * rank
        for j in range(ticks):
            t = tau * j / ticks
            path(
                [polar(x, y, r - 4, t), polar(x, y, r - (10 if j % 4 == 0 else 6), t)],
                G,
                0.84,
                0.94,
            )
    if rank >= 3:
        for j in range(rank - 2):
            t = 0.83 + j * 1.61 + x * 0.017
            arc(x, y, r + 5 + 2.4 * j, t, t + 1.83, 0.69, 0.86)
    for j in range(min(2, rank - 1)):
        n = 5 + 2 * j
        step = 2
        radius = r * (0.64 if j == 0 and rank > 2 else 0.79)
        pts = [polar(x, y, radius, tau * k * step / n + j * 0.38) for k in range(n)]
        path(pts, G if j == 0 else R, 1.27 if j == 0 else 0.97, 0.98, True)
        if rank >= 4:
            for xx, yy in pts:
                circle(xx, yy, r * 0.014, M, 0.65, 0.95)
    if rank >= 4:
        # 與原始參考圖相同的五尖內擺線，中心改為朝上。
        pts = []
        for j in range(401):
            t = tau * j / 400
            pts.append(
                (
                    x + r * 0.32 * (sin(t) - 0.25 * sin(4 * t)),
                    y - r * 0.32 * (cos(t) + 0.25 * cos(4 * t)),
                )
            )
        path(pts, L, 0.89, 0.96)
    if rank >= 5:
        for j in range(3):
            t = 1.1 + j * 0.24
            xx, yy = polar(x, y, r, t)
            circle(xx, yy, r * (0.14 - j * 0.026), M, 0.63, 0.86)
    if rank == 6:
        for j in range(5):
            t = tau * j / 5
            xx, yy = polar(x, y, r * 0.64, t)
            circle(xx, yy, 7, R, 1.36, 1)
            dot(xx, yy, 1.8, G)
            path([(xx, yy), polar(x, y, r * 0.97, t)], G, 1.1, 1)
        circle(x, y, 9, G, 1.2, 1)
    dot(x, y, 2.8 if not i else 1.9, L)


def main():
    global layer
    OUT.mkdir(exist_ok=True)
    svg.append(
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="3840" height="2160" viewBox="0 0 1600 900">'
    )
    layer = "background"
    emit(
        f'<image width="1600" height="900" xlink:href="data:image/png;base64,{background()}"/>'
    )
    layer = "network"
    chart()
    structure()
    for k, (x, y, r) in enumerate(CENTERS):
        layer = k
        svg.append(f'<g id="seal-{k + 1:02}">')
        seal(x, y, r, next(i for i, row in enumerate(TIERS) if (x, y, r) in row))
        svg.append("</g>")
    svg.append("</svg>")
    source = "\n".join(svg)
    (OUT / "Christmas_Tree.svg").write_text(source, encoding="utf8")
    png = resvg_py.svg_to_bytes(svg_string=source, width=3840, height=2160)
    (OUT / "Christmas_Tree.png").write_bytes(png)
    Image.open(io.BytesIO(png)).resize((1600, 900), Image.Resampling.LANCZOS).save(
        OUT / "christmas_tree_preview.png"
    )


if __name__ == "__main__":
    main()
