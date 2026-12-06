"""非生成式作品導覽動畫：原始成圖、真實幾何參數及音訊能量連動。"""

from pathlib import Path
import ast
import io
import json
import math
import subprocess
import sys
import tokenize

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/galaxy_world_film"
OUT.mkdir(parents=True, exist_ok=True)
from film_config import AUDIO

PROJECTS = ROOT / "projects"
W, H, FPS = 1920, 1080, 30
X, Y, PW, PH = 565, 170, 1315, 740
FONT = Path("C:/Windows/Fonts/consola.ttf")
fonts = {n: ImageFont.truetype(str(FONT), n) for n in [15, 18, 20, 22, 26, 30, 40]}
audio, sr = sf.read(AUDIO, dtype="float32", always_2d=True)
DURATION = len(audio) / sr
NFRAMES = math.ceil(DURATION * FPS)
mono = np.mean(audio, axis=1)
chunk = sr // FPS
energy = np.array(
    [np.sqrt(np.mean(mono[i : i + chunk] ** 2)) for i in range(0, len(mono), chunk)]
)
energy = np.convolve(energy, np.ones(5) / 5, mode="same")
energy = np.clip(energy / max(np.percentile(energy, 95), 1e-5), 0, 1)
TAU = math.tau


def literal(source, key):
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == key for t in node.targets
        ):
            try:
                return ast.literal_eval(node.value)
            except (ValueError, TypeError):
                continue
    raise ValueError(key)


def circle(cx, cy, r, start=0, end=TAU, n=180):
    return [
        (cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(start, end, n)
    ]


def star(cx, cy, r, sides=5, step=2, phase=-math.pi / 2):
    return [
        (
            cx + r * math.cos(phase + TAU * (k * step % sides) / sides),
            cy + r * math.sin(phase + TAU * (k * step % sides) / sides),
        )
        for k in range(sides + 1)
    ]


def project(x, y, z=0):
    tilt, roll = math.radians(53), math.radians(-19)
    yy = y * math.cos(tilt) - z * math.sin(tilt)
    depth = y * math.sin(tilt) + z * math.cos(tilt)
    xx = x * math.cos(roll) - yy * math.sin(roll)
    yy = x * math.sin(roll) + yy * math.cos(roll)
    scale = 1400 / (1400 + depth)
    return 800 + xx * scale, 440 + yy * scale


specs = [
    (
        "original-reference",
        "Arcadia_orbital_dense",
        "design_orbital_dense.py",
        (1280, 720),
        (166, 222, 230),
    ),
    (
        "sidereal-atlas",
        "Sidereal_Atlas",
        "create_cosmos.py",
        (1600, 900),
        (138, 211, 245),
    ),
    (
        "tree-of-life",
        "Tree_of_Life",
        "create_tree_of_life.py",
        (1600, 900),
        (235, 207, 144),
    ),
    (
        "orbital-station",
        "Orbital_Station",
        "create_orbital_station.py",
        (1600, 900),
        (123, 221, 224),
    ),
    (
        "planetary-grimoire",
        "Planetary_Grimoire",
        "create_orbital_planetary.py",
        (1600, 900),
        (195, 170, 243),
    ),
]
scenes = []
for slug, stem, script, dims, accent in specs:
    source = (PROJECTS / slug / script).read_text(encoding="utf-8")
    art = (
        Image.open(PROJECTS / slug / "samples" / f"{stem}.png")
        .convert("RGB")
        .resize((PW, PH), Image.Resampling.LANCZOS)
    )
    stages = []
    if slug == "original-reference":
        nodes = literal(source, "nodes")
        stages = [
            (
                "orbit / polar geometry",
                "cx, cy = 486, 409\nfor r in [222, 215, 208, 190]:\n    arc(cx, cy, r)\n\np = (cx + r*cos(t),\n     cy + r*sin(t))",
                [circle(486, 409, r) for r in [222, 215, 208, 190]],
            ),
            (
                "star / discrete steps",
                "for n, k, r in [\n    (7, 2, 180),\n    (5, 2, 126)\n]:\n    theta = TAU * ((j*k)%n)/n\n    path(vertices, close=True)",
                [star(486, 409, 180, 7, 2, -0.8), star(486, 409, 126, 5, 2, -0.8)],
            ),
            (
                "graph / intersection network",
                "nodes = [(96,149), (278,94),\n         (486,409), ...]\n\nfor indices in circuits:\n    path([nodes[i]\n          for i in indices])",
                [
                    [nodes[i] for i in ids]
                    for ids in [
                        (0, 1, 3, 4, 6, 7, 9, 10, 0),
                        (1, 2, 4, 5, 6),
                        (10, 2, 7),
                        (3, 2, 9),
                    ]
                ],
            ),
        ]
    elif slug == "sidereal-atlas":
        nodes = literal(source, "nodes")
        order = sorted(
            range(len(nodes)),
            key=lambda i: math.atan2(nodes[i][1] - 440, nodes[i][0] - 800),
        )
        order = [order[(2 * k) % len(nodes)] for k in range(len(nodes))]
        stages = [
            (
                "seal / nested straight stars",
                "cx, cy = 385, 455\nfor n, step, r in [\n    (7, 3, 226), (7, 2, 226)\n]:\n    theta = TAU*(i*step%n)/n\n    path(vertices, close=True)",
                [
                    star(385, 455, 226, 7, 3),
                    star(385, 455, 226, 7, 2),
                    circle(385, 455, 279),
                ],
            ),
            (
                "period / woven connections",
                "u = (t % TAU) * N / TAU\ni = floor(u)\nf = u - i\np = (1-f)*ring[i] + \\\n    f*ring[(i+1)%N]\n\nP(t + TAU) == P(t)",
                [
                    [nodes[order[i]][:2], nodes[order[(i + 1) % len(nodes)]][:2]]
                    for i in range(len(nodes))
                ],
            ),
            (
                "GLSL / spiral phase",
                "float phase = t*2.\n  - 8.*log(r+.055) + n*2.7;\nfloat arm = pow(\n  .5 + .5*cos(phase), 5.);\nfloat core = exp(-r*35.);",
                [
                    [
                        (
                            918
                            + r * math.cos(t) * math.cos(-0.38)
                            - r * 0.46 * math.sin(t) * math.sin(-0.38),
                            441
                            + r * math.cos(t) * math.sin(-0.38)
                            + r * 0.46 * math.sin(t) * math.cos(-0.38),
                        )
                        for r in np.linspace(5, 700, 250)
                        for t in [4 * math.log(r / 140 + 0.15) + phase]
                    ]
                    for phase in [0, math.pi]
                ],
            ),
        ]
    elif slug == "tree-of-life":
        nodes = literal(source, "life_nodes")
        edges = literal(source, "life_edges")
        secondary = literal(source, "secondary_edges")
        stages = [
            (
                "core / pentagram",
                "for radius in [237, 230]:\n    theta = -PI/2 + \\\n        TAU*((k*2)%5)/5\n    path(vertices, gold,\n         close=True)",
                [star(800, 450, r) for r in [237, 230]],
            ),
            (
                "life / primary graph",
                "life_nodes = [\n    (800,260,30),\n    (690,325,29), ...\n]\nfor i, j in life_edges:\n    line(node[i], node[j])",
                [[nodes[i][:2], nodes[j][:2]] for i, j in edges],
            ),
            (
                "branches / secondary graph",
                "life_edges += secondary_edges\nminor = (i,j) in secondary_edges\nwidth = .55 if minor else .85\n\nfor x,y,r in life_nodes:\n    circ(x,y,r)",
                [[nodes[i][:2], nodes[j][:2]] for i, j in secondary]
                + [circle(x, y, r, n=60) for x, y, r in nodes],
            ),
        ]
    elif slug == "orbital-station":
        stages = [
            (
                "projection / tilted deck",
                "tilt = radians(53)\nroll = radians(-19)\nscale = 1400/(1400+depth)\n\nfor z in [-64,-55,-12,0]:\n    ring(246, z)",
                [
                    [project(*p, z) for p in circle(0, 0, 246)]
                    for z in [-64, -55, -12, 0]
                ],
            ),
            (
                "decay / orbital field",
                "def decay(r):\n    return exp(-r/490)\n\nfor r in [340,460,590,760]:\n    ring(r, opacity=decay(r))",
                [[project(*p) for p in circle(0, 0, r)] for r in [340, 460, 590, 760]],
            ),
            (
                "structure / elevated core",
                "for r,z in [(20,0),\n            (20,70),(12,105)]:\n    ring(r,z)\nline((0,0,70),(0,0,142))\n\nP = exp(-distance/240)",
                [
                    [project(*p, z) for p in circle(0, 0, r)]
                    for r, z in [(20, 0), (20, 70), (12, 105)]
                ]
                + [
                    [
                        project(20 * math.cos(t), 20 * math.sin(t), 0),
                        project(20 * math.cos(t), 20 * math.sin(t), 70),
                    ]
                    for t in np.linspace(0, TAU, 8, endpoint=False)
                ]
                + [[project(0, 0, 70), project(0, 0, 142)]],
            ),
        ]
    else:
        layout = literal(source, "layout")
        nodes = [(x * 25 / 24, y * 25 / 24) for x, y in literal(source, "nodes")]
        edges = literal(source, "ref_edges")
        stages = [
            (
                "layout / reference orbits",
                "for body,(x,y,r) in layout:\n    body.x = x * 25/24\n    body.y = y * 25/24\n    body.radius = r * 25/24\n\n# reference-based composition",
                [circle(x * 25 / 24, y * 25 / 24, r * 25 / 24) for x, y, r in layout],
            ),
            (
                "graph / shared constellation",
                "for i,j in ref_edges:\n    line(nodes[i], nodes[j])\n\nfor moon in body.moons:\n    p = center + orbit(t)\n    line(body, p)",
                [[nodes[i], nodes[j]] for i, j in edges],
            ),
            (
                "GLSL / complementary light",
                "hue = fract(body_hue + .5)\nreach = 150. + radius*.65\nweight = exp(-pow(d/reach,2.))\n\nlocalColor += complement*w\nlocalColor /= weightSum",
                [
                    circle(x * 25 / 24, y * 25 / 24, r * 25 / 24 * 1.23)
                    for x, y, r in layout
                ],
            ),
        ]
    scenes.append(
        dict(
            slug=slug,
            stem=stem,
            script=script,
            art=art,
            dims=dims,
            accent=accent,
            stages=stages,
        )
    )


def ease(v):
    v = max(0, min(1, v))
    return v * v * (3 - 2 * v)


def screen(points, dims):
    return [(X + x / dims[0] * PW, Y + y / dims[1] * PH) for x, y in points]


def draw_trace(draw, points, progress, col, width=2):
    if progress <= 0 or len(points) < 2:
        return None
    distances = [math.dist(a, b) for a, b in zip(points, points[1:])]
    target = sum(distances) * min(1, progress)
    result = [points[0]]
    for a, b, d in zip(points, points[1:], distances):
        if target >= d:
            result.append(b)
            target -= d
        else:
            q = target / max(d, 1e-8)
            result.append((a[0] + q * (b[0] - a[0]), a[1] + q * (b[1] - a[1])))
            break
    if len(result) > 1:
        draw.line(result, fill=col, width=width, joint="curve")
    return result[-1]


def frame(index, animated_art=None, show_overlay=True, stage_progress=None):
    t = index / FPS
    scene_i = min(4, int(t / DURATION * 5))
    scene = scenes[scene_i]
    local = t - scene_i * DURATION / 5
    span = DURATION / 5
    stage_i = min(2, int(local / (span / 3)))
    phase = (local - stage_i * span / 3) / (span / 3)
    if stage_progress is not None:
        phase = stage_progress
    label, code, paths = scene["stages"][stage_i]
    amp = float(energy[min(index, len(energy) - 1)])
    accent = scene["accent"]
    dim = tuple(int(c * 0.28) for c in accent)
    canvas = Image.new("RGB", (W, H), (5, 10, 18))
    draw = ImageDraw.Draw(canvas)
    for xx in range(0, W, 48):
        draw.line((xx, 0, xx, H), fill=(9, 17, 27))
    for yy in range(0, H, 48):
        draw.line((0, yy, W, yy), fill=(9, 17, 27))
    # 幾何構圖保持原比例；動畫覆在原成圖上，不把作品裁成局部。
    if animated_art is None:
        shade = Image.new("RGB", (PW, PH), (4, 9, 16))
        canvas.paste(Image.blend(scene["art"], shade, 0.20), (X, Y))
    else:
        canvas.paste(animated_art, (X, Y))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((X - 1, Y - 1, X + PW, Y + PH), outline=dim, width=1)
    draw.text((42, 30), "MAGIC CIRCLE ART", font=fonts[18], fill=accent)
    draw.text(
        (42, 61),
        f'0{scene_i+1} / {scene["stem"]}',
        font=fonts[40],
        fill=(224, 234, 241),
    )
    draw.text((X, 126), f"// {label}", font=fonts[20], fill=accent)
    draw.text((42, 146), scene["script"], font=fonts[18], fill=(150, 168, 185))
    draw.line((42, 180, 520, 180), fill=dim, width=1)
    # 程式碼逐行顯現；高亮行與右側描線進度同步。
    lines = code.splitlines()
    reveal = ease(phase / 0.55)
    active = min(len(lines) - 1, int(reveal * len(lines)))
    for j, line in enumerate(lines):
        yy = 218 + j * 35
        draw.text((42, yy), f"{j+1:02d}", font=fonts[18], fill=(62, 83, 101))
        amount = max(0, min(1, reveal * len(lines) - j))
        if amount > 0:
            if j == active:
                draw.rectangle((78, yy - 4, 523, yy + 28), fill=(18, 32, 45))
            color = accent if j == active else (184, 201, 213)
            draw.text(
                (87, yy),
                line[: math.ceil(len(line) * amount)],
                font=fonts[20],
                fill=color,
            )
    draw.text((43, 565), "// live geometry", font=fonts[18], fill=accent)
    draw.text(
        (43, 597), f"progress = {reveal:.3f}", font=fonts[20], fill=(162, 184, 198)
    )
    draw.text((43, 628), f"energy   = {amp:.3f}", font=fonts[20], fill=(162, 184, 198))
    draw.text(
        (43, 659), f"phase    = {local:.2f}", font=fonts[20], fill=(162, 184, 198)
    )
    draw.text(
        (43, 710),
        (
            "// highlighted paths correspond"
            if show_overlay
            else "// source geometry grows from zero"
        ),
        font=fonts[18],
        fill=(105, 129, 149),
    )
    draw.text(
        (43, 737),
        (
            "// to the code being evaluated"
            if show_overlay
            else "// rotate -> unfold -> connect"
        ),
        font=fonts[18],
        fill=(105, 129, 149),
    )
    layer = Image.new("RGBA", (W, H))
    ld = ImageDraw.Draw(layer)
    tip = None
    for j, path in enumerate(paths if show_overlay else []):
        progress = max(0, min(1, reveal * len(paths) - j))
        coords = screen(path, scene["dims"])
        end = draw_trace(
            ld, coords, progress, (*accent, int(150 + 90 * amp)), 2 + int(amp > 0.72)
        )
        if end is not None:
            tip = end
        if progress > 0:
            pos = coords[
                min(len(coords) - 1, int(((t * 0.12 + j * 0.13) % 1) * len(coords)))
            ]
            ld.ellipse(
                (pos[0] - 2, pos[1] - 2, pos[0] + 2, pos[1] + 2), fill=(*accent, 220)
            )
    # 限制描線在作品框內，避免超大軌道遮住程式碼。
    crop = layer.crop((X, Y, X + PW, Y + PH))
    canvas.paste(crop, (X, Y), crop)
    draw = ImageDraw.Draw(canvas)
    if tip and X < tip[0] < X + PW and Y < tip[1] < Y + PH:
        anchor = (510, 234 + active * 35)
        draw.line([anchor, (543, anchor[1]), (X, tip[1]), tip], fill=dim, width=1)
        draw.ellipse(
            (tip[0] - 5, tip[1] - 5, tip[0] + 5, tip[1] + 5), outline=accent, width=2
        )
    # 小型音樂波形只作節奏回饋，不遮蔽主畫面。
    for k in range(85):
        e = energy[max(0, min(len(energy) - 1, index - 42 + k))]
        xx = 45 + k * 5
        hh = 3 + e * 46
        draw.line(
            (xx, 865 - hh, xx, 865 + hh), fill=accent if k == 42 else dim, width=2
        )
    draw.text(
        (42, 958), 'audio = "Galaxy World.wav"', font=fonts[20], fill=(171, 188, 203)
    )
    draw.text(
        (X, 958),
        "Python geometry  /  GLSL light  /  SVG composition",
        font=fonts[18],
        fill=(128, 153, 175),
    )
    for j in range(5):
        xx = 42 + j * 371
        draw.line((xx, 1022, xx + 352, 1022), fill=(30, 44, 58), width=3)
        amount = max(0, min(1, t / (DURATION / 5) - j))
        if amount:
            draw.line((xx, 1022, xx + 352 * amount, 1022), fill=accent, width=3)
    draw.text(
        (1720, 34),
        f"{int(t)//60:02d}:{int(t)%60:02d} / 02:12",
        font=fonts[18],
        fill=(140, 163, 183),
    )
    # 分章短暫淡出／淡入，避免完整曲目被片頭片尾延長。
    fade = min(
        ease(local / 0.65),
        ease((span - local) / 0.65),
        ease(t / 1.4),
        ease((DURATION - t) / 1.5),
    )
    if fade < 1:
        canvas = Image.blend(Image.new("RGB", (W, H), (5, 10, 18)), canvas, fade)
    return canvas


if __name__ == "__main__":
    for i in range(5):
        frame(int((i + 0.47) * DURATION / 5 * FPS)).save(
            OUT / f"check_{i+1}.jpg", quality=94
        )
    if "--preview" in sys.argv:
        print("Preview frames saved")
        sys.exit()
    encoder = imageio_ffmpeg.get_ffmpeg_exe()
    target = OUT / "Galaxy_World_animation_silent.mp4"
    cmd = [
        encoder,
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(target),
    ]
    with (OUT / "render.log").open("w") as log:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log)
        try:
            for i in range(NFRAMES):
                proc.stdin.write(frame(i).tobytes())
                if i % 300 == 0:
                    print(f"{i}/{NFRAMES} frames", flush=True)
        finally:
            proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("Encoder failed; inspect render.log")
    (OUT / "manifest.json").write_text(
        json.dumps(
            {
                "audio": str(AUDIO),
                "audio_duration": DURATION,
                "frames": NFRAMES,
                "fps": FPS,
                "size": [W, H],
                "chapters": [
                    {
                        "project": s["slug"],
                        "start": i * DURATION / 5,
                        "end": (i + 1) * DURATION / 5,
                    }
                    for i, s in enumerate(scenes)
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(str(target), flush=True)
