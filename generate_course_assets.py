import math
import pathlib
import struct
import zlib

WIDTH = 900
HEIGHT = 500
OUT = pathlib.Path(__file__).parent / "assets"
OUT.mkdir(exist_ok=True)


def chunk(kind, data):
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def write_png(path, pixels):
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for r, g, b in row:
            raw.extend((max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))))
    png = bytearray(b"\x89PNG\r\n\x1a\n")
    png.extend(chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)))
    png.extend(chunk(b"IDAT", zlib.compress(bytes(raw), 1)))
    png.extend(chunk(b"IEND", b""))
    path.write_bytes(png)


def lerp(a, b, t):
    return int(a + (b - a) * t)


def blend(base, color, alpha):
    return tuple(lerp(base[i], color[i], alpha) for i in range(3))


def make_canvas(seed, light=False):
    pixels = []
    for y in range(HEIGHT):
        row = []
        for x in range(WIDTH):
            gx = x / WIDTH
            gy = y / HEIGHT
            if light:
                color = (lerp(238, 250, gy), lerp(246, 252, gx), lerp(248, 255, gy))
            else:
                color = (lerp(7, 28, gx), lerp(25, 58, gy), lerp(42, 62, gx))
            row.append(color)
        pixels.append(row)
    return pixels


def circle(pixels, cx, cy, r, color, alpha=1):
    r2 = r * r
    for y in range(max(0, cy - r), min(HEIGHT, cy + r)):
        for x in range(max(0, cx - r), min(WIDTH, cx + r)):
            d = (x - cx) ** 2 + (y - cy) ** 2
            if d <= r2:
                edge = min(1, (r - math.sqrt(d)) / 8)
                pixels[y][x] = blend(pixels[y][x], color, alpha * max(0.25, edge))


def rect(pixels, x0, y0, x1, y1, color, alpha=1):
    for y in range(max(0, y0), min(HEIGHT, y1)):
        for x in range(max(0, x0), min(WIDTH, x1)):
            pixels[y][x] = blend(pixels[y][x], color, alpha)


def line(pixels, x0, y0, x1, y1, color, thickness=2, alpha=1):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        t = i / steps
        x = int(x0 + (x1 - x0) * t)
        y = int(y0 + (y1 - y0) * t)
        circle(pixels, x, y, thickness, color, alpha)


def network(pixels, seed):
    points = []
    for i in range(42):
        x = 120 + ((i * 97 + seed * 31) % 650)
        y = 70 + ((i * 53 + seed * 67) % 350)
        points.append((x, y))
    for i, a in enumerate(points):
        for j, b in enumerate(points[i + 1 : i + 5]):
            if (i + j + seed) % 2 == 0:
                line(pixels, a[0], a[1], b[0], b[1], (0, 210, 205), 1, 0.42)
    for x, y in points:
        circle(pixels, x, y, 5, (77, 255, 242), 0.9)
    circle(pixels, 450, 245, 92, (0, 230, 222), 0.22)


def dashboard(pixels):
    rect(pixels, 100, 80, 800, 420, (6, 36, 48), 0.8)
    for i in range(5):
        rect(pixels, 145, 130 + i * 46, 390 + i * 24, 148 + i * 46, (76, 230, 220), 0.28)
    for i, h in enumerate([95, 140, 78, 170, 118]):
        rect(pixels, 470 + i * 58, 350 - h, 500 + i * 58, 350, (0, 211, 205), 0.68)
    line(pixels, 470, 310, 760, 190, (136, 255, 242), 4, 0.8)


def orbit(pixels, seed):
    for r in [62, 104, 146]:
        for a in range(0, 360, 3):
            rad = math.radians(a)
            x = int(450 + math.cos(rad) * r * 1.65)
            y = int(250 + math.sin(rad) * r * 0.62)
            if (a + seed) % 11 == 0:
                circle(pixels, x, y, 2, (90, 244, 235), 0.55)
    circle(pixels, 450, 250, 68, (0, 220, 212), 0.35)


def roads(pixels):
    for i in range(16):
        x = 40 + i * 70
        line(pixels, x, 500, x + 190, 0, (34, 235, 224), 2, 0.48)
    rect(pixels, 0, 320, 900, 500, (8, 13, 15), 0.28)


def cube(pixels):
    for i in range(16):
        rect(pixels, 260 + i * 12, 130 + i * 8, 640 - i * 8, 360 - i * 7, (12, 25, 36), 0.4)
    for i in range(8):
        line(pixels, 280 + i * 42, 160, 395 + i * 27, 372, (0, 221, 210), 2, 0.55)
        line(pixels, 640 - i * 38, 160, 500 - i * 22, 372, (0, 221, 210), 2, 0.35)
    circle(pixels, 450, 260, 48, (0, 230, 222), 0.45)


assets = {
    "course-ai.png": lambda p: network(p, 1),
    "course-retro.png": dashboard,
    "course-ethics.png": lambda p: orbit(p, 4),
    "course-data.png": lambda p: dashboard(p),
    "course-math.png": lambda p: orbit(p, 8),
    "course-ml.png": lambda p: network(p, 11),
    "course-supervised.png": lambda p: dashboard(p),
    "course-robot.png": lambda p: roads(p),
    "course-nlp.png": lambda p: network(p, 21),
    "course-vision.png": lambda p: cube(p),
    "course-detection.png": lambda p: roads(p),
    "course-gan.png": lambda p: orbit(p, 16),
}

for name, painter in assets.items():
    canvas = make_canvas(seed=len(name), light=name in {"course-data.png", "course-math.png"})
    painter(canvas)
    write_png(OUT / name, canvas)
    print(OUT / name)
