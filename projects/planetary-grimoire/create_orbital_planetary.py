# 【修改導覽】構圖看圓心／半徑／節點列表；線條看寬度與透明度；顏色看色碼及背景來源。
# 【座標】畫面 y 向下；除另有註明外角度為弧度。註記文字不一定隨參數自動更新。

from pathlib import Path
import math, random, base64, io, json, shutil, sys, colorsys
from html import escape
import numpy as np
import moderngl, resvg_py
from PIL import Image

# 【路徑】以本檔所在資料夾定位素材，不依賴目前終端機位置。
ROOT = Path(__file__).resolve().parent
# 【輸出】PNG、SVG 與預覽寫入 outputs；啟動器會先建立目錄。
OUT = ROOT / 'outputs'
OUT.mkdir(exist_ok=True)
WORK = OUT
# 【解析度】GPU 畫布像素；最終 SVG 的 width/height 另有固定值，改尺寸時要同步。
W, H = 3840, 2160
VW, VH = 1600, 900
TAU = math.tau
# Diameters are km; VIS/NIR vectors are qualitative art parameters, NOT measured spectra.
# VIS samples: 450,550,650 nm. NIR samples: 0.85,1.25,1.65,2.20 um.
# 【行星資料】名稱、直徑、初始 x、VIS、NIR、衛星；光譜數值是藝術模型，非實測。
raw = [
    ('Sun', 1392700, 320, [1, 1, 1], [1, 0.8, 0.55, 0.3], []),
    ('Mercury', 4879, 710, [0.45, 0.48, 0.53], [0.35, 0.45, 0.55, 0.65], []),
    ('Venus', 12104, 915, [0.82, 0.87, 0.86], [0.78, 0.65, 0.42, 0.23], []),
    (
        'Earth',
        12756,
        1120,
        [0.72, 0.55, 0.35],
        [0.55, 0.4, 0.25, 0.16],
        [('Moon', 3474.8)],
    ),
    (
        'Mars',
        6792,
        1325,
        [0.25, 0.40, 0.76],
        [0.62, 0.67, 0.60, 0.48],
        [('Phobos', 22.5), ('Deimos', 12.4)],
    ),
    (
        'Jupiter',
        142984,
        1590,
        [0.64, 0.74, 0.85],
        [0.40, 0.65, 0.24, 0.10],
        [
            ('Io', 3643.2),
            ('Europa', 3121.6),
            ('Ganymede', 5262.4),
            ('Callisto', 4820.6),
        ],
    ),
    (
        'Saturn',
        120536,
        1940,
        [0.55, 0.76, 0.88],
        [0.45, 0.67, 0.35, 0.13],
        [
            ('Mimas', 396.4),
            ('Enceladus', 504.2),
            ('Tethys', 1062.2),
            ('Dione', 1122.8),
            ('Rhea', 1527.0),
            ('Titan', 5149.5),
            ('Iapetus', 1468.6),
        ],
    ),
    (
        'Uranus',
        51118,
        2300,
        [0.70, 0.78, 0.36],
        [0.48, 0.33, 0.13, 0.04],
        [
            ('Miranda', 471.6),
            ('Ariel', 1157.8),
            ('Umbriel', 1169.4),
            ('Titania', 1577.8),
            ('Oberon', 1522.8),
        ],
    ),
    (
        'Neptune',
        49528,
        2680,
        [0.67, 0.73, 0.30],
        [0.40, 0.25, 0.08, 0.025],
        [('Triton', 2705.2), ('Proteus', 420), ('Nereid', 340)],
    ),
]
bodies = []
# 【初始映射】直徑映射半徑，VIS 反序近似 RGB，NIR 重心映射外圈；尺寸稍後被 layout 覆寫。
for name, d, x, vis, nir, moons in raw:
    r = 70 * (d / 12756) ** 0.28
    mu = float(np.dot(nir, [0.85, 1.25, 1.65, 2.2]) / sum(nir))
    rgb = np.array(vis[::-1])
    rgb = rgb / max(rgb)
    rgb = 0.40 + 0.60 * rgb
    col = '#' + ''.join(f'{round(c*255):02x}' for c in rgb)
    bodies.append(
        dict(
            name=name,
            diameter_km=d,
            x=x,
            y=535,
            radius=r,
            vis_model=vis,
            nir_model=nir,
            nir_centroid_um=mu,
            outer_radius=r + 22 + 75 * (mu - 0.85) / 1.35,
            color=col,
            moons=moons,
        )
    )
for b in bodies:
    vis = np.array(b['vis_model'])
    contrast = float((vis.max() - vis.min()) / vis.max())
    mean = float(np.dot(vis, [450, 550, 650]) / vis.sum())
    b['star_geometry'] = {
        'phase_rad': -math.pi / 2 + (mean - 550) * math.pi / 100,
        'inner_ratio': 0.23 + 0.36 * (1 - contrast),
        'layers': 1 + int(contrast * 4),
        'chroma': contrast,
        'green_bias': float((vis[1] - (vis[0] + vis[2]) / 2) / vis.max()),
        'family': (
            'interlaced'
            if contrast < 0.2
            else ('crossed' if vis[2] > vis[0] else 'split-crown')
        ),
    }
(OUT / 'Planetary_Grimoire_parameters.json').write_text(
    json.dumps(
        {
            'spectra_are': 'qualitative artistic models, not observations',
            'visible_nm': [450, 550, 650],
            'nir_um': [0.85, 1.25, 1.65, 2.2],
            'radius_formula': '70*(diameter_km/12756)^0.28',
            'bodies': bodies,
        },
        indent=2,
    )
)
# Layout manually measured from download.png, mapped from 1536x864 to 1600x900.
# 【最終構圖】九組 (x,y,r) 按太陽至海王星順序；以 1536×864 參考座標填寫，再乘 25/24。
layout = [
    (583, 490, 210),
    (93, 564, 26),
    (333, 112, 44),
    (188, 759, 49),
    (863, 717, 32),
    (1135, 264, 109),
    (1000, 475, 64),
    (1422, 637, 70),
    (1335, 456, 35),
]
for b, (x, y, r) in zip(bodies, layout):
    b['x'] = x * 25 / 24
    b['y'] = y * 25 / 24
    b['radius'] = r * 25 / 24
    # 【實際外圈】此處覆寫前面的 NIR 外圈公式；要改最終外圈大小應調整這裡。
    b['outer_radius'] = b['radius'] * (1.06 if b['name'] != 'Sun' else 1.23)
    b['layout_basis'] = (
        'reference image; not astronomical size, distance or orbital geometry'
    )
(OUT / 'Planetary_Grimoire_parameters.json').write_text(
    json.dumps(
        {
            'spectra_are': 'qualitative art models',
            'layout': 'reference-image composition; astronomical size and orbital distances intentionally not preserved',
            'bodies': bodies,
        },
        indent=2,
    )
)
# 【互補色】將顯示色相轉 180 度，低彩度改用中性灰；不是物理光譜互補。
# Complements are display-hue relationships, not physical complementary spectra.
for b in bodies:
    rgb = np.array(b['vis_model'][::-1])
    rgb = rgb / rgb.max()
    hue, sat, val = colorsys.rgb_to_hsv(*rgb)
    b['complement_rgb'] = (
        list(colorsys.hsv_to_rgb((hue + 0.5) % 1, min(0.82, 0.30 + sat * 0.7), 0.78))
        if sat >= 0.08
        else [0.50, 0.54, 0.58]
    )
    b['complement_mode'] = (
        'HSV hue + 180 degrees'
        if sat >= 0.08
        else 'neutral cool-gray (no unique complementary hue)'
    )
(OUT / 'Planetary_Grimoire_parameters.json').write_text(
    json.dumps(
        {
            'layout': 'reference-image art layout',
            'spectra_are': 'qualitative art models',
            'complement': 'display HSV complement, not physical wavelength inversion',
            'bodies': bodies,
        },
        indent=2,
    )
)
# 【背景著色器】讀取 background.glsl；它負責背景像素，前景法陣仍由 Python 繪製。
shader = (ROOT / 'background.glsl').read_text(encoding='utf-8')
# 【背景專用模式】加 --background 才編譯 GLSL，傳入位置、光譜與互補色，輸出背景後結束。
if '--background' in sys.argv:
    # 【GPU 渲染】建立 OpenGL context；下方全螢幕頂點著色器搭配背景片段著色器。
    ctx = moderngl.create_standalone_context()
    pr = ctx.program(
        vertex_shader='#version 330\nin vec2 pos;void main(){gl_Position=vec4(pos,0,1);}',
        fragment_shader=shader,
    )
    pr['resolution'] = (W, H)
    pr['bodies'].write(
        np.array(
            [[b['x'], b['y'], b['radius'], 0] for b in bodies], dtype='f4'
        ).tobytes()
    )
    pr['vis'].write(np.array([b['vis_model'] for b in bodies], dtype='f4').tobytes())
    pr['complement'].write(
        np.array([b['complement_rgb'] for b in bodies], dtype='f4').tobytes()
    )
    v = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype='f4').tobytes())
    f = ctx.simple_framebuffer((W, H), components=3)
    f.use()
    ctx.simple_vertex_array(pr, v, 'pos').render(moderngl.TRIANGLE_STRIP)
    Image.frombytes('RGB', (W, H), f.read(components=3)).transpose(
        Image.Transpose.FLIP_TOP_BOTTOM
    ).save(WORK / 'complement_nebula_original.png')
    print('GLSL background ready')
    sys.exit()

# 【最終背景來源】預設用已調色素材；新 GLSL 背景須先產生，再把本路徑改指 OUT / complement_nebula_original.png。
bg = ROOT / 'assets/complement_nebula_adobe.png'
if not bg.exists():
    raise FileNotFoundError('Adobe-finished background required')

s = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="2160" viewBox="0 0 1600 900">',
    '<title>Planetary Grimoire — orbital composition</title><desc>Composition and major connection network manually matched to the user reference. Sizes and positions are artistic, not astronomical geometry. Qualitative spectral models modulate varied circular, chordal and orbital glyphs; one small solar pentagram. 22 selected moons. Adobe-finished procedural nebula.</desc>',
    f'<image width="1600" height="900" href="data:image/png;base64,{base64.b64encode(bg.read_bytes()).decode()}"/>',
]
# 【主線色】十六進位 RGB 色碼；個別呼叫指定顏色時會覆寫此預設。
ink = '#dfebf3'


# 【折線繪圖】pts 是座標序列；線寬 w/sw、透明度 a/op 與色碼 c/col 決定外觀。
def path(pts, c=ink, op=0.5, w=0.7, close=False):
    op = min(0.98, op * 1.35)
    w *= 1.22
    d = 'M' + ' L'.join(f'{x:.2f},{y:.2f}' for x, y in pts) + (' Z' if close else '')
    s.append(
        f'<path d="{d}" fill="none" stroke="{c}" opacity="{op}" stroke-width="{w}"/>'
    )


# 【連線】連接兩端點；線寬與透明度控制強弱，明確傳入的顏色會覆寫預設色。
def line(a, b, c=ink, op=0.5, w=0.7):
    path([a, b], c, op, w)


# 【圓形法陣】x,y 是圓心，r 是半徑，sw/w 是描邊寬度；fill 控制內部填色。
def circ(x, y, r, c=ink, op=0.5, w=0.7, fill='none'):
    if w > 0:
        op = min(0.98, op * 1.35)
        w *= 1.22
    s.append(
        f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}" stroke="{c}" opacity="{op}" stroke-width="{w}"/>'
    )


# 【極座標】以圓心、半徑與弧度角計算位置；畫面 y 軸向下。
def polar(x, y, r, t):
    return x + r * math.cos(t), y + r * math.sin(t)


labels = []


# 【文字標記】size 是字級，透明度與色碼決定可讀性；文字字串不會自動跟隨參數更新。
def text(x, y, t, c=ink, size=12, anchor='middle', op=0.85):
    labels.append(dict(x=x, y=y, t=t, c=c, size=size, anchor=anchor, op=op))


# 【標記防重疊】估算文字框並搜尋空位；字寬係數、邊距與搜尋範圍決定文字排版。
def flush_labels():
    # Reserve conservative monospace extents including outline and breathing space.
    occupied = []
    placed = []
    ordered = sorted(
        enumerate(labels),
        key=lambda it: (
            (
                0
                if it[1]['anchor'] == 'start'
                else 1 if not it[1]['t'].startswith('m[') else 2
            ),
            it[0],
        ),
    )
    for index, q in ordered:
        width = len(q['t']) * q['size'] * 0.64 + 10
        height = q['size'] + 9
        ox = q['x'] - (width / 2 if q['anchor'] == 'middle' else 0)
        oy = q['y'] - q['size'] - 3
        candidates = [(0, 0)]
        for radius in range(16, 241, 16):
            for dx, dy in [
                (0, -radius),
                (0, radius),
                (-radius, 0),
                (radius, 0),
                (-radius, -radius),
                (radius, -radius),
                (-radius, radius),
                (radius, radius),
            ]:
                candidates.append((dx, dy))
        best = None
        for dx, dy in candidates:
            xx = max(16, min(1600 - 16 - width, ox + dx))
            yy = max(18, min(900 - 18 - height, oy + dy))
            box = (xx, yy, xx + width, yy + height)
            if any(
                not (
                    box[2] + 5 < a or box[0] - 5 > c or box[3] + 5 < b or box[1] - 5 > d
                )
                for a, b, c, d in occupied
            ):
                continue
            best = box
            break
        if best is None:
            raise RuntimeError('No collision-free label position: ' + q['t'])
        occupied.append(best)
        xx, yy, _, _ = best
        tx = xx + width / 2 if q['anchor'] == 'middle' else xx + 5
        ty = yy + q['size'] + 3
        if math.hypot(tx - q['x'], ty - q['y']) > 12:
            line(
                (q['x'], q['y'] - q['size'] * 0.4),
                (tx, ty - q['size'] * 0.4),
                q['c'],
                0.35,
                0.45,
            )
        placed.append((q, tx, ty, best))
    # 【圖層開始】collision-free-labels；本段後續元素依加入順序覆蓋在先前圖層之上。
    s.append('<g id="collision-free-labels">')
    for q, x, y, box in placed:
        s.append(
            f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{q["anchor"]}" font-family="Consolas,monospace" font-size="{q["size"]}" fill="{q["c"]}" opacity="{q["op"]}" stroke="#080e18" stroke-width="3.2" paint-order="stroke fill">{escape(q["t"])}</text>'
        )
    s.append('</g>')
    (WORK / 'label_layout.json').write_text(
        json.dumps([{'text': q['t'], 'box': box} for q, x, y, box in placed], indent=2)
    )


# 【圓弧】半徑與起迄角決定弧段；以多個短直線近似曲線。
def arc(x, y, r, a, b, c=ink, op=0.4, w=0.6):
    path([polar(x, y, r, t) for t in np.linspace(a, b, 160)], c, op, w)


# 【五芒星】依序跳兩個頂點連線；r 控制尺寸，phase 控制旋轉，保持直線尖角。
def pent(x, y, r, c, op=0.8, w=0.9, phase=-math.pi / 2):
    path(
        [polar(x, y, r, phase + TAU * ((k * 2) % 5) / 5) for k in range(5)],
        c,
        op,
        w,
        True,
    )


# 【橢圓軌道】rx/ry 控制長短軸，rot 為旋轉弧度。
def ellipse(x, y, rx, ry, rot, c, op=0.4, w=0.6):
    ca, sa = math.cos(rot), math.sin(rot)
    path(
        [
            (
                x + rx * math.cos(t) * ca - ry * math.sin(t) * sa,
                y + rx * math.cos(t) * sa + ry * math.sin(t) * ca,
            )
            for t in np.linspace(0, TAU, 260)
        ],
        c,
        op,
        w,
    )


rng = random.Random(83)
for i in range(2400):
    x, y = rng.uniform(12, 1588), rng.uniform(12, 888)
    if any(math.hypot(x - b['x'], y - b['y']) < b['radius'] for b in bodies):
        continue
    circ(x, y, rng.uniform(0.15, 0.6), op=rng.uniform(0.12, 0.55), w=0, fill=ink)


# Major nodes and straight edges manually traced from the reference.
# 【參考圖轉換】1536×864 座標乘 25/24，轉成 1600×900 設計座標。
def refpt(x, y):
    return x * 25 / 24, y * 25 / 24


# 【主連網節點】固定參考位置；改 layout 不會同步改這些交點。
nodes = [
    (115, 179),
    (333, 112),
    (961, 105),
    (1351, 130),
    (1422, 637),
    (1098, 775),
    (296, 785),
    (93, 564),
    (583, 490),
    (1135, 264),
    (1000, 475),
    (1335, 456),
    (863, 717),
    (188, 759),
    (1245, 122),
    (786, 258),
    (818, 345),
    (836, 407),
]
# 【主連網節點】固定參考位置；改 layout 不會同步改這些交點。
nodes = [refpt(*p) for p in nodes]
# 【主連網拓撲】每對索引連成直線；改配對可調整交叉分布。
ref_edges = [
    (0, 1),
    (1, 2),
    (2, 4),
    (3, 4),
    (4, 5),
    (5, 6),
    (6, 7),
    (7, 0),
    (1, 8),
    (2, 8),
    (3, 8),
    (4, 8),
    (5, 9),
    (6, 9),
    (7, 9),
    (8, 11),
    (9, 14),
    (4, 12),
    (12, 8),
    (7, 10),
    (9, 10),
    (10, 11),
    (8, 15),
    (15, 16),
    (16, 17),
]
# 【圖層開始】reference-connection-network；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="reference-connection-network">')
for i, j in ref_edges:
    line(nodes[i], nodes[j], op=0.48, w=0.65)
for i, (x, y) in enumerate(nodes):
    circ(x, y, 2.1 if i not in [2, 4] else 3.6, op=0.95, w=0, fill=ink)
# 【圖層開始】reference-orbital-arcs；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('</g><g id="reference-orbital-arcs">')
x, y = refpt(583, 490)
for rr in [320, 345, 355, 365, 620, 635, 644, 655]:
    circ(x, y, rr * 25 / 24, op=0.34 if rr > 600 else 0.42, w=0.6)
for rr in [447, 585]:
    for t in np.linspace(0, TAU, 290):
        circ(*polar(x, y, rr * 25 / 24, t), 0.48, op=0.47, w=0, fill=ink)
for xx, yy, rr in [(188, 1004, 300), (1430, 639, 367), (1530, 914, 210)]:
    for off in [0, 7]:
        circ(*refpt(xx, yy), (rr + off) * 25 / 24, op=0.55, w=0.8)
for xx, yy, rr in [
    (1245, 122, 32),
    (1098, 775, 21),
    (447, 252, 38),
    (398, 290, 24),
    (786, 318, 61),
    (818, 360, 43),
    (836, 407, 32),
]:
    circ(*refpt(xx, yy), rr * 25 / 24, op=0.65, w=0.65)
    circ(*refpt(xx + 3, yy + 2), (rr - 4) * 25 / 24, op=0.38, w=0.5)
for k in range(3):
    ellipse(x, y, 290 + k * 7, 115 + k * 12, -0.65 + k * 0.09, ink, 0.35, 0.6)
s.append('</g>')


# 【行星專屬法陣】依 body 分支繪製不同圖樣；phase 控制方向，inner_ratio 控制內部比例。
def spectral_seal(x, y, r, c, g, body):
    phase = g['phase_rad']
    chroma = g['chroma']
    inner_ratio = g['inner_ratio']
    circ(x, y, r * 0.97, 'none', 0.48, 0, '#08101c')
    detailed = body in ['Sun', 'Jupiter']
    for rr, op, w in [(r, 0.9, 0.95), (r * 0.965, 0.44, 0.55)]:
        circ(x, y, rr, c, op, w)
    if detailed:
        for k in range(100 if body == 'Sun' else 70):
            t = TAU * k / (100 if body == 'Sun' else 70)
            line(
                polar(x, y, r * 0.92, t),
                polar(x, y, r * (0.98 if k % 5 == 0 else 0.95), t),
                c,
                0.6,
                0.55,
            )
    # 【太陽主陣】多層圓環、不規則弦網、橢圓及小五芒星；內部 pts 使用固定參考座標。
    if body == 'Sun':
        # Large primary seal: irregular circular chord network, orbital petals, one small star.
        for rr in [0.72, 0.78, 0.84, 1.22, 1.26]:
            circ(x, y, r * rr, c, 0.45, 0.65)
        for k in range(3):
            arc(
                x,
                y,
                r * (1.30 + k * 0.035),
                -0.9 + k * 0.15,
                2.55 - k * 0.12,
                c,
                0.36,
                0.55,
            )
        pts = [
            refpt(*q)
            for q in [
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
            line(pts[i], pts[j], c, 0.62, 0.75)
        for q in pts:
            circ(*q, 2.8, c, 0.8, 0.6)
        for k in range(3):
            ellipse(
                x + r * 0.05,
                y - r * 0.03,
                r * 0.75,
                r * (inner_ratio * 0.55 + k * 0.06),
                phase + k * 1.0,
                c,
                0.43,
                0.65,
            )
        pent(x, y, r * 0.34, c, 0.68, 0.8, phase)
        circ(x, y, r * 0.19, c, 0.56, 0.7)
    # 【水星】偏心小圓、外弧與斜弦，保持簡潔。
    elif body == 'Mercury':
        circ(x + r * 0.18, y + r * 0.12, r * (0.5 + 0.42 * inner_ratio), c, 0.62, 0.65)
        arc(x, y, r * 1.08, -2.7, 0.8, c, 0.38, 0.5)
        line(polar(x, y, r, -2.5), polar(x, y, r, 0.5), c, 0.43, 0.6)
    # 【金星】偏心圓與旋轉橢圓，內半徑受光譜比例影響。
    elif body == 'Venus':
        circ(x - r * 0.11, y + r * 0.09, r * 0.83, c, 0.6, 0.65)
        ellipse(x, y, r * 0.92, r * inner_ratio, phase, c, 0.52, 0.6)
        arc(x, y, r * 0.66, -0.8, 3.4, c, 0.35, 0.55)
    # 【地球】三組旋轉橢圓加三角形，形成交織軌道。
    elif body == 'Earth':
        for k in [-0.55, 0, 0.55]:
            ellipse(
                x, y, r * 0.83, r * (0.27 + 0.18 * (k + 1)), phase + k, c, 0.55, 0.6
            )
        circ(x, y, r * 0.58, c, 0.46, 0.6)
        q = [polar(x, y, r * 0.8, phase + TAU * k / 3) for k in range(3)]
        path(q, c, 0.5, 0.65, True)
    # 【火星】三角骨架、偏心圓與分段圓弧。
    elif body == 'Mars':
        q = [polar(x, y, r * 0.8, phase + TAU * k / 3) for k in range(3)]
        path(q, c, 0.68, 0.75, True)
        circ(x + r * 0.2, y - r * 0.12, r * 0.55, c, 0.55, 0.6)
        for a, b in [(0, 1.9), (2.4, 4.8)]:
            arc(x, y, r * 0.8, a, b, c, 0.4, 0.55)
    # 【木星】七點跨三格弦網與多層橢圓，建立大型副陣。
    elif body == 'Jupiter':
        q = [polar(x, y, r * 0.88, phase + TAU * k / 7) for k in range(7)]
        for k in range(7):
            line(q[k], q[(k + 3) % 7], c, 0.62, 0.65)
        for k in range(3):
            ellipse(
                x,
                y,
                r * 0.79,
                r * (inner_ratio * 0.5 + k * 0.12),
                phase + k * 0.55,
                c,
                0.5,
                0.6,
            )
        circ(x, y, r * 0.40, c, 0.5, 0.55)
    # 【土星】內圓、扁橢圓與平行弦線；外行星環在下方另行繪製。
    elif body == 'Saturn':
        circ(x, y, r * 0.75, c, 0.45, 0.65)
        ellipse(x, y, r * 0.80, r * inner_ratio, -0.32, c, 0.58, 0.65)
        for h in [-0.35, 0, 0.35]:
            dx = math.sqrt(0.75**2 - h * h) * r
            line((x - dx, y + h * r), (x + dx, y + h * r), c, 0.35, 0.55)
    # 【天王星】直向窄橢圓及一條主弦，呈現不同軸向。
    elif body == 'Uranus':
        for k in [-1, 0, 1]:
            ellipse(
                x + k * r * 0.08,
                y,
                r * (0.29 + 0.08 * (k + 1)),
                r * 0.82,
                phase * 0.1,
                c,
                0.55,
                0.65,
            )
        line(polar(x, y, r * 0.9, -1.7), polar(x, y, r * 0.9, 1.44), c, 0.62, 0.7)
    # 【海王星】雙偏心圓、外弧與短徑向線。
    elif body == 'Neptune':
        circ(x + r * 0.15, y + r * 0.16, r * 0.74, c, 0.6, 0.65)
        circ(x - r * 0.12, y - r * 0.07, r * 0.79, c, 0.38, 0.55)
        arc(x, y, r * 1.07, -2.8, 0.7, c, 0.4, 0.55)
        line((x, y), polar(x, y, r, -2.1), c, 0.46, 0.6)
    circ(x, y, 2, c, 1, 0, c)


def arc_code(name, x, y, r, st, c):
    # Tangential code placement can move locally without intersecting other labels.
    text(x, y - r - 10, st, c, 10)


# Positions of the moons are artistic; all labels fit inside the composition.
# 【衛星位置】每組弧度角對應 raw 的衛星順序，數量應一致，否則 zip 會截短。
moon_angles = {
    3: [-0.9],
    4: [-2.2, 1.25],
    5: [-2.1, -0.9, 0.15, 1.7],
    6: [-2.25, -1.7, -0.8, 0.15, 0.8, 1.45, 2.1],
    7: [-2.65, -0.4, 0.4, 1.3, 2.2],
    8: [-1.9, 0.7, 2.0],
}
# 【行星與衛星組裝】外圈、專屬圖樣、標記與衛星連線依序疊加。
for idx, b in enumerate(bodies):
    x, y, r, c = b['x'], b['y'], b['radius'], b['color']
    outer = b['outer_radius']
    # 【圖層開始】seal-{b[；本段後續元素依加入順序覆蓋在先前圖層之上。
    s.append(f'<g id="seal-{b["name"]}">')
    for off, op in [(0, 0.6), (4, 0.28), (10, 0.2)]:
        circ(x, y, outer + off, c, op, 0.65)
    spectral_seal(x, y, r, c, b['star_geometry'], b['name'])
    if idx == 0:
        for k in range(100):
            t = k * TAU / 100
            line(
                polar(x, y, outer - 12, t),
                polar(x, y, outer - 4 + 3 * math.sin(5 * t) ** 2, t),
                c,
                0.42,
                0.6,
            )
    if idx == 6:
        for off in [0, 4, 11]:
            ellipse(x, y, r * 1.48 + off, r * 0.38 + off * 0.3, -0.32, c, 0.48, 0.6)
    if idx == 7:
        for off in [0, 5]:
            ellipse(x, y, r * 0.37 + off, r * 1.38 + off, -0.16, c, 0.45, 0.6)
    if idx == 0:
        arc_code(b['name'], x, y, r * 1.42, 'body="Sun"; layout=REFERENCE;', c)
    else:
        # Names kept on lower perimeter to keep satellite names and orbit codes apart.
        text(x, y + r + 17, f'body="{b["name"]}";', c, 10)
        arc_code(
            b['name'],
            x,
            y,
            r + 11,
            f'phi={b["star_geometry"]["phase_rad"]:.2f}; q={b["star_geometry"]["inner_ratio"]:.2f};',
            c,
        )
    pts = []
    for j, ((name, d), t) in enumerate(zip(b['moons'], moon_angles.get(idx, []))):
        # 【衛星軌道距離】22 為基本外移量，交替增加 18 形成兩層衛星分布。
        orbit = outer + 22 + (j % 2) * 18
        mx = x + orbit * math.cos(t)
        my = y + orbit * math.sin(t) * 0.78
        # 【衛星尺寸】3 為最小基礎半徑；冪次 .38 壓縮大小差，6 控制變化幅度。
        mr = 3 + 6 * (d / 5262.4) ** 0.38
        line(polar(x, y, r * 0.87, t), (mx, my), c, 0.6, 0.6)
        circ(mx, my, mr + 3, c, 0.36, 0.5)
        circ(mx, my, mr, c, 0.85, 0.6)
        circ(mx + mr * 0.12, my, mr * 0.72, c, 0.35, 0.45)
        circ(mx, my, 1, c, 0.9, 0, c)
        # Labels outside circles; above for the northern hemisphere.
        text(
            min(1540, max(60, mx)),
            my + mr + 12 if math.sin(t) > 0 else my - mr - 7,
            f'm["{name}"]',
            c,
            8.4,
        )
        pts.append((mx, my))
    for j in range(len(pts) - 1):
        if j % 3 != 1:
            line(pts[j], pts[j + 1], c, 0.35, 0.5)
    s.append('</g>')

# 【圖層開始】code-annotations；本段後續元素依加入順序覆蓋在先前圖層之上。
s.append('<g id="code-annotations">')
text(55, 62, 'layout = REFERENCE_IMAGE;', size=12, anchor='start')
text(55, 84, 'p = ref_xy * (1600.0/1536.0);', size=11, anchor='start')
text(55, 106, 'nebula_hue = fract(body_hue + 0.5);', size=10, anchor='start', op=0.55)
text(1090, 64, 'VIS = sample(450,550,650);', size=12, anchor='start')
text(1090, 86, 'phi = -PI/2 + (lambda_VIS-550)*PI/100;', size=10.5, anchor='start')
text(1090, 108, 'q = 0.23+0.36*(1-chroma);', size=11, anchor='start')
text(465, 55, 'r = reference_radius * (25.0/24.0);', size=11, anchor='start')
text(
    465, 77, 'mu = dot(NIR,vec4(.85,1.25,1.65,2.20))/sum(NIR);', size=10, anchor='start'
)
text(465, 99, 'edges = trace(reference_nodes);', size=10, anchor='start')
text(1240, 812, 'spectra = QUALITATIVE_MODEL;', size=10.5, anchor='start')
text(1240, 834, 'moons = SELECTED_MAJOR;', size=10.5, anchor='start')
text(1240, 856, 'canvas = vec2(3840,2160);', size=10.5, anchor='start')
s.append('</g>')
flush_labels()
s.append('</svg>')
# 【輸出組合】將前面建立的 SVG 元素串接，再用 resvg_py 轉為 PNG。
svg = ''.join(s)
(OUT / 'Planetary_Grimoire.svg').write_text(svg, encoding='utf-8')
# 【點陣輸出】從同一份 SVG 渲染 PNG，確保幾何與文字對應。
png = resvg_py.svg_to_bytes(svg_string=svg)
(OUT / 'Planetary_Grimoire.png').write_bytes(png)
Image.open(io.BytesIO(png)).resize((1600, 900), Image.Resampling.LANCZOS).save(
    WORK / 'orbital_preview.png'
)
print('3840x2160 orbital composition exported; PNG/SVG saved in project outputs.')
