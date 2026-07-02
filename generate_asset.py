import math
import pathlib
import struct
import zlib

WIDTH = 1200
HEIGHT = 860


def lerp(a, b, t):
    return int(a + (b - a) * t)


def blend(base, color, alpha):
    return tuple(lerp(base[i], color[i], alpha) for i in range(3))


pixels = []
for y in range(HEIGHT):
    row = []
    for x in range(WIDTH):
        t = y / HEIGHT
        color = (lerp(238, 255, t), lerp(248, 252, t), lerp(255, 248, t))
        row.append(color)
    pixels.append(row)


def rect(x0, y0, x1, y1, color, radius=0, alpha=1.0):
    for y in range(max(0, y0), min(HEIGHT, y1)):
        for x in range(max(0, x0), min(WIDTH, x1)):
            if radius:
                dx = max(x0 + radius - x, 0, x - (x1 - radius - 1))
                dy = max(y0 + radius - y, 0, y - (y1 - radius - 1))
                if dx * dx + dy * dy > radius * radius:
                    continue
            pixels[y][x] = blend(pixels[y][x], color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    r2 = r * r
    for y in range(max(0, cy - r), min(HEIGHT, cy + r)):
        for x in range(max(0, cx - r), min(WIDTH, cx + r)):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if d2 <= r2:
                edge = min(1, (r - math.sqrt(d2)) / 6)
                pixels[y][x] = blend(pixels[y][x], color, alpha * max(0.25, edge))


def line(x0, y0, x1, y1, color, thickness=4):
    steps = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(steps + 1):
        t = i / max(1, steps)
        x = int(x0 + (x1 - x0) * t)
        y = int(y0 + (y1 - y0) * t)
        circle(x, y, thickness, color, 0.86)


blue = (31, 78, 121)
orange = (255, 107, 0)
green = (17, 122, 101)
ink = (26, 26, 46)
white = (255, 255, 255)

circle(1000, 145, 150, (255, 237, 213), 0.7)
circle(170, 690, 190, (219, 234, 254), 0.76)
circle(1020, 650, 140, (220, 252, 231), 0.68)

rect(112, 94, 1058, 760, (208, 220, 232), 34, 0.35)
rect(90, 72, 1036, 738, white, 34, 1)
rect(90, 72, 1036, 150, blue, 34, 1)
rect(90, 122, 1036, 160, blue, 0, 1)

circle(135, 112, 12, orange, 1)
circle(172, 112, 12, (255, 191, 0), 1)
circle(209, 112, 12, green, 1)
rect(720, 100, 980, 124, (233, 243, 252), 12, 0.28)

rect(130, 190, 390, 668, (240, 248, 255), 22, 1)
rect(162, 228, 335, 248, blue, 10, 0.9)
rect(162, 280, 352, 302, (205, 218, 230), 11, 1)
rect(162, 330, 318, 352, (205, 218, 230), 11, 1)
rect(162, 380, 360, 402, (205, 218, 230), 11, 1)
rect(162, 520, 338, 594, orange, 18, 1)
rect(184, 545, 316, 566, white, 10, 0.76)

rect(430, 190, 958, 425, (246, 250, 253), 24, 1)
rect(462, 225, 705, 250, blue, 12, 0.92)
rect(462, 278, 893, 294, (206, 220, 232), 8, 1)
rect(462, 315, 810, 331, (206, 220, 232), 8, 1)
rect(462, 352, 742, 368, (206, 220, 232), 8, 1)

for i, height in enumerate([92, 132, 78, 160, 118]):
    x = 510 + i * 68
    rect(x, 390 - height, x + 36, 390, [orange, green, blue, orange, green][i % 5], 8, 0.88)

rect(430, 456, 958, 668, (255, 249, 241), 24, 1)
for x, y in [(535, 560), (660, 520), (790, 580), (880, 505)]:
    circle(x, y, 34, blue, 0.9)
line(535, 560, 660, 520, green, 5)
line(660, 520, 790, 580, green, 5)
line(790, 580, 880, 505, green, 5)
rect(460, 490, 640, 512, orange, 11, 0.9)

rect(770, 520, 918, 620, white, 20, 0.85)
circle(846, 555, 34, (255, 210, 150), 1)
rect(816, 588, 876, 618, blue, 14, 0.95)

for x, y, r in [(690, 96, 5), (732, 96, 4), (774, 96, 6), (816, 96, 4), (858, 96, 5)]:
    circle(x, y, r, white, 0.75)


def png_chunk(kind, data):
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


raw = bytearray()
for row in pixels:
    raw.append(0)
    for r, g, b in row:
        raw.extend((r, g, b))

png = bytearray(b"\x89PNG\r\n\x1a\n")
png.extend(png_chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)))
png.extend(png_chunk(b"IDAT", zlib.compress(bytes(raw), 9)))
png.extend(png_chunk(b"IEND", b""))

out = pathlib.Path(__file__).parent / "assets" / "hero-learning-lab.png"
out.write_bytes(png)
print(out)
