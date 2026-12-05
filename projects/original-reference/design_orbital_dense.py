# 【修改導覽】構圖看圓心／半徑／節點列表；線條看寬度與透明度；顏色看色碼及背景來源。
# 【座標】畫面 y 向下；除另有註明外角度為弧度。註記文字不一定隨參數自動更新。

from pathlib import Path

# 【路徑】以本檔所在資料夾定位素材，不依賴目前終端機位置。
ROOT = Path(__file__).resolve().parent
# 【輸出】PNG、SVG 與預覽寫入 outputs；啟動器會先建立目錄。
OUT = ROOT / 'outputs'
OUT.mkdir(exist_ok=True)
FONT_DIR = Path(__import__('os').environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
from pathlib import Path
import math, html, random
import resvg_py

P = OUT
E = []


def add(v):
    E.append(v)


# 【折線繪圖】pts 是座標序列；線寬 w/sw、透明度 a/op 與色碼 c/col 決定外觀。
def path(pts, w=0.6, a=0.65, c='#d2d8d9', dash=None):
    # 線條總體加強：1.28 是倍率、0.55 是最小線寬；增大倍率讓所有折線更醒目。
    w = max(0.55, w * 1.28)
    # 透明度加強並限制不超過 1；降低倍率可讓密集區域變淡。
    a = min(1, a * 1.55 + 0.075)
    d = 'M' + ' L'.join(f'{x:.3f},{y:.3f}' for x, y in pts)
    add(
        f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" opacity="{a}"'
        + (f' stroke-dasharray="{dash}"' if dash else '')
        + '/>'
    )


# 【極座標】r 為半徑、t 為弧度角；回傳畫面上的 x,y。
def point(cx, cy, r, t):
    return cx + r * math.cos(t), cy + r * math.sin(t)


# 【圓弧】半徑與起迄角決定弧段；以多個短直線近似曲線。
def arc(cx, cy, r, start=0, end=360, w=0.6, a=0.65, dash=None):
    path(
        [
            point(cx, cy, r, math.radians(start + (end - start) * i / 720))
            for i in range(721)
        ],
        w,
        a,
        dash=dash,
    )


# 【亮點】r 控制光點大小，透明度與色碼控制亮度／色相。
def dot(x, y, r=2, a=0.9):
    add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#e0e3dd" opacity="{a}"/>')


# 【曲線文字】沿累積弧長配置每個字；size/spacing 控制字級與字距。函式內會覆寫 color。
def curvecode(txt, pts, size=8, spacing=1.0, a=0.75, color='#d4dbd9'):
    size *= 1.10
    # 透明度加強並限制不超過 1；降低倍率可讓密集區域變淡。
    a = min(1, a * 1.35 + 0.12)
    color = '#ecf1ed'
    # Lay each glyph on an arc-length sampled analytic path; glyphs follow its tangent.
    lengths = [0.0]
    for p, q in zip(pts, pts[1:]):
        lengths.append(lengths[-1] + math.dist(p, q))
    stride = size * 0.61 * spacing
    total = stride * len(txt)
    if total > lengths[-1]:
        stride = lengths[-1] / (len(txt) + 1)
    idx = 0
    for j, ch in enumerate(txt):
        dist = (j + 0.5) * stride
        while idx < len(pts) - 2 and lengths[idx + 1] < dist:
            idx += 1
        frac = (dist - lengths[idx]) / max(1e-9, lengths[idx + 1] - lengths[idx])
        p, q = pts[idx], pts[idx + 1]
        x = p[0] + (q[0] - p[0]) * frac
        y = p[1] + (q[1] - p[1]) * frac
        deg = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        if ch != ' ':
            add(
                f'<text transform="translate({x:.3f},{y:.3f}) rotate({deg:.3f})" font-family="Consolas" font-size="{size}" fill="{color}" opacity="{a}">{html.escape(ch)}</text>'
            )


# 【圓弧文字】start/end 在此使用度數，內部再轉弧度；r 控制文字與法陣的距離。
def arccode(txt, cx, cy, r, start, end, size=8, a=0.75):
    pts = [
        point(cx, cy, r, math.radians(start + (end - start) * i / 1200))
        for i in range(1201)
    ]
    curvecode(txt, pts, size, a=a)


add(
    '<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="2160" viewBox="0 0 1280 720">'
)
add('<rect width="1280" height="720" fill="#080b0e"/>')
# 【背景大軌道】裁切大圓弧包圍主陣；半徑、線寬與透明度列表決定層級。
# Global orbital hierarchy: large cropped arcs, one detailed focus and tangent satellites.
# 【主構圖】主法陣中心；周邊 nodes 與固定小圓座標不會自動跟隨移動。
cx, cy = 486, 409
for r, w, a in [
    (563, 0.7, 0.7),
    (550, 0.4, 0.42),
    (527, 0.4, 0.28),
    (398, 0.55, 0.48),
    (304, 0.55, 0.40),
]:
    arc(cx, cy, r, w=w, a=a, dash='1 7' if r == 398 else None)
for r, w, a in [
    (222, 0.55, 0.8),
    (215, 1.1, 0.95),
    (208, 0.4, 0.6),
    (190, 0.6, 0.8),
    (180, 0.4, 0.4),
    (126, 0.45, 0.45),
    (58, 0.65, 0.7),
]:
    arc(cx, cy, r, w=w, a=a)
# Nonrectangular networks tie all objects to shared intersection points.
# 【直線骨架】外圍交點座標；下方 indexes 使用零起算索引決定串接順序。
nodes = [
    (96, 149),
    (278, 94),
    (486, 409),
    (801, 88),
    (946, 220),
    (1126, 108),
    (1185, 531),
    (915, 646),
    (720, 598),
    (247, 654),
    (78, 470),
]
# 【骨架連網】每組索引形成連續折線；改索引可改交叉方式而不移動節點。
for indexes in [
    (0, 1, 3, 4, 6, 7, 9, 10, 0),
    (1, 2, 4, 5, 6),
    (10, 2, 7),
    (3, 2, 9),
    (0, 2, 8, 6),
]:
    path([nodes[i] for i in indexes], 0.55, 0.44)
for x, y in nodes:
    dot(x, y, 1.8)
# Mathematical seal: open geometry, deliberately varied densities.
# 【主星形】n=頂點數、k=跳點步長、r=半徑；(5,2) 形成五芒星。
for n, k, r in [(7, 2, 180), (5, 2, 126)]:
    path(
        [point(cx, cy, r, 2 * math.pi * ((j * k) % n) / n - 0.8) for j in range(n + 1)],
        0.6,
        0.52,
    )
# 【主環刻度】96 是分段數；改數量也要同步角度分母，避免刻度只畫半圈。
for i in range(96):
    t = 2 * math.pi * i / 96
    path([point(cx, cy, 210 if i % 4 else 202, t), point(cx, cy, 214, t)], 0.65, 0.75)
for i in range(7):
    t = 2 * math.pi * i / 7 - 0.8
    x, y = point(cx, cy, 180, t)
    arc(x, y, 3, w=0.6, a=0.9)
path(
    [
        (
            cx + 78 * math.cos(t) + 19.5 * math.cos(4 * t),
            cy + 78 * math.sin(t) - 19.5 * math.sin(4 * t),
        )
        for t in [i * math.pi / 540 for i in range(1081)]
    ],
    0.7,
    0.8,
)
dot(cx, cy, 3)
arc(cx, cy, 12, w=0.6, a=0.8)
# Elliptic orbits cross the core at an oblique angle.
# 【斜向橢圓】兩層軌道穿過主陣；300 與 81+shift 為長短軸，a=-.61 是旋轉。
for shift in [0, 11]:
    pts = []
    for i in range(721):
        t = i * math.pi / 360
        x = 300 * math.cos(t)
        y = (81 + shift) * math.sin(t)
        a = -0.61
        pts.append(
            (
                cx + x * math.cos(a) - y * math.sin(a),
                cy + x * math.sin(a) + y * math.cos(a),
            )
        )
    path(pts, 0.45, 0.26)
# 【副陣分布】(x,y,r) 指定圓心與半徑；第二層半徑差形成雙環。
# Satellite circles share tangent points with the network, rather than card-like labels.
for x, y, r in [
    (946, 220, 99),
    (1185, 531, 66),
    (278, 94, 40),
    (78, 470, 26),
    (720, 598, 31),
    (915, 646, 19),
]:
    arc(x, y, r, w=0.7, a=0.78)
    arc(x, y, r - 5, w=0.4, a=0.38)
    dot(x, y, 1.3, 0.55)
for i in range(3):
    arc(946 + 23 * i, 220 - 17 * i, 48 + i * 8, w=0.45, a=0.52)
# 【環繞程式碼】各 arccode 呼叫決定文字所在圓弧；改半徑可拉開與線條的距離。
# All code belongs to curves. No separate text columns, boxes, or prose.
arccode(
    'vec2 orbit(float t, float r) { return r * vec2(cos(t), sin(t)); }',
    cx,
    cy,
    229,
    -163,
    -24,
    8.3,
    0.9,
)
arccode(
    'float phase = atan(z.y, z.x);  float radius = length(z);  return cos(7.0 * phase);',
    cx,
    cy,
    196,
    18,
    174,
    7.1,
    0.8,
)
arccode(
    'for (int k = 0; k < 7; ++k) { field += orbit(TAU * float(k) / 7.0, radius); }',
    cx,
    cy,
    320,
    158,
    287,
    8,
    0.65,
)
arccode(
    'mat2 basis = mat2(cos(t), -sin(t), sin(t), cos(t));  z = basis * (uv - center);',
    cx,
    cy,
    540,
    -86,
    12,
    10,
    0.48,
)
arccode(
    'vec2 z = orbit(t, 4.0) + orbit(-4.0*t, 1.0);', 946, 220, 108, 170, 370, 7.5, 0.8
)
arccode('float trace = exp(-abs(length(p)-r)*144.0);', 1185, 531, 77, 100, 348, 7, 0.8)
# 【左上波形文字】正弦曲線帶著文字穿越空白區；振幅控制上下起伏。
# Flowing code becomes a continuous mathematical trajectory through the upper-left field.
pts = [
    (
        72 + i * 0.67,
        247 - 67 * math.sin(i / 520 * math.pi) + 14 * math.sin(i / 520 * 2 * math.pi),
    )
    for i in range(521)
]
curvecode(
    'vec2 p = mix(origin, orbit(t, r), smoothstep(0.0, 1.0, phase));', pts, 7.1, a=0.6
)
for offset in [10, 14, 20]:
    path([(x, y + offset) for x, y in pts], 0.35, 0.17)
# Dense fine dotted wave interference as a material, not a rectangular code panel.
# 【第一層波紋】j 控制條數；sin 的振幅與相位控制彎曲和交錯，dash 產生點狀質感。
for j in range(37):
    pts = []
    for i in range(102):
        t = i / 101
        x = 680 + t * 304
        y = 385 + j * 3 + 27 * math.sin(t * math.pi * 2 + j * 0.095)
        pts.append((x, y))
    path(pts, 0.48, 0.07 + 0.07 * math.sin(j / 37 * math.pi), dash='0.6 3.7')
# A thin integral-like trajectory carries the final expression into the lower arc.
pts = [
    (777 + i * 0.63, 548 + 28 * math.sin(i / 490 * math.pi) - i * 0.06)
    for i in range(491)
]
curvecode(
    'vec3 light = normalize(normal) * pow(max(dot(n,l),0.0), 8.0);', pts, 7.0, a=0.56
)
# 【十字標記】固定交點加入短水平／垂直線，強化方位感。
# Sparse compass cross marks at structural anchors.
for x, y in [(486, 409), (946, 220), (278, 94), (915, 646)]:
    path([(x - 7, y), (x + 7, y)], 0.4, 0.7)
    path([(x, y - 7), (x, y + 7)], 0.4, 0.7)
# 【小型交疊法陣】多組 (x,y,r) 形成第二層尺度，並接回主環。
# Smaller interlocking rings create a second scale of detail within the network.
for x, y, r in [
    (682, 305, 42),
    (697, 340, 29),
    (655, 269, 55),
    (374, 209, 32),
    (331, 245, 22),
    (579, 604, 26),
    (836, 396, 62),
    (862, 417, 44),
    (1037, 102, 29),
    (1113, 380, 34),
    (157, 634, 46),
]:
    arc(x, y, r, w=0.6, a=0.69)
    arc(x, y, r - 3, w=0.36, a=0.37)
    t = math.atan2(y - cy, x - cx)
    path([point(cx, cy, 222, t), (x, y)], 0.42, 0.31)
    dot(*point(x, y, r, t + 0.8), 1.9, 0.95)
# 【局部環帶】增加短弧與密集環線，起迄角決定保留的缺口。
# Closely spaced perimeter rings and broken inner sweeps echo technical engraving.
for r in [235, 241, 247, 253]:
    arc(cx, cy, r, 8, 151, w=0.38, a=0.48)
for r in [273, 278, 284]:
    arc(cx, cy, r, 194, 303, w=0.46, a=0.5)
for r in [105, 111, 117]:
    arc(cx, cy, r, -72, 148, w=0.4, a=0.47)
for r in [579, 587, 593]:
    arc(cx, cy, r, -80, 70, w=0.55, a=0.55)
# 【畫面邊緣大弧】部分圓心落在畫外，形成裁切式構圖。
# Tangential arcs sweep through the full canvas; endpoints remain tied to nodes.
arc(1185, 531, 294, 126, 294, w=0.75, a=0.68)
arc(1185, 531, 300, 128, 292, w=0.4, a=0.42)
arc(146, 805, 212, 185, 355, w=1.5, a=0.85)
arc(146, 805, 222, 185, 355, w=0.55, a=0.5)
arc(1288, 770, 181, 180, 354, w=2, a=0.85)
# Nested geometric chord system confined to the upper-right orbital field.
# 【右上副法陣】九個起點與偏移終點形成交錯弦線。
for i in range(9):
    t = i * math.pi * 2 / 9
    p = point(946, 220, 93, t)
    q = point(946, 220, 93, t + math.pi * 8 / 9)
    path([p, q], 0.35, 0.25)
# 【副法陣刻度】72 段圓周刻度；半徑差控制每條刻度長度。
for i in range(72):
    t = i * math.pi / 36
    path([point(946, 220, 94, t), point(946, 220, 98 if i % 6 else 102, t)], 0.4, 0.6)
# Dense, wavelike stippling builds a middle-depth layer without a text box.
# 【第二層波紋】密集點狀線帶；降低條數可減少右側視覺密度。
for j in range(60):
    pts = []
    for i in range(156):
        t = i / 155
        x = 720 + 310 * t
        y = 309 + j * 2.1 + 25 * math.sin(t * math.pi * 2 + j * 0.048)
        pts.append((x, y))
    path(pts, 0.42, 0.075 + 0.07 * math.sin(j / 60 * math.pi), dash='0.5 3.2')
# 【副陣程式碼】沿新增小圓與外弧配置標記。
# Code follows newly added secondary circular paths.
arccode(
    'float density = exp(-dot(p,p)); vec2 q = normalize(p) * radius;',
    836,
    396,
    72,
    178,
    367,
    7.0,
    0.78,
)
arccode('z = mat2(c,-s,s,c) * z; return length(z);', 157, 634, 54, 173, 353, 7.0, 0.82)
arccode(
    'float theta = TAU * fract(time * speed); field += sin(theta);',
    cx,
    cy,
    260,
    10,
    125,
    7.6,
    0.85,
)
arccode(
    'vec2 normal = vec2(-tangent.y, tangent.x);', 1185, 531, 307, 204, 274, 8.0, 0.78
)
# 【前景亮點】在少數交點加入實心圓；半徑不要太大以免壓過線條。
# Pin-sized solid nodes mark selected intersections and set foreground contrast.
for x, y, r in [
    (278, 94, 3),
    (801, 88, 4),
    (1126, 108, 3),
    (1185, 531, 3),
    (247, 654, 3),
    (655, 214, 2),
    (579, 630, 3),
    (157, 588, 3),
]:
    dot(x, y, r, 1)
add('</svg>')
# 【輸出組合】將前面建立的 SVG 元素串接，再用 resvg_py 轉為 PNG。
svg = ''.join(E)
# 【成品】輸出 4K 圖與獨立小預覽；背景與圖樣均由向量幾何構成。
out = OUT / 'Arcadia_orbital_dense'
out.with_suffix('.svg').write_text(svg, encoding='utf-8')
fonts = [str(FONT_DIR / 'consola.ttf')]
out.with_suffix('.png').write_bytes(
    resvg_py.svg_to_bytes(
        svg_string=svg,
        width=3840,
        height=2160,
        font_files=[f for f in fonts if Path(f).is_file()],
    )
)
(P / 'orbital_code_dense_preview.png').write_bytes(
    resvg_py.svg_to_bytes(
        svg_string=svg,
        width=1536,
        height=864,
        font_files=[f for f in fonts if Path(f).is_file()],
    )
)
print(out)
