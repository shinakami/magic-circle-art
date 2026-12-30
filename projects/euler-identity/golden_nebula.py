"""用 GLSL 繪製黃金星雲。此檔的輸入只有著色器、尺寸和亂數種子。"""

from pathlib import Path
import argparse
import moderngl
import numpy as np
from PIL import Image

P = Path(__file__).resolve().parent
SOURCE = P / "golden_nebula.glsl"
TARGET = P / "assets/golden_nebula.png"
SEED = 314159


def bake(target=TARGET, width=3840):
    height = width * 9 // 16
    ctx = moderngl.create_standalone_context(require=330)
    # 用正規化方向向量建立週期性梯度表，交給 GLSL 累加各尺度的雲氣。
    rng = np.random.default_rng(SEED)
    a = rng.uniform(0, 2 * np.pi, (256, 256))
    table = np.stack((np.cos(a), np.sin(a)), axis=-1).astype("f4")
    gradients = ctx.texture((256, 256), 2, table.tobytes(), dtype="f4")
    gradients.use(0)
    program = ctx.program(
        vertex_shader="""#version 330
    out vec2 uv;
    void main(){
        vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
        uv=p;
        gl_Position=vec4(2.*p-1.,0.,1.);
    }""",
        fragment_shader=SOURCE.read_text("utf8"),
    )
    program["field"] = 0
    quad = ctx.vertex_array(program, [])
    # 照 SVG 座標從上到下取樣，直接儲存像素，不載入其他專案圖片。
    canvas = ctx.simple_framebuffer((width, height), components=3)
    canvas.use()
    quad.render(vertices=3)
    image = Image.frombytes(
        "RGB", (width, height), canvas.read(components=3, alignment=1)
    )
    ctx.release()
    target.parent.mkdir(exist_ok=True)
    image.save(target, compress_level=4)
    print(f"Golden nebula {width} x {height}  {target.name}")


def ensure():
    if (
        not TARGET.exists()
        or max(SOURCE.stat().st_mtime, Path(__file__).stat().st_mtime)
        > TARGET.stat().st_mtime
    ):
        bake()
    return TARGET


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true")
    if parser.parse_args().preview:
        bake(P / "outputs/gold_test.png", 1600)
    else:
        bake()
