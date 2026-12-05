#!/usr/bin/env python3
import math
import os
import struct
import subprocess
import sys
import zlib

FPS = 30
ARROW = [(0, 0), (0, 52), (12, 40), (21, 60), (29, 56), (20, 37), (37, 37)]


def png(path, width, height, pixel):
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            row.extend(pixel(x, y))
        rows.append(bytes(row))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


def inside(px, py, poly):
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def distance(px, py, poly):
    best = 1e9
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - x1 - t * dx, py - y1 - t * dy))
    return best


def arrow(x, y):
    fill = edge = 0
    for sx in (0.25, 0.75):
        for sy in (0.25, 0.75):
            px, py = x - 4 + sx, y - 4 + sy
            if inside(px, py, ARROW):
                fill += 1
            elif distance(px, py, ARROW) < 3.2:
                edge += 1
    alpha = (fill + edge) * 255 // 4
    shade = 255 * edge // max(1, fill + edge) if fill + edge else 0
    return (shade, shade, shade, alpha)


def ring(x, y):
    d = math.hypot(x - 60, y - 60)
    alpha = max(0, 1 - abs(d - 46) / 5)
    return (255, 255, 255, int(200 * alpha))


def smooth(u):
    return "pow(min(max(%s,0),1),2)*(3-2*min(max(%s,0),1))" % (u, u)


def segment(out, base, seconds, start, end=None, wait=0.0, click=None, assets="."):
    end = end or start
    travel = max(0.01, seconds - wait)
    ease = smooth("(t-%s)/%s" % (wait, travel))
    x = "%d+(%d)*%s" % (start[0] - 4, end[0] - start[0], ease)
    y = "%d+(%d)*%s" % (start[1] - 4, end[1] - start[1], ease)
    inputs = ["-loop", "1", "-t", str(seconds), "-i", base, "-loop", "1", "-t", str(seconds), "-i", os.path.join(assets, "cursor.png")]
    graph = "[0:v]format=rgba[b];[b][1:v]overlay=x='%s':y='%s'[v]" % (x, y)
    if click:
        inputs += ["-loop", "1", "-t", str(seconds), "-i", os.path.join(assets, "ring.png")]
        graph = "[0:v]format=rgba[b];[b][2:v]overlay=x=%d:y=%d[r];[r][1:v]overlay=x='%s':y='%s'[v]" % (click[0] - 60, click[1] - 60, x, y)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[v]", "-r", str(FPS),
                    "-c:v", "libx264", "-crf", "10", "-preset", "fast", "-pix_fmt", "yuv444p", out], check=True)


def camera(src, out, box, into, back, ramp, crop=None):
    left, top, wide = box
    graph = ""
    if crop:
        graph = "crop=%d:%d:%d:%d," % (crop[2], crop[3], crop[0], crop[1])
        left, top = left - crop[0], top - crop[1]
    t = "(in-1)/%d" % FPS
    near = "pow(%d/W,%s-%s)" % (wide, smooth("(%s-%s)/%s" % (t, into, ramp)), smooth("(%s-%s)/%s" % (t, back, ramp)))
    slide = "(1-%s)/(1-%d/W)" % (near, wide)
    x0, y0 = "%d*%s" % (left, slide), "%d*%s" % (top, slide)
    x1, y1 = "%s+W*%s" % (x0, near), "%s+H*%s" % (y0, near)
    graph += "perspective=x0='%s':y0='%s':x1='%s':y1='%s':x2='%s':y2='%s':x3='%s':y3='%s':interpolation=cubic:eval=frame" % (
        x0, y0, x1, y0, x0, y1, x1, y1)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-reinit_filter", "0", "-i", src, "-vf", graph, "-r", str(FPS),
                    "-c:v", "libx264", "-crf", "10", "-preset", "fast", "-pix_fmt", "yuv444p", out], check=True)


def numbers(text):
    return tuple(int(v) for v in text.split(","))


def main():
    shots, out = sys.argv[1], sys.argv[2]
    row_a, row_b = numbers(sys.argv[3]), numbers(sys.argv[4])
    box = numbers(sys.argv[5]) if len(sys.argv) > 5 else None
    crop = numbers(sys.argv[6]) if len(sys.argv) > 6 else None
    rest = (row_a[0] - 520, row_a[1] + 560)
    os.makedirs(out, exist_ok=True)
    png(os.path.join(out, "cursor.png"), 48, 70, arrow)
    png(os.path.join(out, "ring.png"), 120, 120, ring)
    shot = lambda name: os.path.join(shots, name + ".png")
    plan = [
        ("a", shot("s0"), 2.0, rest, row_a, 0.7, None),
        ("b", shot("s0"), 0.3, row_a, None, 0.0, None),
        ("c", shot("s1"), 0.3, row_a, None, 0.0, row_a),
        ("d", shot("s_api"), 3.2, row_a, row_b, 2.4, None),
        ("e", shot("s_api"), 0.25, row_b, None, 0.0, None),
        ("f", shot("s_api1"), 0.3, row_b, None, 0.0, row_b),
        ("g", shot("s_docs"), 2.4, row_b, None, 0.0, None),
    ]
    listing = os.path.join(out, "parts.txt")
    with open(listing, "w") as f:
        for name, base, seconds, start, end, wait, click in plan:
            part = os.path.join(out, "part_%s.mp4" % name)
            segment(part, base, seconds, start, end, wait, click, out)
            f.write("file '%s'\n" % part)
    full, flat = os.path.join(out, "full.mp4"), os.path.join(out, "flat.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy",
                    flat if box else full], check=True)
    if box:
        camera(flat, full, box, 0.5, sum(part[2] for part in plan[:3]) + 0.25, 1.0, crop)
    print(full)


if __name__ == "__main__":
    main()
