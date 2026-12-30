"""獨立專案用的非生成式循環動畫引擎：SVG 分層、GLSL 動畫、MP4/GIF。"""

from pathlib import Path
import io
import json
import math
import os
import subprocess
import xml.etree.ElementTree as ET

import imageio_ffmpeg
import moderngl
import numpy as np
import resvg_py
from PIL import Image
import readout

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
    """centers 為設計座標 (x,y,半徑)，第一項為單位圓。"""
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
    if not 3 <= len(centers) <= 32:
        raise ValueError("法陣中心數量必須介於 3～32。")
    font = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/consola.ttf"

    # 依 SVG 明確的推導圖層分開光柵化。海報的定格向量由 GLSL 動態取代。
    poster_phase = float(root.get("data-phase"))

    def raster(layer):
        doc = ET.Element(root.tag, dict(root.attrib))
        for child in root:
            if child.tag.endswith("defs") or child.get("data-layer") == layer:
                doc.append(child)
        if not any(child.get("data-layer") == layer for child in doc):
            raise ValueError(f"找不到 SVG 圖層 {layer}")
        doc.set("width", str(width))
        doc.set("height", str(height))
        b = resvg_py.svg_to_bytes(
            svg_string=ET.tostring(doc, encoding="unicode"),
            width=width,
            height=height,
            skip_system_fonts=font.exists(),
            font_files=[str(font)] if font.exists() else [],
            monospace_family="Consolas",
        )
        return Image.open(io.BytesIO(b)).convert("RGBA")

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
    # 調色、時間節點及透明度。公式依推導順序展開，下一圈前平滑重置。
    # (開始時間占比, 展開時間占比, 常態透明度, 進場位移 x, y)
    stages = {
        "series": (0.00, 0.068, 0.69, 0, 0),
        "powers": (0.025, 0.092, 0.64, 0, 0),
        "even": (0.067, 0.085, 0.52, 0, 0),
        "odd": (0.117, 0.085, 0.52, 0, 0),
        "join": (0.19, 0.105, 0.72, 0, 0),
        "helix": (0.14, 0.16, 0.60, 0, 0),
        "half": (0.32, 0.115, 0.49, 0, 0),
        "substitute": (0.407, 0.067, 0, 0, 0),
        "result": (0.463, 0.047, 0.23, 0, 0),
    }
    layers = {
        name: texture(name)
        for name in ("sky", "engraving", "wheel", "symbol", "angle", *stages)
    }
    # 以同一相位即時排版，獨立透明紋理只更新三塊數值區域。
    layers["readings"] = ctx.texture((width, height), 4, bytes(width * height * 4))
    textures.append(layers["readings"])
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
    cx, cy, r = map(float, centers[0])

    def smooth(x):
        x = max(0.0, min(1.0, x))
        return x * x * (3.0 - 2.0 * x)

    def draw(
        name, alpha=1.0, slide=(0.0, 0.0), angle=0.0, shine=0.0, reveal=1.0, gain=1.0
    ):
        if alpha <= 0.0:
            return
        layers[name].use(1)
        layer_shader["center"] = (cx / vw, cy / vh)
        layer_shader["angle"] = angle
        layer_shader["alpha"] = alpha
        layer_shader["zoom"] = 1.0
        layer_shader["shine"] = shine
        layer_shader["slide"] = (slide[0] / vw, slide[1] / vh)
        layer_shader["reveal"] = reveal
        layer_shader["gain"] = gain
        layer_quad.render()

    def frame(t):
        u = (t % duration) / duration
        phase = math.tau * u
        ctx.disable(moderngl.BLEND)
        layers["sky"].use(0)
        bg["phase"] = phase
        bg_quad.render()
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        layer_shader["phase"] = phase
        draw("engraving")
        draw("wheel", angle=rotation * math.sin(phase), shine=0.24)
        fade = 1.0 - smooth((u - 0.90) / 0.10)
        for name, (start, length, base, dx, dy) in stages.items():
            progress = smooth((u - start) / length) * fade
            # 前段逐項推導，後段保持完整結果。上下標跟隨同一公式移動。
            a = base + (1.0 - base) * progress
            gain = 1.0 + 0.38 * math.exp(-(((u - start - length) / 0.04) ** 2))
            draw(
                name,
                alpha=a,
                slide=((1.0 - progress) * dx, (1.0 - progress) * dy),
                reveal=progress if name == "helix" else 1.0,
                gain=gain,
            )
        # 先畫動態光點，再疊上字形，弧度和符號在軌跡相交處保持可讀。
        ctx.blend_func = moderngl.ONE, moderngl.ONE
        sparks["phase"] = phase
        sparks_quad.render()
        ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        for name, rad, k, off in [
            ("symbol", r - 37, -1.0, 0.16),
            ("angle", 64, -0.5, 0.0),
        ]:
            a, b = k * phase + off, k * poster_phase + off
            delta = (
                rad * (math.cos(a) - math.cos(b)),
                rad * (math.sin(a) - math.sin(b)),
            )
            # 上下標掠過座標軸時淡出，避免重疊在 ±1 或 ±i 上。
            if name == "symbol":
                opacity = smooth((abs(math.sin(2 * a)) - 0.075) / 0.23)
            else:
                opacity = (
                    smooth(u / 0.075) * fade * smooth((abs(math.cos(a)) - 0.028) / 0.18)
                )
            draw(name, alpha=opacity, slide=delta)
        readout.update(layers["readings"], phase, width, height)
        draw("readings")
        return fbo.read(components=3, alignment=1)

    first = frame(0)
    if first != frame(duration):
        raise RuntimeError("Loop seam verification failed")
    Image.frombytes("RGB", (width, height), frame(duration * 0.643)).transpose(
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
    # 25 → 12.5 fps 取偶數幀，確保 0、6 秒正好保留 0、π 的讀數。
    step = fps / gif_fps
    prefix = f"select='not(mod(n,{round(step)}))'," if step.is_integer() else ""
    vf = prefix + f"fps={gif_fps},scale={gif_width}:-2:flags=lanczos"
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
        "orbital_centers": len(centers),
        "half_turn_seconds": duration / 2,
        "source_svg": source.name,
    }
    (output / "animation_validation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Done: {mp4.name} + {gif.name}", flush=True)
