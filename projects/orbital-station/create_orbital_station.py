# 【修改導覽】構圖看圓心／半徑／節點列表；線條看寬度與透明度；顏色看色碼及背景來源。
# 【座標】畫面 y 向下；除另有註明外角度為弧度。註記文字不一定隨參數自動更新。

from pathlib import Path
import math, io, base64, shutil, json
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
# 【GPU 渲染】建立 OpenGL context；下方全螢幕頂點著色器搭配背景片段著色器。
ctx = moderngl.create_standalone_context()
# 【背景著色器】片段程式控制背景光場；幾何線條、透視與文字由 Python 處理。
frag = (ROOT / 'background.glsl').read_text(encoding='utf-8')
p = ctx.program(
    vertex_shader='#version 330\nin vec2 pos;void main(){gl_Position=vec4(pos,0,1);}',
    fragment_shader=frag,
)
v = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype='f4').tobytes())
f = ctx.simple_framebuffer((W, H), components=3)
f.use()
p['resolution'] = (W, H)
ctx.simple_vertex_array(p, v, 'pos').render(moderngl.TRIANGLE_STRIP)
im = Image.frombytes('RGB', (W, H), f.read(components=3)).transpose(
    Image.Transpose.FLIP_TOP_BOTTOM
)
b = io.BytesIO()
im.save(b, format='PNG')
# 【背景套用】目前用 Adobe 素材；改成 b.getvalue() 可直接套用本次 GLSL 渲染結果。
adobe_background = (ROOT / 'assets/station_background_adobe.png').read_bytes()
s = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="3200" height="1800" viewBox="0 0 1600 900">',
    '<title>Orbital station — perspective ritual geometry</title><desc>Python perspective projection of a layered orbital station and central geometric seal. Line luminance decays exponentially with world radius. GLSL ambient field. Non-generative; only code is visible as typography.</desc>',
    f'<image width="1600" height="900" href="data:image/png;base64,{base64.b64encode(adobe_background).decode()}"/>',
]
TAU = math.tau
# 【視角】53 度控制俯仰；接近 0 偏俯視、接近 90 偏側視。
tilt = math.radians(53)
# 【畫面內旋轉】-19 度讓整座太空站斜置。
roll = math.radians(-19)


# 【三維投影】x,y,z 為站體座標；1400 為透視距離，800,440 為畫面中心。
def project(x, y, z=0):
    yy = y * math.cos(tilt) - z * math.sin(tilt)
    depth = y * math.sin(tilt) + z * math.cos(tilt)
    xx = x * math.cos(roll) - yy * math.sin(roll)
    yy = x * math.sin(roll) + yy * math.cos(roll)
    scale = 1400 / (1400 + depth)
    return 800 + xx * scale, 440 + yy * scale


# 【向外衰減】exp(-r/490)；490 越大，外圍線條越不容易淡掉。
def decay(r):
    return math.exp(-r / 490)


# 【投影後折線】width/opacity/col 控制線條；close 封閉輪廓，fill 可填入翼板底色。
def pts_path(pts, col='#c4e0e5', opacity=0.6, width=0.75, close=False, fill='none'):
    d = 'M' + ' L'.join(f'{x:.2f},{y:.2f}' for x, y in pts) + (' Z' if close else '')
    s.append(
        f'<path d="{d}" fill="{fill}" stroke="{col}" stroke-width="{width}" opacity="{opacity:.3f}" stroke-linejoin="round"/>'
    )


# 【連線】連接兩端點；線寬與透明度控制強弱，明確傳入的顏色會覆寫預設色。
def line(a, b, op=None, width=0.7, col='#b6dbe2'):
    r = (math.hypot(a[0], a[1]) + math.hypot(b[0], b[1])) / 2
    pts_path(
        [project(*a), project(*b)], col, decay(r) * 0.82 if op is None else op, width
    )


# 【空間圓環】r 控制半徑、z 控制高度；未指定 op 才會使用距離衰減。
def ring(r, z=0, start=0, end=TAU, op=None, width=0.7, col='#bddce2'):
    pts = [
        project(r * math.cos(t), r * math.sin(t), z)
        for t in np.linspace(start, end, 360)
    ]
    pts_path(pts, col, decay(r) * 0.82 if op is None else op, width)


# 【亮點】r 控制光點大小，透明度與色碼控制亮度／色相。
def dot(a, r=2, op=0.7, col='#dcebed'):
    x, y = project(*a)
    s.append(
        f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{col}" opacity="{op:.3f}"/>'
    )


# 【沿路徑程式碼】pts 決定文字軌道，size 決定字級；深色描邊讓背景不干擾閱讀。
def code(name, pts, st, size=13, op=0.7):
    d = 'M' + ' L'.join(f'{x:.2f},{y:.2f}' for x, y in pts)
    s.append(
        f'<defs><path id="{name}" d="{d}"/></defs><text font-family="Consolas,monospace" font-size="{size}" fill="#bcd6de" opacity="{op}" stroke="#09131a" stroke-width="3" paint-order="stroke fill"><textPath href="#{name}" startOffset="50%" text-anchor="middle">{escape(st)}</textPath></text>'
    )


# 【文字標記】size 是字級，透明度與色碼決定可讀性；文字字串不會自動跟隨參數更新。
def text(x, y, st, size=13, op=0.62):
    s.append(
        f'<text x="{x}" y="{y}" font-family="Consolas,monospace" font-size="{size}" fill="#bcd6de" opacity="{op}">{escape(st)}</text>'
    )


# Seeded sampling makes the irregular field reproducible; the deck and text
# keep clear space, and the sparse graph cannot become a dense mesh.
rng = np.random.default_rng(73)


# 【留白區】中央橢圓與文字區排除星點／部分連線；移動主體或文字時也要同步調整。
def clear_region(x, y):
    dx, dy = x - 800, y - 440
    xr = dx * math.cos(0.35) - dy * math.sin(0.35)
    yr = dx * math.sin(0.35) + dy * math.cos(0.35)
    return (
        (xr / 310) ** 2 + (yr / 210) ** 2 < 1
        or (85 < x < 485 and 90 < y < 170)
        or (75 < x < 545 and 735 < y < 835)
        or (1090 < x < 1500 and 700 < y < 770)
    )


# 【背景星點】直接使用畫面座標，不經三維投影；r/alpha 控制大小與亮度。
def screen_star(x, y, r, alpha):
    s.append(
        f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="#d0e3eb" opacity="{alpha:.3f}"/>'
    )


# 【圖層開始】seeded-starfield；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="seeded-starfield">')
stars = []
for i in range(1800):
    x, y = rng.uniform([24, 24], [1576, 876])
    if clear_region(x, y):
        continue
    stars.append((x, y))
    screen_star(x, y, rng.uniform(0.25, 0.78), rng.uniform(0.13, 0.55))
chosen = []
for idx in rng.permutation(len(stars)):
    q = np.array(stars[idx])
    if all(np.linalg.norm(q - v) > 115 for v in chosen):
        chosen.append(q)
    if len(chosen) == 23:
        break
degree = np.zeros(len(chosen), int)
edges = []
pairs = [(i, j) for i in range(len(chosen)) for j in range(i + 1, len(chosen))]
rng.shuffle(pairs)
# 【星間連線】100～310 距離門檻、degree<2、exp(-d/240) 共同保持稀疏；最多 10 條。
for i, j in pairs:
    d = np.linalg.norm(chosen[i] - chosen[j])
    probability = math.exp(-d / 240)
    mid = (chosen[i] + chosen[j]) / 2
    if (
        100 < d < 310
        and max(degree[i], degree[j]) < 2
        and not clear_region(*mid)
        and rng.random() < probability
    ):
        alpha = 0.46 * math.exp(-d / 600)
        pts_path([chosen[i], chosen[j]], '#a3c8d7', alpha, 0.65)
        edges.append((i, j))
        degree[i] += 1
        degree[j] += 1
    if len(edges) == 10:
        break
for x, y in chosen:
    screen_star(x, y, 1.6, 0.85)
    s.append(
        f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4.4" fill="none" stroke="#82aabd" stroke-width=".45" opacity=".28"/>'
    )
s.append('</g>')

# 【外圍軌道】以世界座標半徑先計算淡出，再投影到畫面。
# The outer orbital field fades in world space, before perspective projection.
# 【圖層開始】decaying-orbits；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="decaying-orbits">')
for r in [340, 347, 460, 590, 760, 940]:
    ring(r, 0, width=0.65)
for r in [385, 525, 680, 870]:
    for t in np.linspace(0, TAU, 180):
        a = (r * math.cos(t), r * math.sin(t), 0)
        dot(a, 0.55, decay(r) * 0.46)
for t in [0, 0.85, 1.9, 2.8, 3.8, 5.1]:
    a = (265 * math.cos(t), 265 * math.sin(t), 0)
    b = (960 * math.cos(t), 960 * math.sin(t), 0)
    line(a, b, width=0.5)
s.append('</g>')


# Four restrained, structurally connected solar-array wings.
# 【太陽能翼】theta 為方向，root 為起點距離，span 為長度，halfwidth 為翼板半寬。
def wing(theta, root=300, span=230, halfwidth=54):
    e = np.array([math.cos(theta), math.sin(theta)])
    n = np.array([-e[1], e[0]])

    def P(u, v, z=0):
        q = u * e + v * n
        return (q[0], q[1], z)

    opacity = decay(root + span * 0.5) * 0.85
    for side in [-1, 1]:
        lo, hi = side * 14, side * (14 + halfwidth)
        points = [P(root, lo), P(root + span, lo), P(root + span, hi), P(root, hi)]
        pts_path(
            [project(*a) for a in points], '#9bbfc9', opacity, 0.9, True, '#0b1c28'
        )
        for u in np.linspace(root, root + span, 12):
            line(P(u, lo), P(u, hi), opacity * 0.6, 0.5)
        for t in [0.33, 0.66]:
            line(
                P(root, lo + (hi - lo) * t),
                P(root + span, lo + (hi - lo) * t),
                opacity * 0.5,
                0.4,
            )
    line(P(245, 0, -15), P(root + span + 14, 0, -15), opacity, 0.95)
    for u in [root - 10, root + span + 10]:
        line(P(u, -halfwidth - 18, -15), P(u, halfwidth + 18, -15), opacity, 0.7)
        line(P(u, -halfwidth - 18, -15), P(u, -halfwidth - 18, 0), opacity, 0.7)
        line(P(u, halfwidth + 18, -15), P(u, halfwidth + 18, 0), opacity, 0.7)


for a in [0.12, math.pi - 0.12, math.pi + 0.80]:
    wing(a)
wing(TAU - 0.80, root=285, span=145)

# The central seal is a visible cylindrical deck, not a flat circle.
# 【圖層開始】central-deck；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="central-deck">')
# 【圓柱甲板】不同 z 高度疊出厚度；每層的半徑列表控制外殼輪廓。
for z in [-64, -55, -12, 0]:
    for r in [233, 246, 254]:
        ring(r, z, width=0.85, op=0.50 if z < 0 else 0.85)
for i in range(48):
    t = TAU * i / 48
    a = (246 * math.cos(t), 246 * math.sin(t), -64)
    b = (246 * math.cos(t), 246 * math.sin(t), 0)
    line(a, b, 0.46, 0.65)
    if i % 4 == 0:
        line(
            (254 * math.cos(t), 254 * math.sin(t), -55),
            (269 * math.cos(t), 269 * math.sin(t), -31),
            0.6,
            0.9,
        )
for r in [212, 217, 191, 176, 126, 74]:
    ring(r, 0, op=0.7 if r > 170 else 0.52, width=0.75)
for i in range(144):
    t = TAU * i / 144
    r = 211 if i % 6 else 205
    line(
        (r * math.cos(t), r * math.sin(t), 0),
        (219 * math.cos(t), 219 * math.sin(t), 0),
        0.80,
        0.7,
    )
# 【甲板星形】八個頂點依 step 跳點連線；offset 控制兩層星形的錯開角度。
for offset, step in [(0, 3), (math.pi / 8, 2)]:
    points = [
        project(
            173 * math.cos(offset + TAU * (k * step % 8) / 8),
            173 * math.sin(offset + TAU * (k * step % 8) / 8),
            2,
        )
        for k in range(8)
    ]
    pts_path(points, '#d5e5df', 0.69, 0.85, True)
for i in range(8):
    t = i * TAU / 8
    dot((173 * math.cos(t), 173 * math.sin(t), 2), 2.3, 0.85)
ring(49, 0, op=0.8, width=1, col='#d8c6aa')
ring(42, 0, op=0.6, width=0.6, col='#d8c6aa')
for i in range(12):
    t = TAU * i / 12
    line(
        (51 * math.cos(t), 51 * math.sin(t), 0),
        (71 * math.cos(t), 71 * math.sin(t), 0),
        0.7,
        0.7,
        '#d8c6aa',
    )
s.append('</g>')

# 【中央天線】不同高度的圓環與立柱產生縱深；頂端小亮點是焦點。
# Raised central antenna/core and side docking modules provide depth cues.
for r, z in [(20, 0), (20, 70), (12, 105)]:
    ring(r, z, op=0.85, width=0.85, col='#e3d6c3')
for t in np.linspace(0, TAU, 8, endpoint=False):
    line(
        (20 * math.cos(t), 20 * math.sin(t), 0),
        (20 * math.cos(t), 20 * math.sin(t), 70),
        0.78,
        0.7,
        '#d6d9ce',
    )
line((0, 0, 70), (0, 0, 142), 0.85, 1, '#ecdfc9')
dot((0, 0, 142), 2.8, 0.9, '#fff3d9')


# 【周邊艙體】x,y,z 為位置／高度，R 控制艙體大小。
def module(x, y, z, R=30):
    # Short cylindrical spacecraft, with a small panel assembly.
    for zz in [z - 20, z, z + 12]:
        pts = [
            project(x + R * math.cos(t), y + R * math.sin(t), zz)
            for t in np.linspace(0, TAU, 90)
        ]
        pts_path(pts, '#bcd4db', decay(math.hypot(x, y)) * 0.8, 0.7)
    for t in [0, math.pi / 2, math.pi, math.pi * 1.5]:
        line(
            (x + R * math.cos(t), y + R * math.sin(t), z - 20),
            (x + R * math.cos(t), y + R * math.sin(t), z + 12),
        )
    dot((x, y, z + 12), 1.8, decay(math.hypot(x, y)))


for x, y, z, R in [
    (-270, 240, 25, 35),
    (360, 260, 40, 26),
    (-420, -290, 65, 23),
    (590, -190, 35, 20),
]:
    module(x, y, z, R)
    t = math.atan2(y, x)
    line((260 * math.cos(t), 260 * math.sin(t), -15), (x, y, z - 20), width=0.85)
for a, b in [((-270, 240, 25), (360, 260, 40)), ((-420, -290, 65), (590, -190, 35))]:
    line(a, b, width=0.45)

# Attach a handful of sampled stars to actual projected docking nodes.
# 【圖層開始】star-to-station-links；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="star-to-station-links">')
used = set()
station_links = []
# 【星點接入站體】把少量星點連到投影後的泊位，70～340 限制連線距離。
for dock in [(-270, 240, 37), (360, 260, 52), (-420, -290, 77), (590, -190, 47)]:
    target = np.array(project(*dock))
    candidates = sorted(
        range(len(chosen)), key=lambda i: np.linalg.norm(chosen[i] - target)
    )
    for i in candidates:
        distance = np.linalg.norm(chosen[i] - target)
        if i not in used and distance > 70 and distance < 340:
            alpha = 0.52 * math.exp(-distance / 490)
            pts_path([chosen[i], target], '#b1ced9', alpha, 0.75)
            dot(dock, 2.4, 0.8, '#d9e5dc')
            used.add(i)
            station_links.append((i, dock))
            break
s.append('</g>')

# 【傾斜程式碼軌道】沿投影後圓弧標記公式；文字中的數字需手動同步。
# Tilted perimeter labels follow their generating geometry; no captions.
code(
    'seal-code',
    [
        project(280 * math.cos(t), 280 * math.sin(t), 8)
        for t in np.linspace(math.pi, TAU, 360)
    ],
    'theta = 2*pi*k/N;  p = (r*cos(theta), r*sin(theta), z)',
    13,
    0.88,
)
code(
    'decay-code',
    [
        project(390 * math.cos(t), 390 * math.sin(t), 0)
        for t in np.linspace(math.pi, 0, 360)
    ],
    'alpha = exp(-r / 490.0)',
    14,
    0.70,
)
text(107, 119, 'tilt = radians(53); roll = radians(-19)', 13, 0.7)
text(107, 142, 'scale = 1400 / (1400 + depth)', 13, 0.53)
pts_path([(108, 160), (255, 160), project(-250, -130, 0)], '#9dbac4', 0.25, 0.55)
text(1110, 725, 'P(t + 2*pi) == P(t)', 13, 0.6)
text(1110, 748, 'r(z) = r0;  z = [-64, 0]', 12, 0.42)
pts_path([project(246, 100, -64), (1070, 711), (1100, 711)], '#9dbac4', 0.25, 0.55)
text(90, 757, 'rng = np.random.default_rng(73)', 13, 0.75)
text(90, 779, 'd = norm(p_i - p_j); P = exp(-d/240)', 13, 0.70)
text(90, 801, 'edge = (rng.random() < P) and (degree < 2)', 12, 0.62)
text(90, 823, 'alpha = 0.52 * exp(-d / 490)', 12, 0.58)
s.append('</svg>')
# 【輸出組合】將前面建立的 SVG 元素串接，再用 resvg_py 轉為 PNG。
svg = ''.join(s)
(OUT / 'Orbital_Station.svg').write_text(svg, encoding='utf-8')
# 【點陣輸出】從同一份 SVG 渲染 PNG，確保幾何與文字對應。
png = resvg_py.svg_to_bytes(svg_string=svg)
(OUT / 'Orbital_Station.png').write_bytes(png)
Image.open(io.BytesIO(png)).resize((1600, 900), Image.Resampling.LANCZOS).save(
    OUT / 'orbital_station_preview.png'
)
print(
    json.dumps(
        {
            'size': [W, H],
            'desktop': str(OUT),
            'tilt_degrees': 53,
            'falloff': 'exp(-r/490)',
            'star_edges': len(edges),
            'station_links': len(station_links),
            'adobe_request': '14a0e977-cd46-45b9-a79b-67c5e2e954b7',
            'files': ['Orbital_Station.png', 'Orbital_Station.svg'],
        }
    )
)
