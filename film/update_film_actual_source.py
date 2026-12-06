"""使用專案中的真實原始碼替換影片程式碼欄，保留已驗證的構築動畫。"""

from pathlib import Path
import hashlib
import json
import math
import subprocess
import textwrap
import time

import imageio_ffmpeg
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/galaxy_world_film/actual_source"
OUT.mkdir(parents=True, exist_ok=True)
DESKTOP = ROOT / "projects"
INPUT = DESKTOP / "Galaxy_World_Magic_Circle_Art.mp4"
from film_config import AUDIO

DURATION = sf.info(AUDIO).duration
SPAN = DURATION / 5
STAGE = (SPAN - 3) / 3
FPS = 30
FONT = "C:/Windows/Fonts/consola.ttf"
fonts = {s: ImageFont.truetype(FONT, s) for s in [14, 16, 17, 18, 20]}
projects = [
    ("original-reference", "design_orbital_dense.py", (166, 222, 230)),
    ("sidereal-atlas", "create_cosmos.py", (138, 211, 245)),
    ("tree-of-life", "create_tree_of_life.py", (235, 207, 144)),
    ("orbital-station", "create_orbital_station.py", (123, 221, 224)),
    ("planetary-grimoire", "create_orbital_planetary.py", (195, 170, 243)),
]
manifest = []


def excerpt(project, filename, start, end, label, begin, finish):
    p = DESKTOP / projects[project][0] / filename
    lines = p.read_text(encoding="utf-8").splitlines()
    # 以實際程式碼片段定位，不硬編原始行號；僅排除說明註解及空行。
    a = next(i for i, l in enumerate(lines) if l.strip().startswith(start))
    if isinstance(end, int):
        b = a + end
    else:
        b = next(
            i + 1 for i in range(a, len(lines)) if lines[i].strip().startswith(end)
        )
    selected = [
        (i + 1, l)
        for i, l in enumerate(lines[a:b], a)
        if l.strip() and not l.lstrip().startswith(("#", "//"))
    ]
    indent = min(len(l) - len(l.lstrip()) for _, l in selected)
    rows = []
    for number, line in selected:
        original = line[indent:]
        # 長行只做視覺換行；不改公式、變數、數值或函式名稱。
        wrapped = textwrap.wrap(
            original,
            width=43,
            subsequent_indent="  ",
            replace_whitespace=False,
            drop_whitespace=True,
            break_long_words=True,
            break_on_hyphens=False,
        ) or [""]
        for j, part in enumerate(wrapped):
            rows.append((str(number) if j == 0 else "·", part))
    result = dict(
        project=project,
        file=filename,
        label=label,
        begin=begin,
        finish=finish,
        rows=rows,
        first=a + 1,
        last=b,
        source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
        source_lines=selected,
    )
    manifest.append({k: v for k, v in result.items() if k != "rows"})
    return result


schedule = []
for k, (_, py, _) in enumerate(projects):
    E = lambda f, a, b, l, x, y: excerpt(k, f, a, b, l, x, y)
    if k == 0:
        blocks = [
            E(py, "def arc(", "dash=dash,", "CIRCULAR ORBITS / arc()", 0, STAGE),
            E(
                py,
                "for n, k, r in",
                6,
                "SEVEN-POINT + FIVE-POINT SEALS",
                STAGE,
                2 * STAGE,
            ),
            E(
                py,
                "for indexes in [",
                10,
                "SHARED NODES / STRAIGHT NETWORK",
                2 * STAGE,
                SPAN,
            ),
        ]
    elif k == 1:
        blocks = [
            E(
                "background.glsl",
                "float phase =",
                "float cloud =",
                "SPIRAL NEBULA / GLSL SOURCE",
                0,
                2.6,
            ),
            E(
                py,
                "for r, op, sw in [",
                "circle(cx, cy, r, op, sw)",
                "CONCENTRIC SEAL / RADIUS + INK",
                2.6,
                STAGE,
            ),
            E(
                py,
                "for n, step, r, rot in [",
                "path(pts, 0.61",
                "INTERLACED SEVEN-POINT STARS",
                STAGE,
                STAGE * 1.55,
            ),
            E(
                py,
                "for phase in [",
                "path(pts, 0.8",
                "STRAIGHT SIX-POINT INNER SEAL",
                STAGE * 1.55,
                2 * STAGE,
            ),
            E(
                py,
                "def periodic_position(",
                5,
                "PERIODIC CONNECTION FUNCTION",
                2 * STAGE,
                2 * STAGE + 3.6,
            ),
            E(
                py,
                "for h in range(N):",
                "line(*start, *end",
                "PERIODIC CIRCUIT / DRAW EDGES",
                2 * STAGE + 3.6,
                SPAN,
            ),
        ]
    elif k == 2:
        blocks = [
            E(
                "background.glsl",
                "float halo =",
                "color =",
                "TREE BACKLIGHT / GLSL SOURCE",
                0,
                2.6,
            ),
            E(
                py,
                "for r, op, sw in [",
                "circ(cx, cy, r, op, sw)",
                "CENTRAL LIFE-SEAL RINGS",
                2.6,
                STAGE,
            ),
            E(
                py,
                "for radius, opacity, width in",
                "path(vertices, opacity",
                "PRIMARY PENTAGRAM / FIVE VERTICES",
                STAGE,
                2 * STAGE,
            ),
            E(
                py,
                "for i, j in life_edges:",
                "minor =",
                "LIFE TREE / NODE-TO-NODE BRANCHES",
                2 * STAGE,
                2 * STAGE + 4.3,
            ),
            E(
                py,
                "minor = (i, j) in secondary_edges",
                "gold if i == 0",
                "PRIMARY + SECONDARY EDGE STYLES",
                2 * STAGE + 4.3,
                SPAN,
            ),
        ]
    elif k == 3:
        blocks = [
            E(
                "background.glsl",
                "float halo =",
                "color =",
                "STATION AMBIENT LIGHT / GLSL",
                0,
                2.6,
            ),
            E(
                py,
                "def project(",
                7,
                "PERSPECTIVE / PROJECTED ORBITS",
                2.6,
                STAGE * 0.67,
            ),
            E(py, "for z in [-64", 3, "LAYERED CYLINDRICAL DECK", STAGE * 0.67, STAGE),
            E(
                py,
                "for offset, step in",
                "pts_path(points",
                "EIGHT-POINT DECK GEOMETRY",
                STAGE,
                STAGE * 1.55,
            ),
            E(
                py,
                "opacity = decay(root + span",
                "points = [P(root",
                "SOLAR WINGS / STRUCTURAL PANELS",
                STAGE * 1.55,
                2 * STAGE,
            ),
            E(
                py,
                "for i in range(48):",
                "line(a, b,",
                "DECK COLUMNS / VERTICAL CONNECTIONS",
                2 * STAGE,
                2 * STAGE + 3.5,
            ),
            E(
                py,
                "distance = np.linalg.norm(chosen[i] - target)",
                "station_links.append",
                "STAR-TO-STATION DOCKING LINKS",
                2 * STAGE + 3.5,
                SPAN,
            ),
        ]
    else:
        blocks = [
            E(
                "background.glsl",
                "float reach =",
                "localColor +=",
                "LOCAL COMPLEMENTARY NEBULA / GLSL",
                0,
                2.6,
            ),
            E(
                py,
                "for b, (x, y, r) in zip",
                "b['outer_radius'] =",
                "PLANET POSITION + RADIUS MAPPING",
                2.6,
                STAGE,
            ),
            E(
                py,
                "pent(x, y, r * 0.34",
                2,
                "SOLAR SEAL / CENTRAL PENTAGRAM",
                STAGE,
                STAGE * 1.55,
            ),
            E(
                py,
                "elif body == 'Jupiter':",
                "circ(x, y, r * 0.40",
                "JUPITER / SEVEN-NODE CHORDS",
                STAGE * 1.55,
                2 * STAGE,
            ),
            E(
                py,
                "for i, j in ref_edges:",
                4,
                "REFERENCE CONSTELLATION NETWORK",
                2 * STAGE,
                2 * STAGE + 3.5,
            ),
            E(
                py,
                "orbit = outer + 22",
                "circ(mx, my, mr,",
                "MOON ORBITS / PLANET CONNECTIONS",
                2 * STAGE + 3.5,
                SPAN,
            ),
        ]
    schedule.append(blocks)


def draw_source(image, index):
    t = index / FPS
    k = min(4, int(t / SPAN))
    local = t - k * SPAN
    block = next(
        (b for b in schedule[k] if b["begin"] <= local < b["finish"]), schedule[k][-1]
    )
    accent = projects[k][2]
    draw = ImageDraw.Draw(image)
    # 只替換程式碼欄與區塊標題；保留上一版從零生成的原始幾何動畫。
    draw.rectangle((22, 122, 548, 785), fill=(5, 10, 18))
    draw.rectangle((550, 116, 1910, 163), fill=(5, 10, 18))
    for xx in range(48, 549, 48):
        draw.line((xx, 122, xx, 785), fill=(9, 17, 27))
    for yy in range(144, 786, 48):
        draw.line((22, yy, 548, yy), fill=(9, 17, 27))
    draw.text((42, 145), block["file"], font=fonts[18], fill=(165, 187, 204))
    draw.text((565, 128), "// " + block["label"], font=fonts[20], fill=accent)
    draw.line((42, 181, 523, 181), fill=tuple(int(c * 0.3) for c in accent), width=1)
    rows = block["rows"]
    page_size = 17
    pages = math.ceil(len(rows) / page_size)
    progress = max(
        0, min(0.999999, (local - block["begin"]) / (block["finish"] - block["begin"]))
    )
    page = min(pages - 1, int(progress * pages))
    visible = rows[page * page_size : (page + 1) * page_size]
    active = min(len(visible) - 1, int((progress * pages - page) * len(visible)))
    # 程式碼以完整原文顯示，活動行隨該區塊的生成時間推進；不打斷可讀公式。
    for j, (number, line) in enumerate(visible):
        yy = 213 + j * 25
        if j == active:
            draw.rectangle((79, yy - 3, 531, yy + 22), fill=(20, 36, 49))
        draw.text((31, yy), number.rjust(3), font=fonts[16], fill=(87, 112, 134))
        draw.text(
            (83, yy),
            line,
            font=fonts[17],
            fill=accent if j == active else (198, 212, 222),
        )
    draw.line((42, 658, 523, 658), fill=tuple(int(c * 0.25) for c in accent), width=1)
    draw.text(
        (42, 679),
        f'source lines {block["first"]}-{block["last"]}',
        font=fonts[18],
        fill=accent,
    )
    draw.text(
        (42, 710), "// verbatim project source", font=fonts[17], fill=(134, 157, 178)
    )
    note = (
        "// GLSL background + saved Adobe grade"
        if block["file"].endswith("glsl")
        else "// Python geometry / original parameters"
    )
    draw.text((42, 738), note, font=fonts[16], fill=(134, 157, 178))
    if pages > 1:
        draw.text((452, 683), f"{page+1}/{pages}", font=fonts[16], fill=(130, 151, 169))
    fade = min(max(0, local / 0.65), max(0, (SPAN - local) / 0.65))
    if fade < 1:
        for box in [(22, 122, 549, 786), (550, 116, 1911, 164)]:
            region = image.crop(box)
            image.paste(
                Image.blend(Image.new("RGB", region.size, (5, 10, 18)), region, fade),
                box[:2],
            )
    return image


if __name__ == "__main__":
    (OUT / "source_mapping.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    # 所有展示行都直接來自硬碟原始碼；保存 SHA-256 與行號供查核。
    assert len({tuple((n, l) for n, l in b["source_lines"]) for b in manifest}) == len(
        manifest
    )
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    target = OUT / "Galaxy_World_Magic_Circle_Art.mp4"
    decoder = subprocess.Popen(
        [
            ff,
            "-v",
            "error",
            "-threads",
            "2",
            "-i",
            str(INPUT),
            "-map",
            "0:v:0",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    log = (OUT / "encode.log").open("w", encoding="utf-8")
    encoder = subprocess.Popen(
        [
            ff,
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1920x1080",
            "-r",
            "30",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-preset",
            "fast",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(target),
        ],
        stdin=subprocess.PIPE,
        stderr=log,
    )
    size = 1920 * 1080 * 3
    i = 0
    start = time.time()
    checks = {
        round((k * SPAN + local) * FPS): f"chapter_{k+1}_{local}.jpg"
        for k in range(5)
        for local in [1.6, 5.5, 11, 20, 24]
    }
    try:
        while True:
            data = decoder.stdout.read(size)
            if not data:
                break
            if len(data) != size:
                raise RuntimeError("Incomplete decoded frame")
            image = draw_source(Image.frombytes("RGB", (1920, 1080), data), i)
            if i in checks:
                image.save(OUT / checks[i], quality=94)
            encoder.stdin.write(image.tobytes())
            i += 1
            if i % 600 == 0:
                print(f"{i} frames; {time.time()-start:.1f}s", flush=True)
    finally:
        encoder.stdin.close()
    assert decoder.wait() == 0, decoder.stderr.read()
    assert encoder.wait() == 0
    log.close()
    assert i == 3972, i
    print(f"Complete: {i} frames, {len(manifest)} unique source excerpts.", flush=True)
