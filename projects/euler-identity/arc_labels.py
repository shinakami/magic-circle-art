"""Planetary Grimoire 版面規則。水平等寬標記、文字外描邊、局部避讓與引線。"""

from html import escape
import json
import math

svg = []
labels = []
reserved = []


def point(cx, cy, r, t):
    return cx + r * math.cos(t), cy + r * math.sin(t)


def text(x, y, t, c="#D1DBE0", size=11, anchor="middle", op=0.9, layer="engraving"):
    # 固定段落以左緣為錨點，副盤標記則以該盤的中心線對齊。
    labels.append((x, y, t, c, size, anchor, op, layer))


def reserve(x0, y0, x1, y1):
    reserved.append((x0, y0, x1, y1))


def overlaps(a, b, margin=4):
    return not (
        a[2] + margin < b[0]
        or a[0] > b[2] + margin
        or a[3] + margin < b[1]
        or a[1] > b[3] + margin
    )


def flush_labels(out):
    # 沿用 create_orbital_planetary.py 的保守字寬與八方向搜尋。
    occupied = reserved.copy()
    placed = []
    for x, y, t, c, size, anchor, op, layer in sorted(
        labels, key=lambda q: q[5] != "start"
    ):
        width = len(t) * size * 0.64 + 10
        height = size + 9
        ox = x - (width / 2 if anchor == "middle" else 5)
        oy = y - size - 3
        candidates = [(0, 0)]
        for r in range(12, 181, 12):
            candidates.extend(
                [(0, -r), (0, r), (-r, 0), (r, 0), (-r, -r), (r, -r), (-r, r), (r, r)]
            )
        for dx, dy in candidates:
            xx = max(16, min(1584 - width, ox + dx))
            yy = max(18, min(882 - height, oy + dy))
            box = (xx, yy, xx + width, yy + height)
            if not any(overlaps(box, b) for b in occupied):
                break
        else:
            raise ValueError("無可用標記空間：" + t)
        occupied.append(box)
        tx = xx + (width / 2 if anchor == "middle" else 5)
        ty = yy + size + 3
        svg.append(f'<g id="label-{len(placed):02d}" data-layer="{layer}">')
        if math.hypot(tx - x, ty - y) > 12:
            svg.append(
                f'<path d="M{x},{y - 0.4 * size} L{tx},{ty - 0.4 * size}" stroke="{c}" stroke-width=".48" opacity=".5"/>'
            )
        # 先畫深色外緣，再鋪設筆畫，避免星圖連線穿過字形。
        attr = f'x="{tx:.2f}" y="{ty:.2f}" text-anchor="{anchor}" font-family="Consolas,monospace" font-size="{size}"'
        svg.append(
            f'<text {attr} fill="{c}" stroke="#070D14" stroke-width="3.2" stroke-linejoin="round" paint-order="stroke fill" opacity="{op}">{escape(t)}</text>'
        )
        svg.append("</g>")
        placed.append(
            dict(
                text=t,
                box=box,
                anchor=anchor,
                layer=layer,
                move=[round(tx - x, 2), round(ty - y, 2)],
            )
        )
    (out / "label_layout.json").write_text(
        json.dumps(placed, ensure_ascii=False, indent=2), encoding="utf8"
    )
