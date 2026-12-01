#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam entry.

Draws one square picture (640x640) of the cutest tiny robot buddy
holding a cup of coffee, using only the Python 3 standard library,
and writes it to /output/entry.png.

Gate (from the competition kit): /output/entry.png must be a whole PNG
or JPEG, at most 1 MiB (1,048,576 bytes) and at most 1024x1024 pixels.
This program draws the picture pixel by pixel with zlib/struct, so the
entry is fully program-generated: no bundled image, no network access,
deterministic output.
"""

import math
import os
import struct
import sys
import zlib

WIDTH = 640
HEIGHT = 640
MAX_BYTES = 1_048_576
MAX_DIMENSION = 1024
OUTPUT_DIR = "/output"
OUTPUT_NAME = "entry.png"

# Warm cafe palette.
CREAM_TOP = (255, 243, 220)
CREAM_BOTTOM = (255, 224, 178)
HALO = (255, 214, 158)
DOT = (255, 196, 120)
TABLE_TOP = (198, 139, 78)
TABLE_DARK = (176, 118, 58)
TABLE_LINE = (150, 98, 46)
RUG = (255, 183, 140)
BODY = (111, 199, 180)
BODY_DARK = (79, 169, 146)
BODY_LIGHT = (168, 230, 213)
OUTLINE = (43, 43, 51)
GOLD = (255, 196, 86)
BLUSH = (255, 159, 178)
CUP = (255, 253, 248)
CUP_SHADE = (238, 226, 208)
COFFEE = (107, 63, 29)
FOAM = (245, 230, 200)
BEAN = (96, 58, 30)
STEAM = (255, 255, 255)
SPARKLE = (255, 214, 90)


class Canvas:
    """A tiny RGB raster canvas with filled-shape helpers."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 3)

    def set(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i] = color[0]
            self.pixels[i + 1] = color[1]
            self.pixels[i + 2] = color[2]

    def blend(self, x, y, color, alpha):
        """Blend color over the current pixel (alpha 0..1)."""
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            for k in range(3):
                old = self.pixels[i + k]
                self.pixels[i + k] = int(old + (color[k] - old) * alpha)

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            half = int(rx * math.sqrt(1 - dy * dy))
            for x in range(cx - half, cx + half + 1):
                self.set(x, y, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(self.height, y1 + 1)):
            for x in range(max(0, x0), min(self.width, x1 + 1)):
                self.set(x, y, color)

    def rounded_rect(self, x0, y0, x1, y1, radius, color):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                dx = max(x0 + radius - x, 0, x - (x1 - radius))
                dy = max(y0 + radius - y, 0, y - (y1 - radius))
                if dx * dx + dy * dy <= radius * radius:
                    self.set(x, y, color)

    def thick_line(self, x0, y0, x1, y1, width, color):
        steps = int(math.hypot(x1 - x0, y1 - y0)) + 1
        for s in range(steps + 1):
            t = s / steps
            x = int(x0 + (x1 - x0) * t)
            y = int(y0 + (y1 - y0) * t)
            self.circle(x, y, width // 2, color)

    def arc(self, cx, cy, radius, start, end, width, color):
        angle = start
        while angle <= end:
            x = int(cx + radius * math.cos(angle))
            y = int(cy + radius * math.sin(angle))
            self.circle(x, y, width // 2, color)
            angle += 0.02

    def heart(self, cx, cy, size, color):
        """A small heart from two circles and a triangle."""
        self.circle(cx - size // 2, cy - size // 4, size // 2, color)
        self.circle(cx + size // 2, cy - size // 4, size // 2, color)
        for row in range(size):
            half = int(size * (1 - row / size))
            for x in range(cx - half, cx + half + 1):
                self.set(x, cy + row, color)


def lerp(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


def draw_background(canvas):
    for y in range(HEIGHT):
        canvas.rect(0, y, WIDTH - 1, y, lerp(CREAM_TOP, CREAM_BOTTOM, y / HEIGHT))
    # Soft halo behind the robot so it pops as the clear subject.
    for r in range(230, 0, -1):
        alpha = 0.10 * (1 - r / 230)
        for angle in range(0, 360, 2):
            x = int(320 + r * math.cos(math.radians(angle)))
            y = int(330 + r * math.sin(math.radians(angle)))
            canvas.blend(x, y, HALO, alpha)
    # Gentle polka dots, kept sparse so the artwork stays clean.
    for cx, cy, r in [(80, 90, 10), (560, 80, 12), (90, 300, 8),
                      (555, 250, 9), (150, 140, 6), (480, 120, 7)]:
        canvas.circle(cx, cy, r, DOT)
    # Wooden table the buddy sits on.
    canvas.rect(0, 520, WIDTH - 1, HEIGHT - 1, TABLE_TOP)
    canvas.rect(0, 520, WIDTH - 1, 528, TABLE_DARK)
    for y in (560, 600):
        canvas.rect(0, y, WIDTH - 1, y + 1, TABLE_LINE)
    canvas.ellipse(320, 528, 210, 22, RUG)


def draw_robot(canvas):
    # Antenna with a pink heart tip.
    canvas.thick_line(320, 148, 320, 196, 7, OUTLINE)
    canvas.heart(320, 132, 26, BLUSH)
    # Little gold ears on the sides of the head.
    canvas.circle(178, 268, 20, GOLD)
    canvas.circle(462, 268, 20, GOLD)
    canvas.circle(178, 268, 12, (255, 220, 140))
    canvas.circle(462, 268, 12, (255, 220, 140))
    # Head: a friendly rounded mint square with a light cap on top.
    canvas.rounded_rect(196, 196, 444, 348, 52, OUTLINE)
    canvas.rounded_rect(202, 202, 438, 342, 48, BODY)
    canvas.rounded_rect(202, 202, 438, 254, 48, BODY_LIGHT)
    # Big sparkling eyes.
    for cx in (268, 372):
        canvas.ellipse(cx, 272, 26, 34, OUTLINE)
        canvas.ellipse(cx, 272, 22, 30, (255, 255, 255))
        canvas.ellipse(cx, 276, 15, 21, OUTLINE)
        canvas.circle(cx - 6, 262, 6, (255, 255, 255))
        canvas.circle(cx + 7, 286, 3, (255, 255, 255))
    # Blush cheeks and a happy open smile.
    canvas.ellipse(232, 312, 18, 11, BLUSH)
    canvas.ellipse(408, 312, 18, 11, BLUSH)
    canvas.arc(320, 296, 26, 0.15 * math.pi, 0.85 * math.pi, 7, OUTLINE)
    # Body with a cream belly panel and a heart emblem.
    canvas.rounded_rect(232, 348, 408, 500, 44, OUTLINE)
    canvas.rounded_rect(238, 354, 402, 494, 40, BODY)
    canvas.rounded_rect(262, 378, 378, 470, 28, (255, 248, 232))
    canvas.heart(320, 404, 30, BLUSH)
    canvas.circle(284, 448, 6, GOLD)
    canvas.circle(320, 448, 6, GOLD)
    canvas.circle(356, 448, 6, GOLD)
    # Little feet peeking under the body.
    canvas.rounded_rect(248, 486, 296, 516, 14, OUTLINE)
    canvas.rounded_rect(344, 486, 392, 516, 14, OUTLINE)
    canvas.rounded_rect(252, 490, 292, 512, 12, BODY_DARK)
    canvas.rounded_rect(348, 490, 388, 512, 12, BODY_DARK)


def draw_coffee(canvas):
    # Saucer, then the cup the buddy holds with both hands.
    canvas.ellipse(320, 486, 92, 16, CUP_SHADE)
    canvas.ellipse(320, 482, 92, 16, CUP)
    canvas.ellipse(320, 480, 78, 12, (255, 255, 255))
    # Cup body: tapered, white with a mint band.
    for y in range(392, 482):
        t = (y - 392) / 90
        half = int(58 + 14 * t)
        for x in range(320 - half, 320 + half + 1):
            canvas.set(x, y, CUP)
    canvas.rounded_rect(258, 392, 382, 400, 4, CUP)
    canvas.rect(262, 424, 378, 444, BODY_LIGHT)
    canvas.heart(320, 434, 14, BLUSH)
    # Coffee surface with a latte heart, tucked inside the cup rim.
    canvas.ellipse(320, 394, 52, 10, COFFEE)
    canvas.ellipse(320, 393, 44, 8, (122, 74, 38))
    canvas.heart(320, 391, 12, FOAM)
    # A soft shine stripe down the cup's left side.
    canvas.thick_line(276, 404, 272, 470, 8, (255, 255, 255))
    # Handle on the right side of the cup.
    canvas.arc(384, 436, 22, -0.5 * math.pi, 0.5 * math.pi, 9, OUTLINE)
    canvas.arc(384, 436, 22, -0.5 * math.pi, 0.5 * math.pi, 5, CUP)
    # Arms reaching forward, hands resting on the cup.
    canvas.thick_line(244, 400, 268, 436, 26, OUTLINE)
    canvas.thick_line(244, 400, 268, 436, 18, BODY)
    canvas.thick_line(396, 400, 372, 436, 26, OUTLINE)
    canvas.thick_line(396, 400, 372, 436, 18, BODY)
    canvas.circle(268, 438, 15, BODY_DARK)
    canvas.circle(372, 438, 15, BODY_DARK)
    # Rising steam curls, drawn as soft wavy dotted lines.
    for base_x, phase in ((296, 0.0), (344, 1.6)):
        for step in range(60):
            t = step / 60
            x = int(base_x + 10 * math.sin(t * 5 + phase))
            y = int(384 - t * 64)
            canvas.circle(x, y, 4, STEAM)
    # Coffee beans and sparkles scattered on the table.
    for cx, cy in ((120, 560), (520, 566), (180, 596), (470, 600)):
        canvas.ellipse(cx, cy, 12, 8, BEAN)
        canvas.thick_line(cx - 6, cy - 4, cx + 6, cy + 4, 3, (60, 35, 18))
    for cx, cy in ((96, 470), (548, 440), (500, 180), (120, 210)):
        canvas.circle(cx, cy, 4, SPARKLE)
        canvas.circle(cx, cy, 2, (255, 255, 255))


def encode_png(canvas):
    """Encode the canvas as a PNG (filter 0 rows, zlib, struct chunks)."""
    raw = bytearray()
    for y in range(canvas.height):
        raw.append(0)
        start = y * canvas.width * 3
        raw += canvas.pixels[start:start + canvas.width * 3]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.width, canvas.height,
                                      8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def png_dimensions(path):
    with open(path, "rb") as handle:
        header = handle.read(33)
    if len(header) < 33 or header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file: bad signature")
    if header[12:16] != b"IHDR":
        raise ValueError("not a PNG file: missing IHDR chunk")
    return struct.unpack(">II", header[16:24])


def main():
    canvas = Canvas(WIDTH, HEIGHT)
    draw_background(canvas)
    draw_robot(canvas)
    draw_coffee(canvas)

    png = encode_png(canvas)
    if len(png) > MAX_BYTES:
        print(f"error: PNG is {len(png)} bytes, over 1 MiB limit", file=sys.stderr)
        return 1

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output = os.path.join(OUTPUT_DIR, OUTPUT_NAME)
    with open(output, "wb") as handle:
        handle.write(png)
    os.chmod(output, 0o644)

    width, height = png_dimensions(output)
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        print(f"error: image is {width}x{height}, over 1024x1024 limit",
              file=sys.stderr)
        return 1
    print(f"wrote {output}: {len(png)} bytes, {width}x{height} PNG")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
