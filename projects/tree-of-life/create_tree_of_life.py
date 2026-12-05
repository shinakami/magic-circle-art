# 【修改導覽】構圖看圓心／半徑／節點列表；線條看寬度與透明度；顏色看色碼及背景來源。
# 【座標】畫面 y 向下；除另有註明外角度為弧度。註記文字不一定隨參數自動更新。

from pathlib import Path
import math, io, base64, shutil, sys, random, json
from html import escape
import numpy as np
import moderngl, resvg_py
from PIL import Image

# 【路徑】以本檔所在資料夾定位素材，不依賴目前終端機位置。
ROOT = Path(__file__).resolve().parent
# 【輸出】PNG、SVG 與預覽寫入 outputs；啟動器會先建立目錄。
OUT = ROOT / 'outputs'
# 【解析度】GPU 畫布像素；最終 SVG 的 width/height 另有固定值，改尺寸時要同步。
W, H = 3200, 1800
# 【背景著色器】讀取 background.glsl；它負責背景像素，前景法陣仍由 Python 繪製。
shader = (ROOT / 'background.glsl').read_text(encoding='utf-8')
# 【GPU 渲染】建立 OpenGL context；下方全螢幕頂點著色器搭配背景片段著色器。
ctx = moderngl.create_standalone_context()
p = ctx.program(
    vertex_shader='#version 330\nin vec2 pos;void main(){gl_Position=vec4(pos,0,1);}',
    fragment_shader=shader,
)
v = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype='f4').tobytes())
f = ctx.simple_framebuffer((W, H), components=3)
f.use()
p['resolution'] = (W, H)
ctx.simple_vertex_array(p, v, 'pos').render(moderngl.TRIANGLE_STRIP)
im = Image.frombytes('RGB', (W, H), f.read(components=3)).transpose(
    Image.Transpose.FLIP_TOP_BOTTOM
)
im.save(OUT / 'tree_background_original.png')
if '--background-only' in sys.argv:
    sys.exit(0)
# 【最終背景】預設使用 Adobe 素材；若要套用 GLSL，改讀 OUT / tree_background_original.png。
background = (ROOT / 'assets/tree_background_adobe.png').read_bytes()
T = math.tau
# 【主陣中心】周邊圓環以此為基準；life_nodes 使用絕對座標，需另行同步移動。
cx, cy = 800, 450
rng = random.Random(137)
s = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="3200" height="1800" viewBox="0 0 1600 900">',
    '<title>Tree of Life — central celestial seal</title><desc>Non-generative Python graph geometry: seventeen interconnected seals on three pillars form the Tree of Life; layered primary and secondary connecting paths. Seeded stellar graph and satellite seals. Centered main seal with a large straight-edged pentagram. Adobe-finished GLSL background. Only mathematical code is visible.</desc>',
    f'<image width="1600" height="900" href="data:image/png;base64,{base64.b64encode(background).decode()}"/>',
    '<defs><radialGradient id="node-glow"><stop stop-color="#fff2cb" stop-opacity=".8"/><stop offset=".15" stop-color="#c5b789" stop-opacity=".3"/><stop offset="1" stop-color="#b1c4bd" stop-opacity="0"/></radialGradient></defs>',
]
# 【主線色】十六進位 RGB 色碼；個別呼叫指定顏色時會覆寫此預設。
ink = '#e0ebe7'
# 【強調色】五芒星、重點分支與節點細節的暖金色。
gold = '#e2cf9f'


# 【折線繪圖】pts 是座標序列；線寬 w/sw、透明度 a/op 與色碼 c/col 決定外觀。
def path(pts, op=0.5, sw=0.7, col=ink, close=False):
    op = min(0.98, op * 1.48)
    sw *= 1.22
    d = 'M' + ' L'.join(f'{x:.2f},{y:.2f}' for x, y in pts) + (' Z' if close else '')
    s.append(
        f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" opacity="{op:.3f}"/>'
    )


# 【連線】連接兩端點；線寬與透明度控制強弱，明確傳入的顏色會覆寫預設色。
def line(a, b, op=0.4, sw=0.7, col=ink):
    path([a, b], op, sw, col)


# 【圓形法陣】x,y 是圓心，r 是半徑，sw/w 是描邊寬度；fill 控制內部填色。
def circ(x, y, r, op=0.5, sw=0.7, col=ink, fill='none'):
    if sw > 0:
        op = min(0.98, op * 1.48)
        sw *= 1.22
    s.append(
        f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" stroke="{col}" stroke-width="{sw}" opacity="{op:.3f}" fill="{fill}"/>'
    )


# 【極座標】以圓心、半徑與弧度角計算位置；畫面 y 軸向下。
def polar(x, y, r, t):
    return x + r * math.cos(t), y + r * math.sin(t)


# 【圓弧】半徑與起迄角決定弧段；以多個短直線近似曲線。
def arc(x, y, r, start, end, op=0.4, sw=0.6, col=ink):
    path([polar(x, y, r, t) for t in np.linspace(start, end, 250)], op, sw, col)


# 【沿路徑程式碼】pts 決定文字軌道，size 決定字級；深色描邊讓背景不干擾閱讀。
def code(name, pts, st, size=13, op=0.8):
    d = 'M' + ' L'.join(f'{x:.2f},{y:.2f}' for x, y in pts)
    s.append(
        f'<defs><path id="code-{name}" d="{d}"/></defs><text font-family="Consolas,monospace" font-size="{size}" fill="#c4d1c9" opacity="{op}" stroke="#080e11" stroke-width="3" paint-order="stroke fill"><textPath href="#code-{name}" startOffset="50%" text-anchor="middle">{escape(st)}</textPath></text>'
    )


# Scatter is explicitly excluded from the central disk and code rails.
stars = []
# 【圖層開始】stellar-field；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="stellar-field">')
# 【星場】中央 294 半徑內排除星點，讓生命樹結構保持清楚。
for i in range(1700):
    x, y = rng.uniform(20, 1580), rng.uniform(18, 882)
    if math.hypot(x - cx, y - cy) < 294:
        continue
    stars.append((x, y))
    circ(x, y, rng.uniform(0.22, 0.65), rng.uniform(0.12, 0.45), 0, fill=ink)
# 【圖層開始】wide-orbital-field；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('</g><g id="wide-orbital-field">')
for r in [370, 480, 488, 640, 765]:
    circ(cx, cy, r, 0.50 * math.exp(-r / 780), 0.65)
for x, y, r in [(115, 1080, 355), (1560, 655, 350), (1450, -70, 210), (-80, 90, 270)]:
    circ(x, y, r, 0.38, 0.8)
    circ(x, y, r - 8, 0.22, 0.45)
for r in [420, 575, 710]:
    for t in np.linspace(0, T, int(r * 0.45)):
        x, y = polar(cx, cy, r, t)
        circ(x, y, 0.5, 0.26, 0, fill=ink)
s.append('</g>')

# 【周圍衛星法陣】每筆 (x,y,r) 決定位置及大小；索引也用於接入主法陣。
sat = [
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
positions = np.array([(x, y) for x, y, r in sat])
degree = [0] * len(sat)
edges = []
pairs = [(i, j) for i in range(len(sat)) for j in range(i + 1, len(sat))]
rng.shuffle(pairs)
# 【隨機法陣連網】620 限制距離、3 限制度數、exp(-d/520) 控制遠端連接機率。
for i, j in pairs:
    d = float(np.linalg.norm(positions[i] - positions[j]))
    if d < 620 and max(degree[i], degree[j]) < 3 and rng.random() < math.exp(-d / 520):
        mid = (positions[i] + positions[j]) / 2
        if np.linalg.norm(mid - [cx, cy]) < 285:
            continue
        edges.append((i, j))
        degree[i] += 1
        degree[j] += 1
# 【補連孤立節點】未接線的法陣連至最近鄰；此步可能突破先前的度數門檻。
for i in range(len(sat)):
    if degree[i] == 0:
        j = min(
            (j for j in range(len(sat)) if j != i),
            key=lambda j: np.linalg.norm(positions[i] - positions[j]),
        )
        edges.append((i, j))
        degree[i] += 1
        degree[j] += 1
# 【圖層開始】satellite-network；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="satellite-network">')
for i, j in edges:
    line(positions[i], positions[j], 0.40, 0.65)
# 【接入主陣】四條連線終止於主圓周，避免穿越生命樹中心。
# Four chords terminate at the central perimeter, keeping the tree clear.
for i in [1, 3, 5, 7]:
    x, y, r = sat[i]
    theta = math.atan2(y - cy, x - cx)
    end = polar(cx, cy, 270, theta)
    line((x, y), end, 0.55, 0.75)
    circ(*end, 2.2, 0.85, 0, fill=gold)
for i, (x, y, r) in enumerate(sat):
    circ(x, y, r, 0.64, 0.7)
    circ(x, y, r - 5, 0.32, 0.5)
    if i in [2, 9]:
        for k in range(36):
            t = k * T / 36
            line(
                polar(x, y, r - 4, t), polar(x, y, r if k % 3 else r + 3, t), 0.45, 0.5
            )
        circ(x, y, r * 0.60, 0.35, 0.5)
        n = 5 if i % 2 else 6
        path(
            [polar(x, y, r * 0.72, T * ((k * 2) % n) / n) for k in range(n)],
            0.45,
            0.6,
            close=True,
        )
    else:
        arc(x + r * 0.15, y, r * 0.8, -1.2, 2.9, 0.28, 0.5)
    if i == 2:
        # Large secondary seal: nested angular stars, with quieter surrounding nodes.
        for rr, step in [(r * 0.88, 2), (r * 0.70, 3)]:
            path(
                [
                    polar(x, y, rr, -math.pi / 2 + T * ((k * step) % 7) / 7)
                    for k in range(7)
                ],
                0.48,
                0.6,
                close=True,
            )
        circ(x, y, r * 0.38, 0.40, 0.55)
    if i in [9, 11, 12]:
        circ(x + r * 0.10, y + r * 0.06, r * 0.90, 0.34, 0.5)
        arc(x, y, r + 5, -2.8, 0.9, 0.28, 0.45)
    circ(x, y, 2, 0.8, 0, fill=ink)
s.append('</g>')

# Select a small subset of the random field to form additional constellations.
chosen = []
# 【額外星座】從背景星點選稀疏子集；110 為彼此最小間距，最多取 18 點。
for a in rng.sample(stars, 160):
    if all(math.dist(a, b) > 110 for b in chosen) and all(
        math.dist(a, (x, y)) > r + 18 for x, y, r in sat
    ):
        chosen.append(a)
    if len(chosen) == 18:
        break
for i, a in enumerate(chosen):
    circ(*a, 1.55, 0.85, 0, fill=ink)
    near = sorted(range(len(sat)), key=lambda j: math.dist(a, sat[j][:2]))
    if i % 3 == 0 and math.dist(a, sat[near[0]][:2]) < 340:
        line(a, sat[near[0]][:2], 0.29, 0.55)
for i in range(0, len(chosen) - 1, 2):
    a = chosen[i]
    others = [b for b in chosen[i + 1 :] if math.dist(a, b) < 250]
    if others:
        line(a, rng.choice(others), 0.30, 0.55)

# 【圖層開始】central-life-seal；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="central-life-seal">')
for r, op, sw in [
    (270, 0.80, 1),
    (264, 0.45, 0.65),
    (253, 0.68, 0.8),
    (242, 0.3, 0.6),
    (226, 0.55, 0.7),
    (221, 0.27, 0.5),
]:
    circ(cx, cy, r, op, sw)
for r in [281, 286]:
    for a, b in [(-2.8, -1.0), (-0.82, 0.9), (1.07, 2.6)]:
        arc(cx, cy, r, a, b, 0.37, 0.6)
for i in range(180):
    t = T * i / 180
    line(
        polar(cx, cy, 254, t),
        polar(cx, cy, 263 if i % 5 == 0 else 258, t),
        0.70 if i % 5 == 0 else 0.38,
        0.65,
    )
# 【主五芒星底架】置於生命樹後方，金色直線尖角統整中央主體。
# A straight-edged pentagram anchors the main seal, behind the life-tree graph.
# 【圖層開始】primary-pentagram；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="primary-pentagram">')
# 【主五芒星】兩層半徑／透明度／線寬；頂點跨兩格，維持尖角直線。
for radius, opacity, width in [(237, 0.76, 1.15), (230, 0.30, 0.55)]:
    vertices = [
        polar(cx, cy, radius, -math.pi / 2 + T * ((k * 2) % 5) / 5) for k in range(5)
    ]
    path(vertices, opacity, width, gold, True)
for k in range(5):
    t = -math.pi / 2 + T * k / 5
    tip = polar(cx, cy, 237, t)
    line(tip, polar(cx, cy, 253, t), 0.66, 0.8, gold)
    circ(*tip, 2, 0.9, 0, fill=gold)
s.append('</g>')
# The main ten seals retain three pillars; seven smaller seals form a secondary graph.
# 【生命樹節點】17 個 (x,y,r)；前十個為三柱主架構，後七個為小型支陣。
life_nodes = [
    (800, 260, 30),
    (690, 325, 29),
    (910, 325, 29),
    (690, 430, 28),
    (910, 430, 28),
    (800, 485, 35),
    (690, 540, 27),
    (910, 540, 27),
    (800, 595, 26),
    (800, 660, 25),
    (800, 375, 18),
    (625, 350, 17),
    (975, 350, 17),
    (615, 450, 19),
    (985, 450, 19),
    (640, 550, 16),
    (960, 550, 16),
]
# 【主要樹枝】零起算索引對指定兩個法陣間的連線。
life_edges = [
    (0, 1),
    (0, 2),
    (0, 5),
    (1, 2),
    (1, 3),
    (1, 5),
    (2, 4),
    (2, 5),
    (3, 4),
    (3, 5),
    (3, 6),
    (4, 5),
    (4, 7),
    (5, 6),
    (5, 7),
    (5, 8),
    (6, 7),
    (6, 8),
    (6, 9),
    (7, 8),
    (7, 9),
    (8, 9),
]
# 【次要樹枝】增加結構層次，繪製時使用較細、較淡的線。
secondary_edges = [
    (0, 10),
    (1, 10),
    (2, 10),
    (10, 3),
    (10, 4),
    (10, 5),
    (1, 11),
    (11, 3),
    (11, 13),
    (13, 3),
    (13, 6),
    (13, 15),
    (15, 6),
    (15, 9),
    (2, 12),
    (12, 4),
    (12, 14),
    (14, 4),
    (14, 7),
    (14, 16),
    (16, 7),
    (16, 9),
]
life_edges += secondary_edges
# 【圖層開始】life-tree-graph；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="life-tree-graph">')
# 【樹形外骨架】淡金折線包圍次級節點，建立整體生命樹輪廓。
# Faint angular scaffolding joins the subsidiary seals and the crown.
path(
    [
        (800, 218),
        (625, 350),
        (615, 450),
        (640, 550),
        (800, 700),
        (960, 550),
        (985, 450),
        (975, 350),
    ],
    0.24,
    0.55,
    gold,
    True,
)
for i in [11, 12, 13, 14, 15, 16]:
    x, y, r = life_nodes[i]
    theta = math.atan2(y - cy, x - cx)
    line(polar(x, y, r + 5, theta), polar(cx, cy, 242, theta), 0.28, 0.55)

# 【樹枝端點】線段縮短至圓周外，避免穿過節點；minor 控制主／次線條層級。
for i, j in life_edges:
    a = np.array(life_nodes[i][:2], float)
    b = np.array(life_nodes[j][:2], float)
    u = (b - a) / np.linalg.norm(b - a)
    start = a + u * (life_nodes[i][2] + 3)
    end = b - u * (life_nodes[j][2] + 3)
    minor = (i, j) in secondary_edges
    line(
        start,
        end,
        0.40 if minor else (0.78 if i == 0 or j == 5 else 0.60),
        0.55 if minor else 0.85,
        gold if i == 0 or j == 5 else ink,
    )
    if not minor and i == 0:
        normal = np.array([-u[1], u[0]]) * 2.3
        line(start + normal, end + normal, 0.28, 0.45, gold)
# 【節點內部法陣】遮底、同心圓、刻度與小星形；末端光點半徑控制亮點大小。
for i, (x, y, r) in enumerate(life_nodes):
    circ(x, y, r + 4, 1, 0, 'none', '#090f11')
    circ(x, y, r, 0.90, 0.95, ink)
    circ(x, y, r - 4, 0.65, 0.60, gold)
    circ(x, y, r * 0.64, 0.38, 0.55)
    if i < 10:
        for phase in [0, math.pi]:
            arc(x, y, r + 7, phase + 0.15, phase + 2.6, 0.43, 0.5, gold)
        path(
            [polar(x, y, r * 0.83, -math.pi / 2 + T * k / 4) for k in range(4)],
            0.24,
            0.45,
            ink,
            True,
        )
    for k in range(24):
        t = T * k / 24
        line(
            polar(x, y, r - 3, t),
            polar(x, y, r if k % 3 else r + 3, t),
            0.55,
            0.5,
            gold,
        )
    sides = 5 if i in [0, 5, 9] else 6
    step = 2 if sides == 5 else 1
    path(
        [
            polar(x, y, r * 0.60, -math.pi / 2 + T * ((k * step) % sides) / sides)
            for k in range(sides)
        ],
        0.65,
        0.65,
        gold,
        True,
    )
    circ(x, y, 8, 0.45, 0, 'none', 'url(#node-glow)')
    circ(x, y, 1.5, 0.90, 0, fill='#eee1bd')
s.append('</g>')
# 【圖層開始】source-code；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('</g><g id="source-code">')
code(
    'branch',
    [polar(cx, cy, 306, t) for t in np.linspace(math.pi * 1.08, math.pi * 1.92, 280)],
    f'V = {{v0, ..., v16}};  G = (V, E);  len(E) = {len(life_edges)}',
    14,
)
code(
    'root',
    [polar(cx, cy, 300, t) for t in np.linspace(math.pi * 0.90, math.pi * 0.10, 280)],
    'p(t) = (1-t)*V[i] + t*V[j];  (i,j) in E',
    14,
)
code('graph', [(244, 94), (474, 94)], 'rng = Random(137)', 12)
code(
    'probability',
    [
        polar(1175, 235, 123, t)
        for t in np.linspace(math.pi * 1.06, math.pi * 1.94, 240)
    ],
    'P(edge) = exp(-d/520)',
    13,
)
code(
    'periodic',
    [polar(295, 740, 68, t) for t in np.linspace(math.pi * 1.05, math.pi * 1.95, 240)],
    'theta = 2*pi*k/N',
    12,
)
code('falloff', [(1170, 820), (1500, 820)], 'alpha = exp(-r / 780)', 13, 0.64)
s.append('</g></svg>')
# 【輸出組合】將前面建立的 SVG 元素串接，再用 resvg_py 轉為 PNG。
svg = ''.join(s)
(OUT / 'Tree_of_Life.svg').write_text(svg, encoding='utf-8')
# 【點陣輸出】從同一份 SVG 渲染 PNG，確保幾何與文字對應。
png = resvg_py.svg_to_bytes(svg_string=svg)
(OUT / 'Tree_of_Life.png').write_bytes(png)
Image.open(io.BytesIO(png)).resize((1600, 900), Image.Resampling.LANCZOS).save(
    OUT / 'tree_of_life_preview.png'
)
print(
    json.dumps(
        {
            'center': [cx, cy],
            'size': [W, H],
            'satellite_seals': len(sat),
            'network_edges': len(edges),
            'files': ['Tree_of_Life.png', 'Tree_of_Life.svg'],
        }
    )
)
