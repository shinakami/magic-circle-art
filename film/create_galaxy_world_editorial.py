"""作品集影片：原始 SVG 逐筆構築、實際 GLSL 動態、分區真實程式碼。"""

from pathlib import Path
import ast, copy, hashlib, importlib.util, json, math, subprocess, sys, textwrap, time
import numpy as np
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont
import create_galaxy_world_construction as construction
import update_film_actual_source as sources

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/galaxy_world_film/editorial"
OUT.mkdir(parents=True, exist_ok=True)
DESKTOP = sources.DESKTOP
FPS = 30
W, H = 1920, 1080
AW, AH = 1248, 702
DURATION = sources.DURATION
SPAN = DURATION / 5
BUILD_END = 16.0
CONSTRUCTION_SPAN = 19.0
STAGE = 16 / 3
BG = (15, 16, 18)
INK = (225, 222, 212)
MUTED = (124, 128, 131)
ACCENT = (187, 173, 133)
MONO = "C:/Windows/Fonts/consola.ttf"
SERIF = "C:/Windows/Fonts/georgia.ttf"
SANS = "C:/Windows/Fonts/segoeui.ttf"
fonts = {s: ImageFont.truetype(MONO, s) for s in [15, 16, 17, 18, 19, 20, 22]}
titlefont = ImageFont.truetype(SERIF, 46)
smallfont = ImageFont.truetype(SANS, 19)
titles = [
    "Original Reference",
    "Sidereal Atlas",
    "Tree of Life",
    "Orbital Station",
    "Planetary Grimoire",
]
stems = [
    "Arcadia_orbital_dense",
    "Sidereal_Atlas",
    "Tree_of_Life",
    "Orbital_Station",
    "Planetary_Grimoire",
]
projects = [DESKTOP / v[0] for v in sources.projects]
manifest = []


# 保留原始引擎的真實 GPU 繪圖函式，僅把影片編碼出口改為逐幀介面。
def gpu_factory(project):
    path = project / "loop_renderer.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    fn = next(
        n
        for n in tree.body
        if isinstance(n, ast.FunctionDef) and n.name == "render_animation"
    )
    end = next(
        i
        for i, n in enumerate(fn.body)
        if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "first" for t in n.targets)
    )
    fn.body = fn.body[:end]
    fn.body += ast.parse("""
def background_frame(t):
    ctx.disable(moderngl.BLEND)
    background.use(0)
    bg['phase'] = math.tau * (t % duration) / duration
    bg_quad.render()
    return fbo.read(components=3, alignment=1)
return frame, background_frame, ctx
""").body
    namespace = {}
    exec(compile(ast.fix_missing_locations(tree), str(path), "exec"), namespace)
    return namespace["render_animation"]


# 從硬碟原文擷取，不用示意或重新撰寫的公式取代專案程式。
def block(project, filename, start, count, label):
    path = project / filename
    lines = path.read_text(encoding="utf-8").splitlines()
    first = next(i for i, l in enumerate(lines) if l.strip().startswith(start))
    selected = [
        (i + 1, l)
        for i, l in enumerate(lines[first : first + count], first)
        if l.strip() and not l.lstrip().startswith(("#", "//"))
    ]
    result = {
        "file": filename,
        "label": label,
        "source_lines": selected,
        "first": first + 1,
        "last": first + count,
    }
    manifest.append(
        {
            "project": project.name,
            **result,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    )
    return result


python_blocks = []
glsl_blocks = []
for k, p in enumerate(projects):
    groups = []
    for stage in range(3):
        options = [
            b
            for b in sources.schedule[k]
            if b["file"].endswith(".py")
            and min(2, int((b["begin"] + 0.01) / sources.STAGE)) == stage
        ]
        groups.append(options)
        for b in options:
            manifest.append(
                {
                    "project": p.name,
                    **{
                        key: b[key]
                        for key in [
                            "file",
                            "label",
                            "source_lines",
                            "first",
                            "last",
                            "source_sha256",
                        ]
                    },
                }
            )
    groups.append(
        [
            block(p, "animate.py", "CENTERS =", 13, "Local seal centers"),
            block(p, "loop_renderer.py", "angle =", 6, "Rotation and breathing"),
        ]
    )
    python_blocks.append(groups)
    glsl_blocks.append(
        [
            block(
                p, "animation_background.glsl", "vec2 flow =", 9, "Nebula displacement"
            ),
            block(
                p,
                "animation_background.glsl",
                "vec3 far =",
                8,
                "Light and cloud mixing",
            ),
            block(
                p, "animation_background.glsl", "float wave =", 9, "Periodic atmosphere"
            ),
            block(p, "animation_layer.glsl", "vec2 p =", 8, "Local rotation"),
            block(p, "animation_sparks.glsl", "float a =", 7, "Orbiting lights"),
        ]
    )


def rows_for(b):
    selected = b["source_lines"]
    indent = min(len(l) - len(l.lstrip()) for _, l in selected)
    rows = []
    for number, line in selected:
        parts = textwrap.wrap(
            line[indent:],
            width=43,
            subsequent_indent="  ",
            replace_whitespace=False,
            drop_whitespace=True,
            break_long_words=True,
            break_on_hyphens=False,
        )
        rows.extend([(str(number) if j == 0 else "", s) for j, s in enumerate(parts)])
    return rows


def code_region(draw, b, x, y, language, progress):
    draw.text((x, y), language, font=fonts[20], fill=INK)
    draw.text((x, y + 35), b["file"], font=fonts[16], fill=MUTED)
    rows = rows_for(b)
    # 顯示完整程式行；過長區塊依段落翻頁，不做打字動畫。
    offset = min(max(0, len(rows) - 10), int(progress * max(0, len(rows) - 10)))
    visible = rows[offset : offset + 10]
    for j, (number, line) in enumerate(visible):
        yy = y + 78 + j * 24
        draw.text((x, yy), number.rjust(3), font=fonts[16], fill=(83, 86, 88))
        draw.text((x + 41, yy), line, font=fonts[18], fill=INK if j > 0 else ACCENT)
    last = visible[-1][0] if visible else ""
    draw.text(
        (x, y + 334), b["label"].replace("_", " ")[:45], font=fonts[15], fill=MUTED
    )


def composition(art, k, local):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((48, 35), f"{k+1:02d}", font=fonts[20], fill=MUTED)
    d.text((100, 28), titles[k], font=titlefont, fill=INK)
    d.text((1470, 42), "Galaxy World / visual studies", font=fonts[17], fill=MUTED)
    d.line((48, 109, 1872, 109), fill=(55, 56, 57), width=1)
    im.paste(art, (48, 158))
    stage = min(3, int(local / STAGE))
    group = python_blocks[k][stage]
    start = stage * STAGE
    end = (stage + 1) * STAGE if stage < 3 else SPAN
    p = max(0, min(0.9999, (local - start) / (end - start)))
    bi = min(len(group) - 1, int(p * len(group)))
    b = group[bi]
    code_region(d, b, 1360, 156, "Python", p * len(group) - bi)
    if stage < 3:
        gi = stage
        gp = p
    else:
        gi = 3 if local < 21 else 4
        gp = (local - 16) / 5 if gi == 3 else (local - 21) / (SPAN - 21)
    code_region(d, glsl_blocks[k][gi], 1360, 554, "GLSL", max(0, min(0.9999, gp)))
    captions = [
        "01  /  Orbit geometry",
        "02  /  Inner structure",
        "03  /  Connections",
        "04  /  Motion study",
    ]
    d.text((48, 902), captions[stage], font=fonts[20], fill=ACCENT)
    notes = [
        "Radius, position and circular paths",
        "Vertices, intersections and local seals",
        "Edges join the completed structures",
        "Rotation, breathing light and orbital particles",
    ]
    d.text((48, 936), notes[stage], font=smallfont, fill=MUTED)
    # 少量音訊聯動：作品下方細線跟隨音樂能量，避免額外聲波面板。
    idx = min(len(construction.film.energy) - 1, int((k * SPAN + local) * FPS))
    d.line((48, 979, 1296, 979), fill=(48, 48, 47), width=1)
    d.line(
        (48, 979, 48 + int(1248 * local / SPAN), 979),
        fill=tuple(
            int(v * (0.65 + 0.35 * construction.film.energy[idx])) for v in ACCENT
        ),
        width=2,
    )
    for j, title in enumerate(titles):
        d.text(
            (48 + j * 365, 1023),
            f"{j+1:02d}  {title}",
            font=fonts[16],
            fill=INK if j == k else (85, 88, 90),
        )
    # 章節切換採用短黑場，讓作品與程式碼一起轉場。
    fade = min(1, local / 0.45, (SPAN - local) / 0.45)
    if fade < 1:
        im = Image.blend(Image.new("RGB", (W, H), BG), im, max(0, fade))
    return im


def main():
    preview = "--preview" in sys.argv
    selected = (
        int(sys.argv[sys.argv.index("--scene") + 1]) if "--scene" in sys.argv else None
    )
    construction.film.PW, construction.film.PH = AW, AH
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    for k, p in enumerate(projects):
        if selected is not None and k != selected:
            continue
        print("Preparing " + titles[k], flush=True)
        # 現有各專案的最新 SVG，而非舊 GitHub 樣本。
        scene = dict(construction.film.scenes[k])
        scene["slug"] = str(p)
        old = construction.film.PROJECTS
        # AnimatedSVG 讀取 samples；使用僅供此影片的來源快照，便於重現。
        snap = OUT / "sources" / str(k) / "samples"
        snap.mkdir(parents=True, exist_ok=True)
        import shutil

        svg = p / "outputs" / f"{stems[k]}.svg"
        if not svg.exists():
            svg.parent.mkdir(exist_ok=True)
            shutil.copyfile(p / "samples" / svg.name, svg)
        shutil.copyfile(svg, snap / svg.name)
        construction.film.PROJECTS = OUT / "sources"
        scene["slug"] = str(k)
        anim = construction.AnimatedSVG(scene)
        construction.film.PROJECTS = old
        settings = ast.parse((p / "animate.py").read_text(encoding="utf-8"))
        centers = next(
            ast.literal_eval(n.value)
            for n in settings.body
            if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "CENTERS" for t in n.targets)
        )
        loop, bg, ctx = gpu_factory(p)(p, stems[k], centers, width=AW)

        def pixels(raw):
            return Image.frombytes("RGB", (AW, AH), raw).transpose(
                Image.Transpose.FLIP_TOP_BOTTOM
            )

        def make(local):
            if local < 16:
                # 從空白逐筆長出幾何；底層同時使用真正執行的背景 GLSL。
                anim.bg = pixels(bg(local)).convert("RGBA")
                art = anim.image(local, CONSTRUCTION_SPAN)
                if local > 15:
                    art = Image.blend(
                        art, pixels(loop(local)), construction.film.ease(local - 15)
                    )
            else:
                art = pixels(loop(local))
            return composition(art, k, local)

        if preview:
            for t in [3, 9, 14, 19, 24]:
                make(t).save(OUT / f"preview_{k}_{t}.jpg", quality=95)
            ctx.release()
            continue
        target = OUT / f"chapter_{k}.mp4"
        log = (OUT / f"chapter_{k}.log").open("w", encoding="utf-8")
        proc = subprocess.Popen(
            [
                ff,
                "-y",
                "-v",
                "error",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                "1920x1080",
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
                "17",
                "-threads",
                "4",
                "-pix_fmt",
                "yuv420p",
                str(target),
            ],
            stdin=subprocess.PIPE,
            stderr=log,
        )
        first = math.ceil(k * SPAN * FPS)
        last = math.ceil((k + 1) * SPAN * FPS)
        began = time.time()
        for i in range(first, last):
            local = i / FPS - k * SPAN
            im = make(local)
            if i - first in [90, 270, 420, 570, 720]:
                im.save(OUT / f"preview_{k}_{i-first}.jpg", quality=94)
            proc.stdin.write(im.tobytes())
            if (i - first) % 150 == 0:
                print(
                    f"{k+1}/5: {i-first}/{last-first} frames, {time.time()-began:.0f}s",
                    flush=True,
                )
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("Chapter encoding failed")
        log.close()
        ctx.release()
        print("Finished " + titles[k], flush=True)
    (OUT / "source_mapping.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if preview or selected is not None:
        return
    concat = OUT / "chapters.txt"
    concat.write_text(
        "\n".join(
            "file '" + (OUT / f"chapter_{k}.mp4").as_posix() + "'" for k in range(5)
        ),
        encoding="utf-8",
    )
    candidate = OUT / "Galaxy_World_Magic_Circle_Art.mp4"
    subprocess.run(
        [
            ff,
            "-y",
            "-v",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat),
            "-i",
            str(sources.AUDIO),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-t",
            str(DURATION),
            "-movflags",
            "+faststart",
            str(candidate),
        ],
        check=True,
    )
    print("CANDIDATE " + str(candidate), flush=True)


if __name__ == "__main__":
    main()
