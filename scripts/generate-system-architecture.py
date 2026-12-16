#!/usr/bin/env python3
"""Draw and animate the profile's system architecture diagram with Pillow."""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
PNG_PATH = ROOT / "assets" / "system-architecture.png"
GIF_PATH = ROOT / "assets" / "system-architecture.gif"
WIDTH, HEIGHT = 1536, 1024
IVORY = "#F7F2E9"
PANEL = "#FBF8F2"
NAVY = "#001C5D"
EMERALD = "#00845D"
INK = "#101820"
MUTED = "#8D8274"
FRAME_COUNT = 48
FRAME_DURATION_MS = 1000 // 6


def font(size: int, *, serif: bool = False, bold: bool = False, italic: bool = False) -> ImageFont.FreeTypeFont:
    root = Path("/System/Library/Fonts/Supplemental")
    name = "Georgia" + (" Bold" if bold else " Italic" if italic else "") + ".ttf" if serif else "Arial.ttf"
    try:
        return ImageFont.truetype(str(root / name), size)
    except OSError:
        return ImageFont.load_default(size=size)


def draw_text(draw: ImageDraw.ImageDraw, xy: tuple[int, int], value: str, size: int,
              *, serif: bool = False, bold: bool = False, italic: bool = False,
              fill: str = INK, anchor: str | None = None) -> None:
    draw.text(xy, value, font=font(size, serif=serif, bold=bold, italic=italic), fill=fill, anchor=anchor)


def rounded(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], radius: int,
            fill: str, outline: str = NAVY, width: int = 3) -> None:
    draw.rounded_rectangle(box, radius, fill=fill, outline=outline, width=width)


def arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], *, dashed: bool = False) -> None:
    x1, y1 = start
    x2, y2 = end
    if dashed:
        length = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(length / 16))
        for index in range(0, steps, 2):
            a, b = index / steps, min((index + 1) / steps, 1)
            draw.line((x1 + (x2 - x1) * a, y1 + (y2 - y1) * a,
                       x1 + (x2 - x1) * b, y1 + (y2 - y1) * b), fill=NAVY, width=3)
    else:
        draw.line((start, end), fill=NAVY, width=3)
    angle = math.atan2(y2 - y1, x2 - x1)
    size = 14
    left = (x2 - size * math.cos(angle - .55), y2 - size * math.sin(angle - .55))
    right = (x2 - size * math.cos(angle + .55), y2 - size * math.sin(angle + .55))
    draw.polygon([end, left, right], fill=NAVY)


def draw_data_icon(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    draw.line((x, y, x, y + 54, x + 42, y + 54, x + 42, y + 22, x + 25, y + 4, x, y + 4), fill=NAVY, width=4, joint="curve")
    draw.line((x + 25, y + 4, x + 25, y + 22, x + 42, y + 22), fill=NAVY, width=4)
    for offset in (23, 36, 49):
        draw.line((x + 9, y + offset, x + 28, y + offset), fill=EMERALD, width=4)
    dbx, dby = x + 73, y + 35
    draw.ellipse((dbx, dby, dbx + 54, dby + 20), outline=NAVY, width=4)
    draw.arc((dbx, dby + 9, dbx + 54, dby + 38), 0, 180, fill=NAVY, width=4)
    draw.line((dbx, dby + 10, dbx, dby + 56), fill=NAVY, width=4)
    draw.line((dbx + 54, dby + 10, dbx + 54, dby + 56), fill=NAVY, width=4)
    draw.arc((dbx, dby + 40, dbx + 54, dby + 61), 0, 180, fill=NAVY, width=4)


def draw_layers(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: str = EMERALD) -> None:
    for offset in (0, 22, 44):
        top = cy - 36 + offset
        draw.line((cx - 39, top, cx, top - 21, cx + 39, top, cx, top + 21, cx - 39, top), fill=NAVY, width=4, joint="curve")
        if offset:
            draw.line((cx - 38, top, cx, top + 20, cx + 38, top), fill=color, width=3)


def draw_gear(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int, color: str) -> None:
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), outline=color, width=5)
    draw.ellipse((cx - radius // 3, cy - radius // 3, cx + radius // 3, cy + radius // 3), outline=color, width=5)
    for angle in range(0, 360, 45):
        radians = math.radians(angle)
        inner, outer = radius - 2, radius + 10
        draw.line((cx + inner * math.cos(radians), cy + inner * math.sin(radians),
                   cx + outer * math.cos(radians), cy + outer * math.sin(radians)), fill=color, width=6)


def draw_neural(draw: ImageDraw.ImageDraw, cx: int, cy: int, pulse: float) -> None:
    nodes = [(cx, cy - 42), (cx - 55, cy - 9), (cx + 55, cy - 9),
             (cx - 55, cy + 42), (cx, cy + 9), (cx + 55, cy + 42), (cx, cy + 75)]
    edges = [(0, 1), (0, 2), (0, 4), (1, 3), (1, 4), (2, 4), (2, 5),
             (3, 4), (3, 6), (4, 5), (4, 6), (5, 6)]
    for first, second in edges:
        draw.line((nodes[first], nodes[second]), fill=NAVY, width=4)
    for index, (x, y) in enumerate(nodes):
        r = 10 if index == 4 else 9
        if index == 4:
            r += round(pulse * 2)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=EMERALD if index % 2 == 0 else "#69b984", outline=NAVY, width=3)


def draw_database(draw: ImageDraw.ImageDraw, cx: int, cy: int, frame: int) -> None:
    width, height = 72, 70
    left, top = cx - width // 2, cy - height // 2
    draw.ellipse((left, top, left + width, top + 23), fill=PANEL, outline=NAVY, width=4)
    draw.line((left, top + 12, left, top + height - 12), fill=NAVY, width=4)
    draw.line((left + width, top + 12, left + width, top + height - 12), fill=NAVY, width=4)
    for row in range(1, 3):
        y = top + row * 22
        draw.arc((left, y - 11, left + width, y + 11), 0, 180, fill=NAVY, width=4)
        indicator = EMERALD if (frame // 8) % 3 == row - 1 else "#b9d9c2"
        draw.ellipse((left + width - 15, y - 3, left + width - 9, y + 3), fill=indicator)
    draw.arc((left, top + height - 20, left + width, top + height), 0, 180, fill=NAVY, width=4)


def draw_component(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], label: str,
                   icon: str, *, emphasized: bool = False, frame: int = 0) -> None:
    x1, y1, x2, y2 = box
    radius = 24 if emphasized else 20
    rounded(draw, box, radius, fill="#fdfaf4" if not emphasized else "#f3f9f2",
            outline=EMERALD if emphasized else NAVY, width=5 if emphasized else 3)
    cx = (x1 + x2) // 2
    if icon == "data":
        draw_data_icon(draw, x1 + 27, y1 + 25)
    elif icon == "layers":
        draw_layers(draw, cx, y1 + 72)
    elif icon == "processing":
        draw_gear(draw, cx - 13, y1 + 86, 23, NAVY)
        draw_gear(draw, cx + 23, y1 + 56, 15, EMERALD)
    elif icon == "neural":
        draw_neural(draw, cx, y1 + 75, (math.sin(frame * math.tau / FRAME_COUNT) + 1) / 2)
    elif icon == "api":
        draw_text(draw, (cx, y1 + 58), "</>", 43, bold=True, fill=EMERALD, anchor="mm")
        draw.line((cx - 45, y1 + 82, cx, y1 + 106, cx + 45, y1 + 82), fill=NAVY, width=4, joint="curve")
        draw.line((cx - 45, y1 + 91, cx, y1 + 115, cx + 45, y1 + 91), fill=NAVY, width=4, joint="curve")
    elif icon == "apps":
        draw.rounded_rectangle((cx - 50, y1 + 31, cx + 50, y1 + 92), 7, fill="#fffdf8", outline=NAVY, width=4)
        for i, end in enumerate((cx + 25, cx + 39, cx + 10)):
            draw.line((cx - 34, y1 + 48 + i * 14, end, y1 + 48 + i * 14), fill=EMERALD, width=5)
        draw.line((cx, y1 + 93, cx, y1 + 103), fill=NAVY, width=4)
        draw.line((cx - 23, y1 + 104, cx + 23, y1 + 104), fill=NAVY, width=4)
    elif icon == "database":
        draw_database(draw, cx, y1 + 58, frame)
    elif icon == "monitor":
        base_y = y1 + 62
        points = []
        for index in range(101):
            x = x1 + 40 + index * 2.3
            phase = (index / 100 * 2 + frame / FRAME_COUNT) % 1
            spike = math.exp(-((phase - .51) / .035) ** 2)
            y = base_y - 32 * spike * math.sin(phase * math.tau * 8)
            points.append((x, y))
        draw.line(points, fill=EMERALD, width=4)

    lines = label.split("\n")
    text_y = y2 - (48 if len(lines) == 2 else 35)
    for index, line in enumerate(lines):
        draw_text(draw, (cx, text_y + index * 27), line, 24 if emphasized else 22,
                  bold=True, fill=NAVY, anchor="mm")


def particle(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], progress: float) -> None:
    x = start[0] + (end[0] - start[0]) * progress
    y = start[1] + (end[1] - start[1]) * progress
    draw.ellipse((x - 7, y - 7, x + 7, y + 7), fill=EMERALD, outline="#f7fff8", width=2)


def make_frame(frame: int) -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), IVORY)
    draw = ImageDraw.Draw(image)
    draw_text(draw, (64, 20), "System architecture", 70, serif=True, bold=True)
    draw_text(draw, (64, 111), "AI engineering platform", 38, serif=True, italic=True)
    draw.line((63, 231, 205, 231), fill=EMERALD, width=6)
    # Small linked-node motif in the upper-right corner.
    motif = [(1243, 99), (1337, 39), (1438, 98), (1388, 175), (1288, 219), (1186, 176), (1344, 130)]
    for first, second in [(0, 1), (0, 5), (0, 6), (1, 2), (1, 6), (2, 3), (2, 6), (3, 4), (3, 6), (4, 5), (4, 6)]:
        draw.line((motif[first], motif[second]), fill=NAVY, width=2)
    for x, y in motif:
        draw.ellipse((x - 12, y - 12, x + 12, y + 12), fill=EMERALD)

    # Main architectural container.
    draw.rounded_rectangle((22, 273, 1514, 998), 28, fill="#fcf9f2", outline="#d5cabb", width=2)

    # Data path arrows are drawn behind the cards.
    centers = [((243, 630), (296, 630)), ((454, 630), (500, 630)),
               ((676, 630), (724, 630)), ((988, 630), (1052, 630)),
               ((1235, 630), (1292, 630))]
    for start, end in centers:
        arrow(draw, start, end)
    draw.line((640, 544, 640, 378), fill=NAVY, width=3)
    arrow(draw, (640, 378), (760, 378))
    arrow(draw, (858, 456), (858, 520))
    arrow(draw, (858, 749), (858, 831), dashed=True)
    arrow(draw, (1142, 724), (1142, 805), dashed=True)
    arrow(draw, (1142, 805), (988, 895), dashed=True)

    # Nodes and component cards.
    draw_component(draw, (39, 529, 243, 737), "Data\nsources", "data")
    draw_component(draw, (298, 546, 454, 719), "Ingestion", "layers")
    draw_component(draw, (501, 545, 676, 719), "Processing", "processing")
    draw_component(draw, (723, 521, 989, 748), "AI engine", "neural", emphasized=True, frame=frame)
    draw_component(draw, (1052, 546, 1235, 724), "API\ngateway", "api")
    draw_component(draw, (1292, 542, 1497, 721), "Applications", "apps")
    draw_component(draw, (760, 299, 956, 461), "Vector\ndatabase", "database", frame=frame)
    draw_component(draw, (731, 830, 984, 970), "Monitoring", "monitor", frame=frame)

    # Traveling emerald data particles on each primary path and side channel.
    links = [((243, 630), (298, 630)), ((454, 630), (501, 630)), ((676, 630), (723, 630)),
             ((989, 630), (1052, 630)), ((1235, 630), (1292, 630)),
             ((640, 545), (640, 378)), ((640, 378), (760, 378)), ((858, 461), (858, 521)),
             ((858, 748), (858, 830)), ((1142, 724), (1142, 805)), ((1142, 805), (984, 895))]
    for index, (start, end) in enumerate(links):
        progress = (frame / FRAME_COUNT + index * .19) % 1
        particle(draw, start, end, progress)

    # Compact data-flow key.
    draw.rounded_rectangle((58, 852, 387, 966), 18, fill="#fbf8f1", outline="#b8a995", width=2)
    arrow(draw, (93, 887), (218, 887))
    particle(draw, (93, 887), (218, 887), (frame / FRAME_COUNT) % 1)
    draw_text(draw, (242, 872), "Data flow", 22, serif=True, bold=True)
    arrow(draw, (93, 936), (218, 936), dashed=True)
    particle(draw, (93, 936), (218, 936), (frame / FRAME_COUNT) % 1)
    draw_text(draw, (242, 921), "Telemetry", 22, serif=True, bold=True)
    return image


def main() -> None:
    PNG_PATH.parent.mkdir(parents=True, exist_ok=True)
    frames = [make_frame(frame) for frame in range(FRAME_COUNT)]
    frames[0].save(PNG_PATH, optimize=True)
    palette_frames = [frame.quantize(colors=128, method=Image.Quantize.MEDIANCUT) for frame in frames]
    palette_frames[0].save(
        GIF_PATH,
        save_all=True,
        append_images=palette_frames[1:],
        duration=FRAME_DURATION_MS,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"Wrote {PNG_PATH.relative_to(ROOT)} and {GIF_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
