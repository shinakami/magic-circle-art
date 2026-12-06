"""直接動畫化原始 SVG 元件；畫面從空白生成，不以完整成圖當底圖。"""

from pathlib import Path
import copy
import io
import json
import math
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageColor
import resvg_py
import create_galaxy_world_film as film

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
OUT = film.OUT / "construction"
OUT.mkdir(parents=True, exist_ok=True)


def tag(node):
    return node.tag.split("}")[-1]


def render(root):
    data = resvg_py.svg_to_bytes(
        svg_string=ET.tostring(root, encoding="unicode"),
        width=film.PW,
        height=film.PH,
        skip_system_fonts=True,
        font_files=[str(film.FONT)],
        monospace_family="Consolas",
    )
    return Image.open(io.BytesIO(data)).convert("RGBA")


class AnimatedSVG:
    def __init__(self, scene):
        self.scene = scene
        src = next((film.PROJECTS / scene["slug"] / "samples").glob("*.svg"))
        self.original = ET.parse(src).getroot()
        self.root = copy.deepcopy(self.original)
        self.background = copy.deepcopy(self.original)
        self.records = []
        self.counts = [0, 0, 0]

        def walk(parent, ancestors=(), background=False):
            for el in list(parent):
                typ = tag(el)
                if typ in ["defs", "title", "desc"]:
                    continue
                ids = ancestors + (el.get("id", ""),)
                if typ == "g":
                    walk(el, ids, background)
                    continue
                is_bg = typ in ["image", "rect"] or (
                    typ == "circle" and float(el.get("r", "9")) < 1.2
                )
                if background:
                    if not is_bg:
                        parent.remove(el)
                    continue
                if is_bg:
                    parent.remove(el)
                    continue
                if typ not in ["circle", "path", "text", "line", "ellipse"]:
                    continue
                original = dict(el.attrib)
                points = []
                if typ == "path":
                    numbers = [
                        float(x)
                        for x in re.findall(
                            r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", el.get("d", "")
                        )
                    ]
                    points = list(zip(numbers[::2], numbers[1::2]))
                groups = " ".join(ids)
                # 長採樣圓弧歸入第一階段；星形／機械骨架第二階段；直線網路與文字最後生成。
                if typ in ["circle", "ellipse"] or (typ == "path" and len(points) > 40):
                    stage = 0
                else:
                    stage = 1
                if any(
                    k in groups
                    for k in ["links", "network", "constellation", "life-tree-graph"]
                ):
                    stage = 2
                if typ == "path" and len(points) == 2:
                    stage = 2
                if typ == "text":
                    stage = 2
                if "primary-pentagram" in groups:
                    stage = 1
                if typ == "circle":
                    cx = float(el.get("cx", 0))
                    cy = float(el.get("cy", 0))
                    r = float(el.get("r", 0))
                    length = math.tau * r
                    # 小亮點稍後出現，讓連線生成時才點亮節點。
                    if r < 5:
                        stage = 2
                elif points:
                    cx = (min(x for x, y in points) + max(x for x, y in points)) / 2
                    cy = (min(y for x, y in points) + max(y for x, y in points)) / 2
                    length = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
                    if "Z" in el.get("d", "").upper():
                        length += math.dist(points[-1], points[0])
                else:
                    cx = cy = length = 0
                order = self.counts[stage]
                self.counts[stage] += 1
                self.records.append(
                    (el, original, typ, stage, order, cx, cy, length, points)
                )

        walk(self.root)
        walk(self.background, background=True)
        # 背景只含星雲與細星點；絕不包含原作的完整法陣或文字。
        self.bg = render(self.background)
        self.final = render(self.original).convert("RGB")
        self.blank = Image.new("RGB", (film.PW, film.PH), (5, 10, 18))
        textroot = copy.deepcopy(self.original)

        def text_only(parent):
            for el in list(parent):
                if tag(el) in ["defs", "title", "desc", "text"]:
                    continue
                if tag(el) == "g":
                    text_only(el)
                else:
                    parent.remove(el)

        text_only(textroot)
        self.text_image = render(textroot)
        self.geometry = []
        sx = film.PW / scene["dims"][0]
        sy = film.PH / scene["dims"][1]
        for el, orig, typ, stage, order, cx, cy, length, points in self.records:
            if typ == "text":
                continue
            if typ == "circle":
                r = float(orig.get("r", "0"))
                points = [
                    (cx + r * math.cos(t), cy + r * math.sin(t))
                    for t in np.linspace(0, math.tau, max(24, min(480, int(r * 2))))
                ]
            if not points:
                continue
            pts = np.array([(x * sx, y * sy) for x, y in points], dtype=np.float32)
            if typ == "path" and "Z" in orig.get("d", "").upper():
                pts = np.vstack([pts, pts[0]])
            seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
            cumulative = np.concatenate([[0], np.cumsum(seg)])

            def color(v):
                if not v or v == "none" or v.startswith("url"):
                    return None
                try:
                    return ImageColor.getrgb(v)
                except ValueError:
                    return None

            self.geometry.append(
                dict(
                    pts=pts,
                    cumulative=cumulative,
                    center=np.array([cx * sx, cy * sy]),
                    stage=stage,
                    order=order,
                    stroke=color(orig.get("stroke")),
                    fill=color(orig.get("fill", "black")),
                    width=max(1, round(float(orig.get("stroke-width", "1")) * sx * 2)),
                    opacity=float(orig.get("opacity", "1")),
                    dash=orig.get("stroke-dasharray"),
                    kind=typ,
                )
            )

    def image(self, local, span):
        # 保留結尾三秒完整原作，方便辨認從無到有的結果。
        if local >= span - 3:
            return self.final
        stage_span = (span - 3) / 3
        base = self.blank.copy()
        bg_alpha = self.bg.getchannel("A").point(
            lambda v: int(v * film.ease(local / 5))
        )
        base.paste(self.bg, (0, 0), bg_alpha)
        # 以原始 SVG 的向量座標逐幀重畫；2 倍超採樣保留細線，避免每幀重新載入 SVG 字體。
        canvas = base.resize((film.PW * 2, film.PH * 2), Image.Resampling.BILINEAR)
        draw = ImageDraw.Draw(canvas, "RGBA")
        for item in self.geometry:
            stage, order = item["stage"], item["order"]
            fraction = order / max(1, self.counts[stage] - 1)
            start = stage * stage_span + fraction * stage_span * 0.45
            duration = stage_span * 0.55
            p = film.ease((local - start) / duration)
            if p <= 0:
                continue
            pts = item["pts"]
            opacity = int(255 * item["opacity"] * min(1, p * 3))
            if stage < 2 and p < 1:
                scale = 0.12 + 0.88 * p
                angle = math.radians((1 - p) * (110 if order % 2 == 0 else -85))
                rot = np.array(
                    [
                        [math.cos(angle), -math.sin(angle)],
                        [math.sin(angle), math.cos(angle)],
                    ]
                )
                pts = (pts - item["center"]) @ rot.T * scale + item["center"]
            if item["fill"] and len(pts) > 2:
                draw.polygon([tuple(v * 2) for v in pts], fill=(*item["fill"], opacity))
            if item["stroke"]:
                cumulative = item["cumulative"]
                target = cumulative[-1] * p
                count = min(len(pts) - 1, int(np.searchsorted(cumulative, target)))
                visible = pts[: max(1, count)].copy()
                if count > 0 and count < len(pts):
                    frac = (target - cumulative[count - 1]) / max(
                        1e-8, cumulative[count] - cumulative[count - 1]
                    )
                    end = pts[count - 1] + (pts[count] - pts[count - 1]) * frac
                    visible = np.vstack([visible, end])
                if len(visible) > 1:
                    if item["dash"]:
                        for k in range(0, len(visible) - 1, 3):
                            draw.line(
                                [tuple(q * 2) for q in visible[k : k + 2]],
                                fill=(*item["stroke"], opacity),
                                width=item["width"],
                            )
                    else:
                        draw.line(
                            [tuple(q * 2) for q in visible],
                            fill=(*item["stroke"], opacity),
                            width=item["width"],
                            joint="curve",
                        )
        base = canvas.resize((film.PW, film.PH), Image.Resampling.LANCZOS)
        text_progress = film.ease((local - 2 * stage_span) / (stage_span * 0.9))
        if text_progress > 0:
            alpha = self.text_image.getchannel("A").point(
                lambda v: int(v * text_progress)
            )
            base.paste(self.text_image, (0, 0), alpha)
        # 最後一秒收斂到原始 SVG 的精確字型、虛線與漸層，再保留三秒成圖。
        settle = film.ease((local - (span - 4)) / 1)
        if settle:
            base = Image.blend(base, self.final, settle)
        return base


def set_code():
    # 顯示的是本動畫引擎正在使用的計算式，與生成階段一一對應。
    for s in film.scenes:
        s["stages"] = [
            (
                "01 / orbit expansion + rotation",
                "p = ease((t-start)/duration)\nscale = .12 + .88*p\nangle = (1-p) * spin\n\ntransform = rotate(angle)\ntransform *= scale(scale)\nstroke_length = length*p",
                [],
            ),
            (
                "02 / seal structure unfolding",
                "vertices = source_svg.path\np = ease((t-start)/duration)\n\nangle = (1-p) * spin\nscale = .12 + .88*p\ndraw(vertices, progress=p)",
                [],
            ),
            (
                "03 / connections + final details",
                "for edge in source_svg:\n    p = ease((t-start)/duration)\n    dash = (length*p, length+1)\n    edge.stroke_dasharray = dash\n\nif p >= 1:\n    restore_original_style()",
                [],
            ),
        ]


def make_frame(i, anims):
    t = i / film.FPS
    span = film.DURATION / 5
    k = min(4, int(t / span))
    local = t - k * span
    art = anims[k].image(local, span)
    # UI 階段使用與 SVG 相同時間軸；最後三秒將全部程式碼顯示完成。
    # film.frame 的選章不能改全域曲長，暫時依活動階段替換對應文字。
    stage = min(2, int(local / ((span - 3) / 3)))
    stored = film.scenes[k]["stages"]
    current = stored[stage]
    film.scenes[k]["stages"] = [current, current, current]
    progress = min(1, (local - stage * ((span - 3) / 3)) / ((span - 3) / 3))
    result = film.frame(
        i, animated_art=art, show_overlay=False, stage_progress=progress
    )
    film.scenes[k]["stages"] = stored
    return result


if __name__ == "__main__":
    set_code()
    selected = (
        int(sys.argv[sys.argv.index("--scene") + 1]) if "--scene" in sys.argv else None
    )
    anims = [
        AnimatedSVG(s) if selected is None or selected == k else None
        for k, s in enumerate(film.scenes)
    ]
    print("SVG element counts:", [a.counts for a in anims if a], flush=True)
    # 預覽開頭、展開中段、連線階段、完成四個時刻。
    for k in range(5):
        if selected is not None:
            continue
        for label, local in [
            ("start", 0.1),
            ("expand", 4),
            ("structure", 12),
            ("connect", 20),
            ("final", 24),
        ]:
            make_frame(round((k * film.DURATION / 5 + local) * film.FPS), anims).save(
                OUT / f"{k+1}_{label}.jpg", quality=94
            )
    if "--preview" in sys.argv:
        sys.exit()
    target = OUT / (
        "Galaxy_World_Magic_Circle_Art_new.mp4"
        if selected is None
        else f"chapter_{selected}.mp4"
    )
    encoder = film.imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        encoder,
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{film.W}x{film.H}",
        "-r",
        str(film.FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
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
    start = time.time()
    first = (
        0 if selected is None else math.ceil(selected * film.DURATION / 5 * film.FPS)
    )
    last = (
        film.NFRAMES
        if selected is None
        else math.ceil((selected + 1) * film.DURATION / 5 * film.FPS)
    )
    with (OUT / ("render.log" if selected is None else f"chapter_{selected}.log")).open(
        "w", encoding="utf-8"
    ) as log:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log)
        try:
            for i in range(first, last):
                proc.stdin.write(make_frame(i, anims).tobytes())
                if i % 150 == 0:
                    print(
                        f"{i}/{film.NFRAMES} frames; {time.time()-start:.0f}s",
                        flush=True,
                    )
        finally:
            proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("Encoding failed")
    print(str(target), flush=True)
