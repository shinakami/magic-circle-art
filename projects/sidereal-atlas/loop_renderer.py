"""獨立專案用的非生成式循環動畫引擎：SVG 分層、GLSL 動畫、MP4/GIF。"""

from pathlib import Path
import copy
import io
import json
import math
import os
import re
import subprocess
import xml.etree.ElementTree as ET

import imageio_ffmpeg
import moderngl
import numpy as np
import resvg_py
from PIL import Image

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def render_animation(
    project,
    stem,
    centers,
    duration=12,
    fps=25,
    width=3840,
    gif_width=1280,
    gif_fps=12.5,
    rotation=0.16,
    flow=1.0,
):
    """centers 為設計座標 (x,y,半徑)，每個中心形成可獨立轉動的法陣圖層。"""
    project = Path(project).resolve()
    output = project / "outputs"
    output.mkdir(exist_ok=True)
    source = output / f"{stem}.svg"
    if not source.exists():
        raise FileNotFoundError(f"請先執行 Run.cmd --static 產生 {source.name}")
    if duration <= 0 or fps <= 0 or width < 64 or width % 2:
        raise ValueError("duration/fps 必須為正數；width 必須為至少 64 的偶數。")
    height = int(width * 9 / 16)
    height += height % 2
    frame_count = round(duration * fps)
    if abs(frame_count / fps - duration) > 1e-7:
        raise ValueError("duration * fps 必須是整數，才能準確閉合循環。")
    root = ET.parse(source).getroot()
    _, _, vw, vh = map(float, root.get("viewBox").split())
    centers = np.array(centers, dtype="f4")
    if not 1 <= len(centers) <= 32:
        raise ValueError("法陣中心數量必須介於 1～32。")
    font = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/consola.ttf"

    def tag(el):
        return el.tag.split("}")[-1]

    # 【分層】文字固定，背景流動，短線與圓環依幾何位置分配給最近的法陣中心。
    # 長距離連線留在 network，避免旋轉時把整條星座連線一起甩動。
    assignments = {}
    for el in root.iter():
        kind = tag(el)
        if kind in ["image", "rect"]:
            assignments[id(el)] = "background"
        elif kind == "text":
            assignments[id(el)] = "labels"
        elif kind == "circle":
            r = float(el.get("r", 0))
            x, y = float(el.get("cx", 0)), float(el.get("cy", 0))
            if r < 2:
                assignments[id(el)] = "network"
                continue
            best = None
            for i, (cx, cy, cr) in enumerate(centers):
                distance = math.hypot(x - cx, y - cy)
                if distance + r < cr * 1.40:
                    score = distance / cr
                    if best is None or score < best[0]:
                        best = score, i
            assignments[id(el)] = best[1] if best else "network"
        elif kind == "path":
            values = [
                float(v)
                for v in re.findall(
                    r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", el.get("d", "")
                )
            ]
            pts = list(zip(values[::2], values[1::2]))
            best = None
            if len(pts) > 2:
                x0, x1 = min(x for x, y in pts), max(x for x, y in pts)
                y0, y1 = min(y for x, y in pts), max(y for x, y in pts)
                x, y = (x0 + x1) / 2, (y0 + y1) / 2
                for i, (cx, cy, cr) in enumerate(centers):
                    distance = math.hypot(x - cx, y - cy)
                    if distance < cr * 0.35 and max(x1 - x0, y1 - y0) < cr * 2.8:
                        score = distance / cr
                        if best is None or score < best[0]:
                            best = score, i
            assignments[id(el)] = best[1] if best else "network"
        elif kind not in ["svg", "g", "defs", "title", "desc"]:
            assignments[id(el)] = "network"

    def filtered(el, layer):
        kind = tag(el)
        # 保留所有 defs，讓遮罩、漸層與沿曲線文字的引用繼續有效。
        if kind in ["defs", "style"]:
            return copy.deepcopy(el)
        if kind in ["title", "desc"]:
            return None
        if kind in ["svg", "g"]:
            result = ET.Element(el.tag, dict(el.attrib))
            for child in el:
                kept = filtered(child, layer)
                if kept is not None:
                    result.append(kept)
            return result if len(result) or kind == "svg" else None
        return copy.deepcopy(el) if assignments.get(id(el)) == layer else None

    def raster(layer):
        svg = filtered(root, layer)
        svg.set("width", str(width))
        svg.set("height", str(height))
        data = resvg_py.svg_to_bytes(
            svg_string=ET.tostring(svg, encoding="unicode"),
            width=width,
            height=height,
            skip_system_fonts=font.exists(),
            font_files=[str(font)] if font.exists() else [],
            monospace_family="Consolas",
        )
        return Image.open(io.BytesIO(data)).convert("RGBA")

    ctx = moderngl.create_standalone_context(require=330)
    fbo = ctx.simple_framebuffer((width, height))
    fbo.use()
    vbo = ctx.buffer(
        np.array(
            [[-1, -1], [1, -1], [-1, 1], [-1, 1], [1, -1], [1, 1]], dtype="f4"
        ).tobytes()
    )
    vertex = """#version 330
in vec2 corner; out vec2 uv;
void main(){uv=corner*.5+.5; gl_Position=vec4(corner.x,-corner.y,0,1);}
"""

    def program(filename):
        shader = ctx.program(
            vertex_shader=vertex,
            fragment_shader=(project / filename).read_text(encoding="utf-8"),
        )
        return shader, ctx.vertex_array(shader, [(vbo, "2f", "corner")])

    bg, bg_quad = program("animation_background.glsl")
    layer_shader, layer_quad = program("animation_layer.glsl")
    sparks, sparks_quad = program("animation_sparks.glsl")
    textures = []

    def texture(layer):
        im = raster(layer)
        t = ctx.texture(im.size, 4, im.tobytes())
        t.filter = (moderngl.LINEAR, moderngl.LINEAR)
        t.repeat_x = False
        t.repeat_y = False
        textures.append(t)
        return t

    print("Preparing native-resolution SVG layers...", flush=True)
    background = texture("background")
    network = texture("network")
    labels = texture("labels")
    moving = [texture(i) for i in range(len(centers))]
    bg["neb"] = 0
    bg["flow_amount"] = flow
    layer_shader["layer"] = 1
    positions = np.zeros((32, 2), dtype="f4")
    radii = np.zeros(32, dtype="f4")
    positions[: len(centers)] = centers[:, :2] / [vw, vh]
    radii[: len(centers)] = centers[:, 2] * 960 / vw
    sparks["centers"].write(positions.tobytes())
    sparks["radii"].write(radii.tobytes())
    sparks["body_count"] = len(centers)

    def draw_layer(tx, center, angle, alpha, zoom=1):
        tx.use(1)
        layer_shader["center"] = center
        layer_shader["angle"] = angle
        layer_shader["alpha"] = alpha
        layer_shader["zoom"] = zoom
        layer_quad.render()

    def frame(t):
        # 【無縫循環】所有動畫只使用整數倍週期的 sin/cos；t=0 與 t=duration 完全相同。
        phase = math.tau * (t % duration) / duration
        ctx.disable(moderngl.BLEND)
        background.use(0)
        bg["phase"] = phase
        bg_quad.render()
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        layer_shader["phase"] = phase
        layer_shader["shine"] = 0.6
        draw_layer(network, (0.5, 0.5), 0, 0.92)
        for i, ((cx, cy, r), tx) in enumerate(zip(centers, moving)):
            # 【法陣旋轉與展開】角度振盪而非整圈重置；輕微縮放提供呼吸式展開。
            angle = rotation * math.sin(phase + i * 0.65) + 0.025 * math.sin(
                2 * phase + i
            )
            zoom = 1 + 0.012 * math.sin(phase + i * 0.8)
            layer_shader["shine"] = 1.0
            draw_layer(
                tx,
                (float(cx / vw), float(cy / vh)),
                angle,
                0.91 + 0.07 * math.sin(phase + i),
                zoom,
            )
        # 文字保持靜止，避免旋轉影響程式碼閱讀。
        layer_shader["shine"] = 0.0
        draw_layer(labels, (0.5, 0.5), 0, 1)
        ctx.blend_func = moderngl.ONE, moderngl.ONE
        sparks["phase"] = phase
        sparks_quad.render()
        ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        return fbo.read(components=3, alignment=1)

    first = frame(0)
    if first != frame(duration):
        raise RuntimeError("Loop seam verification failed")
    Image.frombytes("RGB", (width, height), first).transpose(
        Image.Transpose.FLIP_TOP_BOTTOM
    ).save(output / f"{stem}_Loop_preview.jpg", quality=92)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    mp4 = output / f"{stem}_Loop.mp4"
    gif = output / f"{stem}_Loop.gif"
    temporary_mp4 = output / f"{stem}_Loop.rendering.mp4"
    temporary_gif = output / f"{stem}_Loop.rendering.gif"
    command = [
        ffmpeg,
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-vf",
        "vflip",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-preset",
        "fast",
        "-threads",
        "4",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(temporary_mp4),
    ]
    print(f"Rendering {frame_count} frames: {width}x{height} / {fps} fps", flush=True)
    with (output / "animation_encode.log").open("w", encoding="utf-8") as log:
        proc = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=log)
        try:
            for i in range(frame_count):
                proc.stdin.write(frame(i / fps))
                if i % max(1, round(fps * 2)) == 0:
                    print(f"Frame {i}/{frame_count}", flush=True)
        finally:
            proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("MP4 encoding failed; see outputs/animation_encode.log")
    for tx in textures:
        tx.release()
    ctx.release()
    # 【GIF】獨立縮小尺寸與幀率；先建立全片色盤，再轉換，避免每幀顏色跳動。
    palette = output / "animation_palette.png"
    vf = f"fps={gif_fps},scale={gif_width}:-2:flags=lanczos"
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-v",
            "error",
            "-i",
            str(temporary_mp4),
            "-vf",
            vf + ",palettegen=stats_mode=full",
            "-frames:v",
            "1",
            str(palette),
        ],
        check=True,
    )
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-v",
            "error",
            "-i",
            str(temporary_mp4),
            "-i",
            str(palette),
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            f"[0:v]{vf}[v];[v][1:v]paletteuse=dither=bayer:bayer_scale=3",
            "-loop",
            "0",
            str(temporary_gif),
        ],
        check=True,
    )
    with Image.open(temporary_gif) as im:
        gif_frames = im.n_frames
        total_ms = 0
        for i in range(gif_frames):
            im.seek(i)
            total_ms += im.info.get("duration", 0)
        if im.info.get("loop") != 0 or abs(total_ms - duration * 1000) > 100:
            raise RuntimeError("GIF duration/loop validation failed")
    # 完成後才取代正式檔名；輸出失敗時不破壞上一版成品。
    temporary_mp4.replace(mp4)
    temporary_gif.replace(gif)
    report = {
        "mp4": mp4.name,
        "gif": gif.name,
        "size": [width, height],
        "fps": fps,
        "duration": duration,
        "gif_width": gif_width,
        "gif_fps": gif_fps,
        "gif_frames": gif_frames,
        "gif_duration_ms": total_ms,
        "exact_loop_closure": True,
        "moving_seals": len(centers),
        "source_svg": source.name,
    }
    (output / "animation_validation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Done: {mp4.name} + {gif.name}", flush=True)
