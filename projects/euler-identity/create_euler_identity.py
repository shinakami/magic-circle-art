"""歐拉恆等式：級數、投影和半圈各自成層。"""

from pathlib import Path
import json, math, random, os
from math import sin, cos, tau, pi
import resvg_py
from matplotlib import rc_context
from matplotlib.path import Path as MplPath
from matplotlib.textpath import TextPath
from arc_labels import point, svg, text, reserve, labels, reserved, flush_labels
from animate import CENTERS, NODES, ORBITS
from base64 import b64encode
from golden_nebula import ensure as golden_sky
from html import escape
from readout import fragments, REGIONS

P = Path(__file__).resolve().parent
OUT = P / "outputs"
NAME = "Euler_Identity"
C = json.loads((P / "assets/palette.json").read_text())
N, S, W, G, B, T = [C[k] for k in ("night", "silver", "pearl", "gold", "ice", "steel")]
X, Y, R = CENTERS[0]
WEIGHT = 1.0
NEBULA = 0.79
# 海報定格在第二象限，實部為負，虛部為正。
POSTER_PHASE = 0.69 * pi
rng = random.Random(271828)


def group(name, layer="engraving"):
    svg.append(f'<g id="{name}" data-layer="{layer}">')


def end():
    svg.append("</g>")


def path(pts, c=S, w=0.63, a=0.7, dash="", close=False, fill="none"):
    d = "M" + " ".join(f"{x:.2f},{y:.2f}" for x, y in pts) + ("Z" if close else "")
    style = f' stroke-dasharray="{dash}"' if dash else ""
    svg.append(
        f'<path d="{d}" fill="{fill}" stroke="{c}" stroke-width="{w * WEIGHT:.3f}" opacity="{a:.3f}"{style}/>'
    )


def circle(x, y, r, c=S, w=0.66, a=0.78, fill="none", dash=""):
    style = f' stroke-dasharray="{dash}"' if dash else ""
    svg.append(
        f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r:.3f}" fill="{fill}" stroke="{c}" stroke-width="{w * WEIGHT:.3f}" opacity="{a:.3f}"{style}/>'
    )


def dot(x, y, r=1.9, c=W, a=1):
    circle(x, y, r, "none", 0, a, c)


def beacon(x, y, r, c=G):
    for j in range(1, 12):
        dot(x, y, r * (1 + j * 0.67), c, 0.081 * (1 - j / 12))
    dot(x, y, r * 1.28, c)
    dot(x, y, r * 0.78, W)


def arc(x, y, r, start, stop, c=S, w=0.65, a=0.65, dash=""):
    n = max(16, int(abs(stop - start) * r / 150))
    path(
        [
            point(x, y, r, math.radians(start + (stop - start) * i / n))
            for i in range(n + 1)
        ],
        c,
        w,
        a,
        dash,
    )


def ellipse(x, y, a, b, angle, c=T, alpha=0.54, w=0.69):
    pts = []
    for i in range(501):
        t = tau * i / 500
        u, v = a * cos(t), b * sin(t)
        pts.append(
            (x + u * cos(angle) - v * sin(angle), y + u * sin(angle) + v * cos(angle))
        )
    path(pts, c, w, alpha)


def ticks(x, y, r, n, long, short, period, c=S, alpha=0.85):
    for k in range(n):
        t = tau * k / n
        d = long if k % period == 0 else short
        path(
            [point(x, y, r, t), point(x, y, r - d, t)],
            c,
            0.91 if k % period == 0 else 0.59,
            alpha,
        )


def formula(x, y, tex, size=22, c=W, alpha=1):
    # STIX 數學字形轉向量輪廓，分數線、上下標不依賴檢視器字型。
    p = TextPath((0, 0), "$" + tex + "$", size=size, usetex=False)
    box = p.get_extents()
    ox, oy = x - (box.x0 + box.x1) / 2, y + (box.y0 + box.y1) / 2
    d = []
    for coords, kind in p.iter_segments(curves=True, simplify=False):
        if kind == MplPath.CLOSEPOLY:
            d.append("Z")
            continue
        op = {1: "M", 2: "L", 3: "Q", 4: "C"}[kind]
        d.append(
            op
            + " ".join(f"{ox + u:.3f},{oy - v:.3f}" for u, v in coords.reshape(-1, 2))
        )
    svg.append(
        f'<path stroke="{N}" stroke-width="2.3" stroke-linejoin="round" paint-order="stroke fill" aria-label="{tex}" d="{"".join(d)}" fill="{c}" opacity="{alpha}"/>'
    )


def arrow(p, q, c, w=1.1, a=1, size=8):
    path([p, q], c, w, a)
    angle = math.atan2(q[1] - p[1], q[0] - p[0])
    path([point(*q, size, angle + 2.79), q, point(*q, size, angle - 2.79)], c, w, a)


def dial(x, y, r):
    for j in [0, 4]:
        circle(x, y, r - j, S, 0.7, 0.75 - j * 0.08)
    dot(x, y, 2)
    for t in (0, pi / 2):
        path([point(x, y, 6, t), point(x, y, -6, t)], G, 0.63, 0.8)


# 【弧線排字】取自 01 的等弧長排字法。每字中心對準路徑，依切線方向轉動。
def curvecode(code, pts, size=10, c=W, alpha=0.91):
    lengths = [0.0]
    for p, q in zip(pts, pts[1:]):
        lengths.append(lengths[-1] + math.dist(p, q))
    stride = min(size * 0.615, lengths[-1] / len(code))
    j = 0
    svg.append(
        f'<g font-family="Consolas,monospace" font-size="{size}" fill="{c}" opacity="{alpha}" stroke="{N}" stroke-width="2.4" stroke-linejoin="round" paint-order="stroke fill" aria-label="{escape(code)}">'
    )
    for i, ch in enumerate(code):
        if ch == " ":
            continue
        d = (i + 0.5) * stride
        while j < len(pts) - 2 and lengths[j + 1] < d:
            j += 1
        f = (d - lengths[j]) / max(1e-9, lengths[j + 1] - lengths[j])
        x, y = pts[j]
        dx, dy = pts[j + 1][0] - x, pts[j + 1][1] - y
        deg = math.degrees(math.atan2(dy, dx))
        svg.append(
            f'<text text-anchor="middle" transform="translate({x + dx * f:.3f} {y + dy * f:.3f}) rotate({deg:.3f})">{escape(ch)}</text>'
        )
    end()


def arccode(code, x, y, r, a, b, size=10, c=W, alpha=0.93):
    curvecode(
        code,
        [point(x, y, r, math.radians(a + (b - a) * i / 700)) for i in range(701)],
        size,
        c,
        alpha,
    )


def sky():
    # 金色塵帶由 golden_nebula.glsl 獨立計算。將 NEBULA 改為零即可輸出黑底純向量圖。
    group("golden-nebula", "sky")
    svg.append(f'<rect width="1600" height="900" fill="{N}"/>')
    if NEBULA > 0:
        data = b64encode(golden_sky().read_bytes()).decode("ascii")
        svg.append(
            f'<image width="1600" height="900" opacity="{NEBULA}" preserveAspectRatio="xMidYMid slice" xlink:href="data:image/png;base64,{data}"/>'
        )
    for j in range(470):
        x, y = rng.uniform(5, 1595), rng.uniform(5, 895)
        if math.hypot(x - X, y - Y) > 260:
            dot(x, y, rng.uniform(0.14, 0.56), S, rng.uniform(0.15, 0.56))
    end()


def field():
    # 【跨畫面結構】原始參考圖被邊界裁切的圓弧，以及八大行星的 25 條連接線。
    group("orbital-framework")
    for r, w, a in [
        (704, 0.89, 0.63),
        (687.5, 0.59, 0.49),
        (659, 0.54, 0.32),
        (380, 0.63, 0.55),
        (497.5, 0.6, 0.64),
    ]:
        circle(X, Y, r, S, w, a, dash="1.2 9" if r == 497.5 else "")
    for r in (724, 734, 741):
        arc(X, Y, r, -80, 70, S, 0.62, 0.57)
    for r in (341, 347.5, 355):
        arc(X, Y, r, 194, 303, S, 0.58, 0.6)
    for r in (294, 301, 309, 316):
        arc(X, Y, r, 8, 151, S, 0.53, 0.59)
    for r in (131, 139, 146):
        arc(X, Y, r, -72, 148, S, 0.57, 0.51)
    for i in (0, 1):
        arc(
            *NODES[4],
            367.5 + 7.5 * i,
            126 + 2 * i,
            294 - 2 * i,
            S,
            0.94 - 0.38 * i,
            0.71 - 0.2 * i,
        )
        arc(
            182.5,
            1006.25,
            265 + i * 12.5,
            185,
            355,
            S,
            1.65 - i * 0.97,
            0.84 - i * 0.35,
        )
        arc(1610, 962.5, 226.25 + i * 11, 180, 354, S, 2.1 - i * 1.42, 0.89 - i * 0.4)
    for i, j in ORBITS["ref_edges"]:
        path([NODES[i], NODES[j]], S, 0.73, 0.54 if i != 8 else 0.48)
    for i, (x, y) in enumerate(NODES):
        dot(x, y, 3.85 if i in (1, 2, 3, 4, 6) else 2.05, W, 0.97)
    for x, y in [NODES[i] for i in (1, 5, 8, 9)]:
        for a in (0, pi / 2):
            path([point(x, y, 9, a), point(x, y, -9, a)], W, 0.62, 0.82)
    for h in (101, 115):
        ellipse(X, Y, 375, h, -0.61, S, 0.36, 0.62)
    end()


def satellites():
    # 【相切副圓】不規則的密度差是 01 的構圖重點。交會位置加少量實心圓。
    group("satellites")
    for x, y, r in CENTERS[3:]:
        dial(x, y, r)
    for x, y, r in [
        (*NODES[16], 52.5),
        (*NODES[17], 36.25),
        (X + 211.5, Y - 174, 68.75),
        (X - 140, Y - 249, 40),
        (X - 193.5, Y - 204, 27.5),
        (X + 116.5, Y + 245, 32.5),
        (1291.5, 529.25, 55),
    ]:
        t = math.atan2(y - Y, x - X)
        circle(x, y, r, S, 0.74, 0.72)
        circle(x, y, r - 3.75, S, 0.49, 0.47)
        path([point(X, Y, 277.5, t), (x, y)], S, 0.55, 0.45)
        dot(*point(x, y, r, t + 0.8), 2.3, W)
    for i, angle in [(11, 0.37), (7, -2), (12, -1)]:
        x, y = NODES[i]
        r = {7: 32.5, 11: 42.5, 12: 38.75}[i]
        path([point(x, y, r, angle), point(x, y, r, angle + 2.4)], S, 0.6, 0.52)
    end()
    # 左下為實部投影，右下為虛部投影，形狀來自單位圓的不同傾角。
    for idx, r, c, rotation, layer in [
        (13, 57.5, G, -0.45, "even"),
        (4, 82.5, B, 1.35, "odd"),
    ]:
        group(f"projection-{idx}", layer)
        x, y = NODES[idx]
        circle(x, y, r, S, 0.91, 0.82)
        circle(x, y, r - 5, c, 0.6, 0.49)
        for j in range(3):
            ellipse(
                x,
                y,
                r * 0.87,
                r * (0.26 + 0.09 * j),
                rotation + 0.25 * (j - 1),
                c,
                0.65,
                0.74,
            )
        tilt = 0 if idx == 13 else -pi / 2
        path([point(x, y, r, tilt), point(x, y, -r, tilt)], c, 0.85, 0.8)
        for j in (-1, 1):
            dot(*point(x, y, j * r, tilt), 1.95, c)
        dot(x, y, 2.15, W)
        end()


def main_ring():
    # 主環的正實軸指向右，虛軸向上，單位圓與外側 96 格細刻度分開。
    group("unit-circle")
    for r, w, a in [
        (277.5, 0.74, 0.85),
        (268.75, 1.24, 0.97),
        (260, 0.56, 0.69),
        (R, 1.03, 0.93),
        (225, 0.55, 0.54),
        (157.5, 0.59, 0.53),
        (72.5, 0.7, 0.65),
    ]:
        circle(X, Y, r, W, w, a)
    ticks(X, Y, 267.5, 96, 14, 5, 4, S, 0.89)
    # 兩條伸出主環的指引線，將數值直接接回投影軸。
    path([(152, Y), (X + 283, Y)], G, 0.83, 0.74)
    path([(X, Y - 284), (X, 833)], B, 0.83, 0.74)
    for j, (sym, c) in enumerate([("1", G), ("i", B), ("-1", G), ("-i", B)]):
        p = point(X, Y, R, -j * pi / 2)
        dot(*p, 2.6, c)
        q = point(X, Y, R - 18, -j * pi / 2)
        formula(
            q[0] + (12 if j % 2 else 0), q[1] - (12 if not j % 2 else 0), sym, 16, c
        )
    for j in (-1, 1):
        for k in range(1, 4):
            xx = X + j * R * k / 4
            yy = Y + j * R * k / 4
            path([(xx, Y - 3.7), (xx, Y + 3.7)], G, 0.8, 0.9)
            path([(X - 3.7, yy), (X + 3.7, yy)], B, 0.8, 0.9)
    circle(X, Y, 15, W, 0.75, 0.84)
    dot(X, Y, 3.35, W)
    end()
    # 【轉動弦網】取自 05 太陽主陣的七個不等分端點，內接 01 的五尖內擺線。
    group("unequal-chords", "wheel")
    pts = [
        (X + (x - 583) * 25 / 24, Y + (y - 490) * 25 / 24)
        for x, y in [
            (398, 379),
            (556, 276),
            (734, 335),
            (798, 512),
            (701, 671),
            (535, 696),
            (379, 564),
        ]
    ]
    for i, j in [
        (0, 2),
        (0, 4),
        (0, 5),
        (1, 3),
        (1, 4),
        (1, 6),
        (2, 4),
        (2, 6),
        (3, 5),
        (3, 6),
        (4, 6),
    ]:
        path([pts[i], pts[j]], W, 0.80, 0.72)
    for u, v in pts:
        circle(u, v, 3.65, W, 0.71, 0.98)
    path(
        [point(X, Y, 157.5, tau * (2 * j % 5) / 5 - 0.80) for j in range(5)],
        S,
        0.76,
        0.67,
        close=True,
    )
    path(
        [
            (
                X + 97.5 * cos(t) + 24.375 * cos(4 * t),
                Y + 97.5 * sin(t) - 24.375 * sin(4 * t),
            )
            for t in (i * pi / 540 for i in range(1081))
        ],
        W,
        0.97,
        0.9,
    )
    end()


def algebra():
    # 上方由指數級數、i 的四次循環，推到奇偶兩串係數。圖形所在處就是式子的位置。
    group("exponential-series", "series")
    formula(131, 103, r"e^{i\theta}=\sum_{n=0}^{\infty}\frac{(i\theta)^n}{n!}", 20, W)
    end()
    group("quarter-turns", "powers")
    x, y, r = CENTERS[1]
    dial(x, y, r)
    path([point(x, y, 38, -j * pi / 2) for j in range(4)], S, 0.75, 0.8, close=True)
    for j, v in enumerate(["1", "i", "-1", "-i"]):
        t = -j * pi / 2
        dot(*point(x, y, 38, t), 1.85, W)
        formula(*point(x, y, 61.5, t), v, 14.5, S)
    end()
    group("cosine", "even")
    formula(
        507, 57, r"\cos\theta=1-\frac{\theta^2}{2!}+\frac{\theta^4}{4!}-\cdots", 17.8, G
    )
    end()
    group("sine", "odd")
    formula(
        1022,
        56,
        r"\sin\theta=\theta-\frac{\theta^3}{3!}+\frac{\theta^5}{5!}-\cdots",
        17.8,
        B,
    )
    end()
    group("join-series", "join")
    formula(X, 132, r"e^{i\theta}=\cos\theta+i\sin\theta", 21, W)
    end()


def helix(t):
    # 隨 θ 推進切面，將餘弦和正弦映到斜向橢圓的兩條半軸。
    return (
        1066 + 380 * t / tau + 29 * cos(t) - 18 * sin(t),
        558 - 110 * t / tau - 8.4 * cos(t) - 62 * sin(t),
    )


def unfold():
    group("phase-ribbon", "helix")
    # 01 的點線干涉帶變成螺旋的等相位複本，不另設圖表框架。
    for j in range(-23, 24):
        pts = []
        for i in range(156):
            a = tau * i / 155
            x, y = helix(a + 0.05 * j)
            pts.append((x - 380 * 0.05 * j / tau, y + 2.3 * j))
        path(pts, S, 0.54, 0.19 - 0.004 * abs(j), "0.5 3.2")
    x, y = NODES[10]
    circle(x, y, 77.5, S, 0.81, 0.78)
    circle(x, y, 73, S, 0.5, 0.55)
    for a in (-0.31, -0.24):
        ellipse(x, y, 109, 27, a, S, 0.64, 0.61)
    for j in (0, 0.25, 0.5, 0.75, 1):
        ellipse(1066 + j * 380, 558 - j * 110, 30.2, 64.55, -0.282, S, 0.39, 0.57)
    path([(1066, 558), (1446, 448)], S, 0.59, 0.66, "3 4")
    path([helix(tau * i / 520) for i in range(521)], W, 1.04, 0.92)
    for j in range(5):
        dot(*helix(j * pi / 2), 2.1, G if j % 2 == 0 else B)
    end()


def antipode():
    # 右上九弦星的直徑只走半周，到達負實軸後保留 π 的結論。
    group("half-turn", "half")
    x, y, r = CENTERS[2]
    for rr, c, w, alpha in [
        (r, W, 0.92, 0.88),
        (r - 6, G, 0.69, 0.72),
        (r - 14, S, 0.51, 0.62),
    ]:
        circle(x, y, rr, c, w, alpha)
    ticks(x, y, r - 1, 72, 9, 4, 6, S, 0.75)
    for i in range(9):
        t = tau * i / 9
        path([point(x, y, 112, t), point(x, y, 112, t + pi * 8 / 9)], S, 0.7, 0.48)
    for j in range(3):
        ellipse(x, y, 98, 36, -1.14 + j * 0.92, G, 0.7, 0.78)
    path([(x - 109, y), (x + 109, y)], S, 0.85, 0.93)
    arc(x, y, 109, 0, -180, G, 1.42, 1)
    for a in (0, pi):
        dot(*point(x, y, 109, a), 2.55, G)
    formula(x - 91, y - 12, "-1", 15.5, W)
    formula(x + 91, y - 12, "1", 15.5, W)
    formula(x, y - 92, r"\pi", 16, G)
    end()
    group("evaluate-at-pi", "substitute")
    formula(1444, 343, r"\cos\pi+i\sin\pi=-1", 17.6, S)
    end()
    group("euler-identity", "result")
    formula(X, 46, r"e^{i\pi}+1=0", 33, W)
    end()


def annotations():
    # 01 的弧線排版與 05 的短段水平標記互相穿插，所有程式片段沿著計算對象放置。
    group("orbital-notations")
    arccode("vec2 z = vec2(cos(theta), sin(theta));", X, Y, 312, -173, -122, 10.85)
    arccode("phase = math.tau * u", X, Y, 287, -95, -53, 11)
    arccode("z = exp(1j * theta)", X, Y, 252, 151, 111, 11.1)
    arccode("r = abs(z)", X, Y, 252, 53, 13, 11.1)
    arccode("theta = TAU * fract(time / period);", X, Y, 400, 192, 231, 10.7, S)
    arccode("q = center + R * vec2(z.x, -z.y);", X, Y, 329, 50, 6, 10.6)
    arccode("z = complex(cos(pi), sin(pi))", *NODES[9], 135, 174, 268, 10.3, W)
    arccode("a = min(theta, PI);", *NODES[9], 138, 89, 16, 10.2, G)
    arccode("x = cos(theta)", *NODES[13], 67, 175, 318, 10.4, G)
    arccode("y = sin(theta)", *NODES[4], 95, 164, 265, 10.4, B)
    arccode("vec3 p = vec3(z, theta);", *NODES[10], 86, 228, 355, 10.4, W)
    pts = [
        (90 + i * 0.84, 309 - 83.75 * sin(i * pi / 520) + 17.5 * sin(i * tau / 520))
        for i in range(521)
    ]
    curvecode("term *= (1j * theta) / n", pts, 10.6, S)
    for offset in (9, 14, 21):
        path([(x, y + offset) for x, y in pts], S, 0.52, 0.30)
    pts = [
        (1079 + i * 0.79, 675 + 35 * sin(i * pi / 490) - i * 0.075) for i in range(491)
    ]
    curvecode("axis = vec2(1066., 558.) + vec2(380., -110.) * u;", pts, 10.1, S)
    end()
    # 留出三塊讀值和主等式的空間，避免文字互疊。
    for x, y, w, h in REGIONS:
        reserve(x, y, x + w, y + h)
    reserve(1364, 313, 1532, 360)
    reserve(716, 30, 884, 80)
    text(63, 57, "term = z = 1 + 0j", S, 11.8, "start", 0.96, "series")
    text(123, 145, "z += term", S, 10.5, "middle", 0.95, "series")
    text(326, 220, "1j ** (n % 4)", S, 10.8, "middle", 0.97, "powers")
    text(430, 88, "1j ** (2*k) == (-1) ** k", G, 10.7, "start", 0.94, "even")
    text(924, 87, "1j ** (2*k+1) == 1j * (-1) ** k", B, 10.7, "start", 0.96, "odd")
    text(1156, 48, "t = period / 2", G, 11.6, "start", 0.99, "half")
    text(1156, 77, "theta = pi", G, 11.6, "start", 0.99, "half")
    text(194, 475, "θRe = θ", G, 11.3, "start")
    text(866, 769, "θIm = (θ - π/2) % τ", B, 11.3, "start")
    text(962, 793, "float r = length(z);", S, 10.7, "start")
    text(1220, 820, "x = cos(pi)", S, 11.3, "start", 0.95, "substitute")
    text(1220, 847, "y = sin(pi)", S, 11.3, "start", 0.95, "substitute")
    text(1220, 874, "isclose(exp(1j*pi), -1)", W, 11.3, "start", 0.95, "result")
    flush_labels(OUT)


def poster(t):
    # 獨立預覽一幀。動畫把這一層換成 GLSL 每幀重算的同一組幾何。
    group("instantaneous-state", "poster")
    q = point(X, Y, R, -t)
    u, v = q
    arc(X, Y, R, 0, -math.degrees(t), G, 1.55, 1)
    path([point(X, Y, 260, -t), point(X, Y, 271, -t)], W, 1.2, 1)
    dot(*point(X, Y, 268.75, -t), 2.1, W)
    arc(X, Y, 50, 0, -math.degrees(t), G, 1.1, 1)
    path([(u, Y), q], G, 1.18, 1, "3.5 4")
    path([(X, v), q], B, 1.18, 1, "3.5 4")
    path([(X, Y), (u, Y)], G, 1.68, 1)
    path([(X, Y), (X, v)], B, 1.68, 1)
    arrow((X, Y), q, W, 1.38, 1, 10)
    for pos, col in [((u, Y), G), ((X, v), B), (q, W)]:
        circle(*pos, 6.1, col, 0.84, 0.96)
        beacon(*pos, 2.33, col)
    for idx, r, comp, c in [(13, 57.5, (cos(t), 0), G), (4, 82.5, (0, -sin(t)), B)]:
        x, y = NODES[idx]
        p = point(x, y, r, -t)
        b = (x + r * comp[0], y + r * comp[1])
        path([p, b], c, 0.91, 0.94)
        dot(*p, 2.45, W)
        dot(*b, 2.2, c)
    path([(1066 + 380 * t / tau, 558 - 110 * t / tau), helix(t)], B, 1.04, 0.98)
    beacon(*helix(t), 2.36, W)
    end()
    group("angle-glyph", "angle")
    formula(*point(X, Y, 64, -t / 2), r"\theta", 16.4, G)
    end()
    group("point-glyph", "symbol")
    formula(*point(X, Y, R - 37, -t + 0.16), r"e^{i\theta}", 19, W)
    end()
    group("readout-at-poster-phase", "poster")
    svg.extend(fragments(t))
    end()


def main():
    OUT.mkdir(exist_ok=True)
    svg.clear()
    labels.clear()
    reserved.clear()
    rng.seed(271828)
    svg.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="3840" height="2160" viewBox="0 0 1600 900" data-phase="{POSTER_PHASE}">'
    )
    with rc_context({"mathtext.fontset": "stix", "text.usetex": False}):
        sky()
        field()
        satellites()
        main_ring()
        algebra()
        unfold()
        antipode()
        annotations()
        poster(POSTER_PHASE)
    svg.append("</svg>")
    src = "\n".join(svg)
    (OUT / f"{NAME}.svg").write_text(src, encoding="utf8")
    font = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "consola.ttf"
    for file, width in [(NAME, 3840), ("euler_identity_preview", 1600)]:
        (OUT / f"{file}.png").write_bytes(
            resvg_py.svg_to_bytes(
                svg_string=src,
                width=width,
                height=width * 9 // 16,
                skip_system_fonts=font.exists(),
                font_files=[str(font)] if font.exists() else [],
            )
        )
    print("Static artwork completed.", flush=True)


if __name__ == "__main__":
    main()
