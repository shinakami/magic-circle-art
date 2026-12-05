# 【修改導覽】構圖看圓心／半徑／節點列表；線條看寬度與透明度；顏色看色碼及背景來源。
# 【座標】畫面 y 向下；除另有註明外角度為弧度。註記文字不一定隨參數自動更新。

from pathlib import Path
import math, random, base64, io, shutil, json
import numpy as np
import moderngl
from PIL import Image
import resvg_py
from html import escape

# 【路徑】以本檔所在資料夾定位素材，不依賴目前終端機位置。
ROOT = Path(__file__).resolve().parent
# 【輸出】PNG、SVG 與預覽寫入 outputs；啟動器會先建立目錄。
OUT = ROOT / 'outputs'
# 【解析度】GPU 畫布像素；最終 SVG 的 width/height 另有固定值，改尺寸時要同步。
W, H = 3200, 1800
random.seed(71)
# 【背景著色器】讀取 background.glsl；它負責背景像素，前景法陣仍由 Python 繪製。
shader = (ROOT / 'background.glsl').read_text(encoding='utf-8')
# 【GPU 渲染】建立 OpenGL context；下方全螢幕頂點著色器搭配背景片段著色器。
ctx = moderngl.create_standalone_context()
prog = ctx.program(
    vertex_shader='''#version 330
in vec2 pos;void main(){gl_Position=vec4(pos,0,1);}''',
    fragment_shader=shader,
)
vbo = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype='f4').tobytes())
vao = ctx.simple_vertex_array(prog, vbo, 'pos')
fbo = ctx.simple_framebuffer((W, H), components=3)
fbo.use()
prog['resolution'] = (W, H)
vao.render(moderngl.TRIANGLE_STRIP)
bg = Image.frombytes('RGB', (W, H), fbo.read(components=3)).transpose(
    Image.Transpose.FLIP_TOP_BOTTOM
)
buf = io.BytesIO()
bg.save(buf, format='PNG')
# Keep the successful Adobe non-generative finish; enlarge its GLSL field
# in scene coordinates, together with the matching stellar particle layer.
# 【銀河大小】背景與星盤共同放大 2.20 倍；galaxy_transform 的 918,441 為縮放中心。
scale = 2.20
# 【背景選擇】素材存在時優先用已調色圖；要看 GLSL 修改，將 b64 的來源改為 buf.getvalue()。
adobe_background = ROOT / 'assets/galaxy_adobe_gamma.png'
b64 = base64.b64encode(
    adobe_background.read_bytes() if adobe_background.exists() else buf.getvalue()
).decode()
galaxy_transform = f'translate(918 441) scale({scale}) translate(-918 -441)'
s = [
    '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="3200" height="1800" viewBox="0 0 1600 900">',
    '<title>SIDEREAL — A mathematical atlas of light</title><desc>Python analytic geometry and deterministic particles. Embedded GPU-rendered GLSL nebula finished with Adobe exposure +0.45 and gamma 1.08, enlarged 2.20 times, with stars dispersed to the canvas edges. Cosmic layers are masked around the magic seal and source code for legibility; all geometric and text layers remain editable. Seed 71.</desc>',
    '<defs><radialGradient id="planet"><stop stop-color="#c4d7db" stop-opacity=".14"/><stop offset=".72" stop-color="#718d9b" stop-opacity=".035"/><stop offset="1" stop-color="#9dbac4" stop-opacity=".16"/></radialGradient></defs>',
    '<rect width="1600" height="900" fill="#050b0e"/><g id="protected-cosmic-layers" mask="url(#cosmic-protection)">',
    f'<image id="GLSL-nebula" width="1600" height="900" transform="{galaxy_transform}" href="data:image/png;base64,{b64}"/>',
]
text_masks = []


# 【圓環與星點】r 控制大小，op 控制透明度，sw=0 可只顯示 fill 填色。
def circle(x, y, r, op=0.6, sw=0.6, fill='none', color='#c8d7d7'):
    s.append(
        f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r:.3f}" stroke="{color}" stroke-width="{sw}" opacity="{op:.3f}" fill="{fill}"/>'
    )


# 【連線】連接兩端點；線寬與透明度控制強弱，明確傳入的顏色會覆寫預設色。
def line(x, y, u, v, op=0.4, sw=0.55):
    s.append(
        f'<path d="M{x:.3f},{y:.3f} L{u:.3f},{v:.3f}" fill="none" stroke="#c6d9dd" stroke-width="{sw}" opacity="{op:.3f}"/>'
    )


# 【折線繪圖】pts 是座標序列；線寬 w/sw、透明度 a/op 與色碼 c/col 決定外觀。
def path(pts, op=0.5, sw=0.65, close=False):
    d = 'M' + ' L'.join(f'{x:.3f},{y:.3f}' for x, y in pts) + (' Z' if close else '')
    s.append(
        f'<path d="{d}" fill="none" stroke="#bcd1d6" stroke-width="{sw}" opacity="{op:.3f}"/>'
    )


# 【文字標記】size 是字級，透明度與色碼決定可讀性；文字字串不會自動跟隨參數更新。
def text(x, y, st, size=8, op=0.65, spacing=1.5):
    s.append(
        f'<text x="{x}" y="{y}" fill="#c9d8da" opacity="{op}" font-family="Consolas,monospace" font-size="{size}" letter-spacing="{spacing}">{escape(st)}</text>'
    )
    if size >= 11:
        text_masks.append(
            f'<text x="{x}" y="{y}" fill="black" stroke="black" stroke-width="7" font-family="Consolas,monospace" font-size="{size}" letter-spacing="{spacing}">{escape(st)}</text>'
        )


# 【極座標】以圓心、半徑與弧度角計算位置；畫面 y 軸向下。
def polar(cx, cy, r, t):
    return cx + r * math.cos(t), cy + r * math.sin(t)


# 【圓弧】半徑與起迄角決定弧段；以多個短直線近似曲線。
def arc(cx, cy, r, start, end, op=0.4, sw=0.6):
    path([polar(cx, cy, r, t) for t in np.linspace(start, end, 240)], op, sw)


def star(x, y, r, op=0.8):
    circle(x, y, r * 0.22, op, 0, '#e0ece9')
    line(x - r, y, x + r, y, op, 0.55)
    line(x, y - r, x, y + r, op, 0.55)


# 【圖層開始】starfield；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="starfield">')
# 【稀疏底層星場】候選星點數；exp(-x/1300) 讓右方密度下降。
for i in range(1700):
    x = random.uniform(35, 1565)
    y = random.uniform(30, 870)
    if random.random() > 0.95 * math.exp(-x / 1300):
        continue
    circle(x, y, random.uniform(0.22, 0.7), random.uniform(0.12, 0.55), 0, '#c7d8dc')
for x, y, r in [
    (760, 169, 5),
    (1130, 663, 4),
    (1401, 231, 5),
    (1282, 108, 3),
    (1520, 568, 3),
    (657, 758, 4),
    (86, 388, 4),
]:
    star(x, y, r)
# 【圖層開始】galactic-stellar-disc；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append(f'</g><g id="galactic-stellar-disc" transform="{galaxy_transform}">')
# 【銀河旋臂粒子】候選數、gamma 分布與對數相位控制星盤密度；918,441 是中心。
for i in range(20000):
    r = random.gammavariate(1.5, 119)
    if r > 590:
        continue
    t = (
        4.0 * math.log(r / 140 + 0.15)
        + random.choice([0, math.pi])
        + random.gauss(0, 0.30 + 0.35 * r / 450)
    )
    x = r * math.cos(t)
    y = r * 0.46 * math.sin(t)
    x, y = 918 + x * math.cos(-0.38) - y * math.sin(-0.38), 441 + x * math.sin(
        -0.38
    ) + y * math.cos(-0.38)
    rad = random.uniform(0.15, 0.59)
    op = random.uniform(0.12, 0.65) * (1 - r / 750)
    circle(x, y, rad, op, 0, random.choice(['#d3dedc', '#91b0c5', '#b0c8cc']))
# A separate seeded population spreads stars beyond the disc without
# changing the orbital nodes or their established layout.
halo_rng = random.Random(417)
# 【星盤外暈】較寬的粒子分布，增加銀河向外擴散的層次。
for i in range(2900):
    r = halo_rng.gammavariate(2.0, 145)
    if r > 680:
        continue
    t = halo_rng.uniform(0, math.tau)
    x = r * math.cos(t)
    y = r * 0.64 * math.sin(t)
    x, y = 918 + x * math.cos(-0.38) - y * math.sin(-0.38), 441 + x * math.sin(
        -0.38
    ) + y * math.cos(-0.38)
    circle(
        x,
        y,
        halo_rng.uniform(0.13, 0.40),
        halo_rng.uniform(0.08, 0.30) * (1 - r / 850),
        0,
        '#b6ccd4',
    )
# An independent broad population reaches all four edges. Convert canvas
# coordinates back to the scaled galaxy group's local coordinate system.
# 【四周星點】將畫布座標反算回放大群組，讓星點延伸至四邊。
for i in range(4500):
    sx, sy = halo_rng.uniform(12, 1588), halo_rng.uniform(14, 886)
    x, y = 918 + (sx - 918) / scale, 441 + (sy - 441) / scale
    circle(
        x, y, halo_rng.uniform(0.12, 0.34), halo_rng.uniform(0.13, 0.48), 0, '#b6ccd4'
    )
# 【圖層開始】orbital-fields；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('</g></g><g id="orbital-fields">')
# 【主法陣】位置偏左；移動時同步修改結尾 seal-clearance 遮罩的固定圓心。
cx, cy = 385, 455
for r in [350, 356, 480, 650, 857, 1080]:
    arc(cx, cy, r, -2.7, 2.7, 0.22 if r > 500 else 0.35, 0.5)
for r in [320, 430, 565, 745]:
    for t in np.linspace(0, 2 * math.pi, int(r * 0.60)):
        x, y = polar(cx, cy, r, t)
        circle(x, y, 0.48, 0.34, 0, '#c3d5db')
# 【周圍法陣】每筆為 (x,y,半徑)；改位置與大小後，連線端點會依半徑縮短。
nodes = [
    (120, 192, 32),
    (175, 733, 43),
    (675, 194, 23),
    (726, 689, 34),
    (1102, 204, 44),
    (1305, 633, 61),
    (1464, 352, 29),
]
# P(t + 2*pi) == P(t); each interval is a straight interpolation.
order = sorted(
    range(len(nodes)), key=lambda i: math.atan2(nodes[i][1] - 440, nodes[i][0] - 800)
)
# A two-node phase advance makes a woven seven-node circuit, not a perimeter.
# 【週期連線步長】2 讓連線交錯；步長與節點數互質才能遍歷所有節點。
order = [order[(2 * k) % len(nodes)] for k in range(len(nodes))]
ring = np.array([nodes[i][:2] for i in order], dtype=float)
N = len(ring)


# 【週期函數】t 每增加 2π 回到原位置；相鄰節點間線性插值，沒有曲線連接。
def periodic_position(t):
    u = (t % math.tau) * N / math.tau
    i = int(math.floor(u))
    f = u - i
    return (1 - f) * ring[i] + f * ring[(i + 1) % N]


assert np.allclose(periodic_position(0.73), periodic_position(0.73 + math.tau))
# 【圖層開始】periodic-straight-links；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="periodic-straight-links">')
for h in range(N):
    i, j = order[h], order[(h + 1) % N]
    a = np.array(nodes[i][:2], dtype=float)
    b = np.array(nodes[j][:2], dtype=float)
    unit = (b - a) / np.linalg.norm(b - a)
    start = a + unit * nodes[i][2]
    end = b - unit * nodes[j][2]
    # Sample the periodic polygon only at its vertices: no curved segments.
    assert np.allclose(periodic_position(h * math.tau / N), a)
    # Long crossing chords are quieter; short chords carry more weight.
    opacity = 0.33 if np.linalg.norm(b - a) > 800 else 0.51
    line(*start, *end, opacity, 0.65)
s.append('</g>')
# Asymmetric triangulation, matching the reference's small intermediary nodes.
# A phase-driven sequence of anchors adds dense detail near the left-hand seal.
# 【非對稱細節節點】補充主法陣周圍的小交點；anchor_edges 指定彼此連線。
anchors = [
    (80, 310),
    (270, 790),
    (1010, 108),
    (1480, 160),
    (590, 280),
    (635, 361),
    (555, 647),
    (266, 280),
    (210, 585),
]
anchor_edges = [
    (0, 7),
    (7, 4),
    (4, 8),
    (8, 6),
    (6, 5),
    (5, 7),
    (0, 1),
    (1, 6),
    (2, 7),
    (2, 5),
    (3, 5),
    (3, 2),
    (3, 6),
]
# 【圖層開始】reference-constellation-web；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="reference-constellation-web">')
for i, j in anchor_edges:
    a, b = anchors[i], anchors[j]
    line(*a, *b, 0.34 if i < 4 or j < 4 else 0.49, 0.55)
for ai, ni in [
    (0, 0),
    (0, 1),
    (1, 1),
    (1, 3),
    (2, 0),
    (2, 4),
    (3, 6),
    (3, 5),
    (4, 2),
    (5, 4),
    (6, 3),
    (7, 0),
    (8, 1),
]:
    line(*anchors[ai], *nodes[ni][:2], 0.40, 0.6)
for i, (x, y) in enumerate(anchors):
    circle(x, y, 2.5 if i < 4 else 2, 0.90, 0, '#dbe5e3')
    if i in [4, 5, 6]:
        circle(x, y, [24, 17, 20][i - 4], 0.48, 0.55)
        circle(x, y, [28, 20, 24][i - 4], 0.28, 0.45)
s.append('</g>')
for x, y, r in nodes:
    circle(x, y, r, 0.65, 0.65, 'url(#planet)')
    circle(x, y, r - 4, 0.29, 0.4)
    circle(x, y, 2, 0.8, 0, '#d4e1df')
    t = random.random() * 6.28
    u, v = polar(x, y, r, t)
    circle(u, v, 1.8, 0.85, 0, '#dce7e4')
    if r > 35:
        pts = []
        for t in np.linspace(0, 2 * math.pi, 250):
            u, v = r * 1.55 * math.cos(t), r * 0.35 * math.sin(t)
            pts.append((x + u * 0.88 - v * 0.48, y - u * 0.48 - v * 0.88))
        path(pts, 0.45, 0.5, True)
# 【圖層開始】mathematical-seal；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('</g><g id="mathematical-seal">')
# 【主陣同心環】各筆依序為半徑、透明度、線寬；加減項目可改環數。
for r, op, sw in [
    (279, 0.8, 0.85),
    (273, 0.6, 0.5),
    (265, 0.8, 0.8),
    (250, 0.3, 0.5),
    (238, 0.6, 0.6),
    (233, 0.3, 0.5),
    (192, 0.4, 0.5),
    (135, 0.35, 0.55),
    (69, 0.6, 0.65),
    (13, 0.7, 0.7),
]:
    circle(cx, cy, r, op, sw)
for i in range(180):
    t = i * math.tau / 180
    u, v = polar(cx, cy, 266, t)
    x, y = polar(cx, cy, 273 if i % 5 else 279, t)
    line(u, v, x, y, 0.70 if i % 5 == 0 else 0.45, 0.6)
for k in range(3):
    arc(cx, cy, 289 + k * 5, 0.14, 2.5, 0.45, 0.5)
    arc(cx, cy, 289 + k * 5, 3.0, 5.65, 0.45, 0.5)
# 【交錯星形】頂點數、跨點步長、半徑、旋轉共同決定尖角結構。
for n, step, r, rot in [
    (7, 3, 226, -math.pi / 2),
    (7, 2, 226, -math.pi / 2),
    (3, 1, 192, -math.pi / 2),
    (3, 1, 192, math.pi / 2),
]:
    pts = [polar(cx, cy, r, rot + math.tau * (i * step % n) / n) for i in range(n)]
    path(pts, 0.61 if n == 7 and step == 3 else 0.33, 0.7, True)
for i in range(7):
    x, y = polar(cx, cy, 226, -math.pi / 2 + i * math.tau / 7)
    circle(x, y, 3.4, 0.8, 0.55)
    circle(x, y, 1, 0.8, 0, '#d7e3e1')
# 【內層六角星】133/69 是交替外／內半徑；內半徑越小，尖角越深。
for phase in [0, math.pi / 6]:
    # Twelve alternating vertices form a six-point star with straight edges.
    pts = [
        polar(cx, cy, 133 if i % 2 == 0 else 69, -math.pi / 2 + phase + i * math.pi / 6)
        for i in range(12)
    ]
    path(pts, 0.8 if phase == 0 else 0.3, 0.75, True)
for i in range(12):
    t = i * math.tau / 12
    x, y = polar(cx, cy, 306, t)
    s.append(f'<g transform="translate({x:.2f} {y:.2f}) rotate({i*30+90})">')
    text(-7, 0, f'{i+1:02d}', 7, 0.6, 1)
    s.append('</g>')
star(cx, cy, 22, 0.9)
for j, (r, label) in enumerate(
    [
        (
            255,
            'z = r * exp(i theta)   /   ORBITAL HARMONICS   /   r = a(1 - e²)/(1 + e cos theta)',
        )
    ]
):
    s.append(
        f'<defs><path id="inscription{j}" d="M {cx-r},{cy} a {r},{r} 0 1,1 {2*r},0 a {r},{r} 0 1,1 {-2*r},0"/></defs><text font-family="Consolas,monospace" font-size="7.2" fill="#d0dfdf" opacity=".65" letter-spacing="1.3"><textPath href="#inscription{j}" startOffset="7%">{label}</textPath></text>'
    )
# 【圖層開始】annotations；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('</g><g id="annotations">')
line(48, 58, 1552, 58, 0.22)
text(49, 43, 'S I D E R E A L', 15, 0.90, 2)
text(1230, 43, 'ATLAS OF CELESTIAL MECHANICS', 8, 0.55, 1)
text(50, 837, '07 / THE SIDEREAL ENGINE', 10, 0.85, 1.6)
text(50, 858, 'ANALYTIC GEOMETRY   /   STELLAR DUST   /   SPIRAL DYNAMICS', 7, 0.45, 1)
text(1190, 837, 'r = a exp(b theta)', 9, 0.65, 1)
text(1190, 856, 'A MATHEMATICAL ATLAS OF LIGHT', 7, 0.45, 1)
line(48, 815, 1552, 815, 0.22)
line(1005, 465, 1140, 518, 0.35)
line(1140, 518, 1238, 518, 0.35)
text(1144, 509, '01 / GALACTIC NUCLEUS', 7, 0.65, 0.8)
text(1318, 718, 'OUTER ORBIT', 7, 0.45, 1.5)
# 【圖層開始】source-code-annotations；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('</g><g id="source-code-annotations">')


# 【程式碼軌道】pts 決定文字走向；size 與 offset 控制字級及沿路徑位置，同時建立留白遮罩。
def code_on_path(name, pts, label, size=14, offset='50%'):
    d = 'M' + ' L'.join(f'{x:.3f},{y:.3f}' for x, y in pts)
    s.append(f'<defs><path id="code-{name}" d="{d}"/></defs>')
    s.append(
        f'<text fill="#d7e6e5" font-family="Consolas,monospace" font-size="{size}" letter-spacing=".15" stroke="#071013" stroke-width="3.2" stroke-linejoin="round" paint-order="stroke fill"><textPath href="#code-{name}" startOffset="{offset}" text-anchor="middle">{escape(label)}</textPath></text>'
    )
    text_masks.append(
        f'<text fill="black" font-family="Consolas,monospace" font-size="{size}" letter-spacing=".15" stroke="black" stroke-width="8" stroke-linejoin="round"><textPath href="#code-{name}" startOffset="{offset}" text-anchor="middle">{escape(label)}</textPath></text>'
    )


# 【主陣文字】以主圓心配置圓弧標記，r 決定與外環的間距。
def seal_code(name, r, a, b, label):
    code_on_path(name, [polar(cx, cy, r, t) for t in np.linspace(a, b, 260)], label, 14)


# Two concentric code arcs follow the seal itself, outside its tick marks.
seal_code(
    'star-radius',
    326,
    math.pi * 1.08,
    math.pi * 1.92,
    '01 / STAR   r = 133 if i % 2 == 0 else 69',
)
seal_code(
    'star-angle',
    347,
    math.pi * 1.08,
    math.pi * 1.92,
    'theta = -pi/2 + phase + i*pi/6;  p = polar(cx,cy,r,theta)',
)
seal_code(
    'star-polar',
    325,
    math.pi * 0.90,
    math.pi * 0.10,
    'polar(cx,cy,r,t): return cx+r*cos(t), cy+r*sin(t)',
)


# Code sits just above the same straight connections it constructs.
def link_code(name, i, j, label):
    a = np.array(nodes[i][:2], float)
    b = np.array(nodes[j][:2], float)
    if a[0] > b[0]:
        a, b = b, a
    d = b - a
    normal = np.array([d[1], -d[0]]) / np.linalg.norm(d)
    code_on_path(name, [a + normal * 12, b + normal * 12], label, 14)


code_on_path(
    'period',
    [nodes[0][:2], anchors[2]],
    '02 / PHASE   order[k] = angular[(2*k)%N]',
    14,
    '75%',
)
code_on_path(
    'interpolate',
    [nodes[2][:2], nodes[6][:2]],
    'u = (t % tau)*N/tau;  i = floor(u)',
    14,
    '65%',
)
text(1150, 82, '02 / PHASE-LINKED CONSTELLATION', 11, 0.85, 0.8)
text(1150, 104, 'P(t + 2*pi) == P(t)', 14, 0.9, 0.1)


# Elliptical text rails surround the expanded, tilted galactic disc.
# 【銀河文字】以 rx/ry 設橢圓長短軸；此函式中心 980,445 與旋轉 -.28 需獨立調整。
def galaxy_code(name, rx, ry, start, end, label):
    pts = []
    for t in np.linspace(start, end, 300):
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append(
            (
                980 + x * math.cos(-0.28) - y * math.sin(-0.28),
                445 + x * math.sin(-0.28) + y * math.cos(-0.28),
            )
        )
    code_on_path(name, pts, label, 14)


galaxy_code(
    'galaxy-phase',
    475,
    168,
    math.pi * 1.10,
    math.pi * 1.90,
    '03 / GLSL   float phase = t*2. - 8.*log(r+.055) + n*2.7;',
)
galaxy_code(
    'galaxy-arm',
    475,
    290,
    math.pi * 0.88,
    math.pi * 0.12,
    'float arm = pow(.5 + .5*cos(phase), 5.);   // SPIRAL ARMS',
)
text(1170, 785, '04 / DENSITY: 0.95 * exp(-x/1300)', 13, 0.85, 0.05)
s.append(
    '</g><defs><radialGradient id="seal-clearance" gradientUnits="userSpaceOnUse" cx="385" cy="455" r="380"><stop offset="0" stop-color="black"/><stop offset=".81" stop-color="black"/><stop offset=".90" stop-color="#4c4c4c"/><stop offset="1" stop-color="white"/></radialGradient><mask id="cosmic-protection" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="900"><rect width="1600" height="900" fill="white"/><circle cx="385" cy="455" r="380" fill="url(#seal-clearance)"/>'
)
# 【防遮擋】把文字保護區加入宇宙背景遮罩，避免星點壓過程式碼。
s.extend(text_masks)
s.append('</mask></defs></svg>')
# 【輸出組合】將前面建立的 SVG 元素串接，再用 resvg_py 轉為 PNG。
svg = ''.join(s)
(OUT / 'Sidereal_Atlas.svg').write_text(svg, encoding='utf-8')
# 【點陣輸出】從同一份 SVG 渲染 PNG，確保幾何與文字對應。
png = resvg_py.svg_to_bytes(svg_string=svg)
(OUT / 'Sidereal_Atlas.png').write_bytes(png)
Image.open(io.BytesIO(png)).resize((1600, 900), Image.Resampling.LANCZOS).save(
    OUT / 'preview.png'
)
print('Rendered Sidereal Atlas to local outputs')
