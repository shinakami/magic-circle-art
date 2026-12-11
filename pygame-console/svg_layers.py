"""SVG partitioning adapted from magic-circle-art/projects/*/loop_renderer.py.
Original geometry and partition rules retained; standalone preparation for realtime rendering.
"""
from pathlib import Path
import copy, io, math, os, re
import xml.etree.ElementTree as ET
import numpy as np
import resvg_py
from PIL import Image
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

def split_layers(source, centers):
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

    layers = [ET.tostring(filtered(root,k),encoding="unicode")
              for k in ["background", "network", "labels", *range(len(centers))]]
    return (vw, vh), layers


def raster_svg(svg_string, size, viewbox=None):
    svg=ET.fromstring(svg_string)
    width,height=size
    svg.set("width",str(width)); svg.set("height",str(height))
    if viewbox is not None:
        svg.set("viewBox"," ".join(str(float(v)) for v in viewbox))
        svg.set("preserveAspectRatio","none")
    font=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts/consola.ttf"
    data=resvg_py.svg_to_bytes(
        svg_string=ET.tostring(svg,encoding="unicode"),width=width,height=height,
        skip_system_fonts=font.exists(),font_files=[str(font)] if font.exists() else [],
        monospace_family="Consolas")
    return Image.open(io.BytesIO(data)).convert("RGBA")


def prepare_layers(source, centers, width=960):
    viewbox,layers=split_layers(source,centers)
    return viewbox,[raster_svg(svg,(width,width*9//16)) for svg in layers]
