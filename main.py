"""World's worst alarm clock vs. an orange cat who will not wake up.

Pure-stdlib SDF renderer, 1024x1024 PNG to /output/entry.png.
Scene: a frantic red twin-bell alarm clock (megaphone, feather, sweat,
ringing bells) is being used as a pillow by a huge blissfully asleep
orange cat whose paw rests on the snooze button. No caption text.
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def blend(px, py, color, alpha):
    if alpha <= 0.0:
        return
    i = (py * W + px) * 3
    ia = 1.0 - alpha
    buf[i] = int(buf[i] * ia + color[0] * alpha)
    buf[i + 1] = int(buf[i + 1] * ia + color[1] * alpha)
    buf[i + 2] = int(buf[i + 2] * ia + color[2] * alpha)


def fill(sdf, bbox, color, soft=1.6):
    pad = int(soft) + 3
    x0 = max(0, int(bbox[0]) - pad)
    y0 = max(0, int(bbox[1]) - pad)
    x1 = min(W - 1, int(bbox[2]) + pad)
    y1 = min(H - 1, int(bbox[3]) + pad)
    for py in range(y0, y1 + 1):
        for px in range(x0, x1 + 1):
            a = clamp(0.5 - sdf(px + 0.5, py + 0.5) / (2.0 * soft))
            if a > 0.0:
                blend(px, py, color, a)


def circle(cx, cy, r):
    return lambda x, y: math.hypot(x - cx, y - cy) - r


def ellipse(cx, cy, rx, ry, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    m = min(rx, ry)

    def sdf(x, y):
        dx, dy = x - cx, y - cy
        u = (dx * c + dy * s) / rx
        v = (-dx * s + dy * c) / ry
        return (math.hypot(u, v) - 1.0) * m
    return sdf


def capsule(x0, y0, x1, y1, r):
    vx, vy = x1 - x0, y1 - y0
    vv = vx * vx + vy * vy

    def sdf(x, y):
        t = clamp(((x - x0) * vx + (y - y0) * vy) / vv)
        return math.hypot(x - (x0 + vx * t), y - (y0 + vy * t)) - r
    return sdf


def rrect(cx, cy, hw, hh, rad, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)

    def sdf(x, y):
        dx, dy = x - cx, y - cy
        u = abs(dx * c + dy * s) - (hw - rad)
        v = abs(-dx * s + dy * c) - (hh - rad)
        return math.hypot(max(u, 0.0), max(v, 0.0)) + min(max(u, v), 0.0) - rad
    return sdf


def polygon(pts):
    def sdf(x, y):
        d, inside, n = 1e18, False, len(pts)
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            vx, vy = bx - ax, by - ay
            t = clamp(((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy))
            d = min(d, math.hypot(x - (ax + vx * t), y - (ay + vy * t)))
            if (ay > y) != (by > y) and x < ax + (y - ay) * vx / vy:
                inside = not inside
        return -d if inside else d
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return sdf, (min(xs) - 3, min(ys) - 3, max(xs) + 3, max(ys) + 3)


def ring(cx, cy, r, thick, a0=-9.0, a1=9.0):
    def sdf(x, y):
        ang = math.atan2(y - cy, x - cx)
        if ang < a0 or ang > a1:
            return 1e6
        return abs(math.hypot(x - cx, y - cy) - r) - thick / 2.0
    return sdf


def arc_pts(cx, cy, r, a0, a1, n=24):
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n),
             cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def stroke(pts, r, color):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        fill(capsule(x0, y0, x1, y1, r),
             (min(x0, x1) - r - 4, min(y0, y1) - r - 4,
              max(x0, x1) + r + 4, max(y0, y1) + r + 4), color)


INK = (43, 32, 48)
ORANGE = (245, 140, 45)
ORANGE_D = (214, 102, 28)
CREAM = (255, 238, 205)
RED = (220, 48, 52)
RED_D = (168, 30, 40)
YELLOW = (252, 196, 64)
TEAL = (36, 138, 140)


def background():
    for py in range(H):
        t = py / H
        col = (int(34 + 62 * t), int(58 + 62 * t), int(96 + 54 * t))
        row = py * W * 3
        for px in range(W):
            i = row + px * 3
            buf[i], buf[i + 1], buf[i + 2] = col
    # dawn window, top-left, sun already up (it is LATE)
    fill(rrect(168, 178, 128, 148, 18), (30, 20, 310, 340), (24, 38, 66))
    fill(rrect(168, 178, 112, 132, 12), (48, 38, 292, 322), (255, 196, 110))
    fill(circle(214, 150, 52), (156, 92, 272, 208), (255, 236, 160))
    for sx, sy in ((92, 96), (120, 250), (258, 262)):
        fill(ellipse(sx, sy, 44, 16), (40, 76, 330, 290), (255, 220, 170))
    fill(capsule(168, 46, 168, 310, 7), (154, 40, 182, 316), (24, 38, 66))
    fill(capsule(56, 178, 280, 178, 7), (50, 164, 286, 192), (24, 38, 66))
    # wall stars / picture of a fish (the cat's dream, framed)
    fill(rrect(838, 150, 108, 82, 10), (722, 60, 954, 240), (24, 38, 66))
    fill(rrect(838, 150, 92, 66, 8), (740, 78, 936, 222), (170, 222, 232))
    body, bb = polygon([(772, 150), (838, 112), (900, 150), (838, 188)])
    fill(body, bb, (240, 120, 90))
    tail, bb = polygon([(896, 150), (934, 118), (934, 182)])
    fill(tail, bb, (240, 120, 90))
    fill(circle(806, 140, 8), (794, 128, 818, 152), INK)
    # bed: headboard, mattress, blanket
    fill(rrect(512, 700, 500, 66, 30), (4, 626, 1020, 774), (96, 62, 52))
    fill(rrect(512, 812, 512, 96, 36), (-8, 708, 1032, 916), (250, 244, 228))
    fill(rrect(560, 918, 512, 118, 40), (40, 792, 1032, 1032), TEAL)
    fill(rrect(560, 862, 512, 30, 14), (40, 824, 1032, 900), (52, 164, 162))
    for gx in range(120, 1000, 120):
        fill(circle(gx, 952, 15), (gx - 19, 933, gx + 19, 971), (240, 210, 110))
    # big pillow under the cat
    fill(ellipse(650, 742, 330, 92, -0.04), (312, 640, 990, 850), (255, 250, 238))
    fill(ellipse(650, 728, 316, 80, -0.04), (326, 640, 976, 818), (255, 255, 248))


def props():
    # tipped-over water bucket + puddle (already tried that)
    fill(ellipse(150, 952, 118, 26), (26, 918, 278, 986), (120, 196, 232))
    bucket, bb = polygon([(86, 856), (196, 836), (176, 930), (104, 942)])
    fill(bucket, bb, (150, 164, 182))
    fill(ellipse(141, 846, 58, 16, -0.18), (76, 816, 208, 878), (196, 210, 226))
    # empty coffee mug on its side, last drop escaping
    fill(rrect(906, 906, 52, 40, 12, 1.35), (838, 838, 978, 978), (240, 90, 90))
    fill(ring(946, 878, 26, 11), (912, 844, 984, 914), (240, 90, 90))
    fill(ellipse(856, 952, 44, 12), (806, 934, 906, 970), (110, 66, 40))
    # broken drum + snapped sticks (also tried that)
    fill(ellipse(452, 946, 74, 30), (370, 908, 534, 984), (226, 70, 80))
    fill(ellipse(452, 928, 74, 28), (370, 892, 534, 962), (252, 244, 224))
    stroke([(398, 902), (452, 866), (486, 880)], 8, (196, 150, 96))
    stroke([(520, 906), (566, 864), (596, 884)], 8, (196, 150, 96))


def alarm():
    cx, cy, r = 292, 682, 158
    # kicking legs + shoes
    stroke([(cx - 78, cy + 128), (cx - 116, cy + 196)], 17, INK)
    stroke([(cx + 74, cy + 130), (cx + 128, cy + 178)], 17, INK)
    fill(ellipse(cx - 128, cy + 206, 44, 20, 0.3), (cx - 180, cy + 176, cx - 76, cy + 238), INK)
    fill(ellipse(cx + 142, cy + 186, 44, 20, -0.35), (cx + 90, cy + 154, cx + 194, cy + 218), INK)
    # left arm waving a megaphone at the cat
    stroke([(cx - 138, cy + 30), (cx - 196, cy - 44)], 16, INK)
    cone, bb = polygon([(cx - 228, cy - 128), (cx - 228, cy - 18),
                        (cx - 166, cy - 56), (cx - 166, cy - 90)])
    fill(cone, bb, YELLOW)
    fill(ellipse(cx - 228, cy - 73, 17, 56), (cx - 252, cy - 136, cx - 204, cy - 10), (255, 220, 130))
    fill(ellipse(cx - 228, cy - 73, 9, 38), (cx - 242, cy - 118, cx - 214, cy - 28), RED_D)
    for rr in (30, 52):
        fill(ring(cx - 234, cy - 73, rr, 9, -2.75, -1.95),
             (cx - 234 - rr - 8, cy - 73 - rr - 8, cx - 234 + 8, cy - 73 + rr + 8),
             (255, 226, 150))
    # bells (tilted, vibrating) + hammer
    for bx, tilt in ((cx - 104, -0.55), (cx + 104, 0.55)):
        fill(ellipse(bx, cy - 158, 74, 46, tilt),
             (bx - 86, cy - 216, bx + 86, cy - 100), YELLOW)
        fill(ellipse(bx, cy - 146, 74, 20, tilt),
             (bx - 86, cy - 176, bx + 86, cy - 116), (214, 152, 36))
    stroke([(cx, cy - 150), (cx + 26, cy - 196)], 10, INK)
    fill(circle(cx + 32, cy - 202, 19), (cx + 9, cy - 225, cx + 55, cy - 179), RED)
    # ringing motion arcs around both bells
    for bx in (cx - 104, cx + 104):
        for rr in (96, 126):
            fill(ring(bx, cy - 158, rr, 10, -2.5, -0.65),
                 (bx - rr - 8, cy - 158 - rr - 8, bx + rr + 8, cy - 100),
                 (255, 226, 150))
    # body + face
    fill(circle(cx, cy, r + 10), (cx - r - 16, cy - r - 16, cx + r + 16, cy + r + 16), RED_D)
    fill(circle(cx, cy, r), (cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6), RED)
    fill(circle(cx, cy, r - 34), (cx - r + 28, cy - r + 28, cx + r - 28, cy + r - 28), CREAM)
    for k in range(12):
        a = k * math.pi / 6.0
        x0, y0 = cx + 96 * math.cos(a), cy + 96 * math.sin(a)
        x1, y1 = cx + 112 * math.cos(a), cy + 112 * math.sin(a)
        stroke([(x0, y0), (x1, y1)], 7 if k % 3 == 0 else 4, INK)
    # hands: seven o'clock and LATE
    stroke([(cx, cy), (cx, cy - 88)], 11, INK)
    stroke([(cx, cy), (cx - 62, cy + 44)], 13, INK)
    fill(circle(cx, cy, 13), (cx - 17, cy - 17, cx + 17, cy + 17), RED)
    # desperate face: wide eyes looking up at the cat, screaming mouth
    for ex in (cx - 52, cx + 52):
        fill(ellipse(ex, cy - 44, 27, 34), (ex - 33, cy - 84, ex + 33, cy - 4), (255, 255, 255))
        fill(circle(ex + 6, cy - 58, 12), (ex - 10, cy - 74, ex + 22, cy - 42), INK)
        fill(circle(ex + 10, cy - 63, 4), (ex + 2, cy - 71, ex + 18, cy - 55), (255, 255, 255))
    stroke(arc_pts(cx - 52, cy - 92, 30, 3.5, 5.9), 8, INK)   # raised brows
    stroke(arc_pts(cx + 52, cy - 92, 30, 3.5, 5.9), 8, INK)
    fill(ellipse(cx, cy + 62, 34, 44), (cx - 40, cy + 12, cx + 40, cy + 112), (96, 28, 40))
    fill(ellipse(cx, cy + 86, 22, 20), (cx - 26, cy + 62, cx + 26, cy + 110), (238, 110, 120))
    # sweat drops flying off
    for sx, sy, sr in ((cx - 168, cy - 120, 15), (cx + 172, cy - 96, 13),
                       (cx - 186, cy - 30, 11), (cx + 188, cy - 8, 11)):
        drop, bb = polygon([(sx, sy - sr * 1.7), (sx + sr, sy + sr * 0.6),
                            (sx - sr, sy + sr * 0.6)])
        fill(drop, bb, (140, 214, 248))
        fill(circle(sx, sy + sr * 0.35, sr * 0.82),
             (sx - sr, sy - sr, sx + sr, sy + sr * 1.3), (140, 214, 248))
    # right arm disappears behind the cat, still pushing (hopeless)


def cat():
    # tail curling up the right side, striped
    tail = [(884, 700), (946, 620), (950, 500), (906, 404), (836, 356)]
    stroke(tail, 42, ORANGE)
    for tx, ty in ((940, 556), (936, 452), (876, 378)):
        fill(ellipse(tx, ty, 46, 20, 0.5), (tx - 54, ty - 34, tx + 54, ty + 34), ORANGE_D)
    fill(circle(836, 356, 44), (788, 308, 884, 404), CREAM)
    # huge loaf body
    fill(ellipse(668, 626, 308, 196, -0.05), (352, 422, 984, 832), ORANGE_D)
    fill(ellipse(668, 612, 308, 196, -0.05), (352, 408, 984, 818), ORANGE)
    fill(ellipse(700, 690, 220, 112, -0.05), (472, 570, 928, 810), (255, 196, 120))
    for sx, sy, rot in ((640, 452, 0.25), (740, 440, 0.1), (838, 470, -0.2),
                        (560, 470, 0.45), (892, 548, -0.5)):
        fill(ellipse(sx, sy, 20, 58, rot), (sx - 52, sy - 72, sx + 52, sy + 72), ORANGE_D)
    # dangling front paw over the mattress edge
    stroke([(560, 720), (548, 830)], 44, ORANGE)
    fill(ellipse(546, 852, 52, 40), (488, 806, 604, 898), CREAM)
    for tx in (522, 546, 570):
        stroke([(tx, 832), (tx, 862)], 5, ORANGE_D)
    # head resting blissfully toward the alarm
    hx, hy, hr = 472, 472, 172
    for ex, sgn in ((hx - 118, -1), (hx + 118, 1)):
        ear, bb = polygon([(ex - 62, hy - 96), (ex + sgn * 26, hy - 216),
                           (ex + 66, hy - 78)])
        fill(ear, bb, ORANGE)
        inner, bb = polygon([(ex - 30, hy - 104), (ex + sgn * 18, hy - 176),
                             (ex + 36, hy - 92)])
        fill(inner, bb, (250, 168, 168))
    fill(circle(hx, hy, hr + 8), (hx - hr - 14, hy - hr - 14, hx + hr + 14, hy + hr + 14), ORANGE_D)
    fill(circle(hx, hy, hr), (hx - hr - 6, hy - hr - 6, hx + hr + 6, hy + hr + 6), ORANGE)
    fill(ellipse(hx, hy + 84, 108, 76), (hx - 114, hy + 2, hx + 114, hy + 166), CREAM)
    for sx, rot in ((hx - 52, 0.3), (hx, 0.0), (hx + 52, -0.3)):
        fill(ellipse(sx, hy - 138, 15, 44, rot), (sx - 42, hy - 192, sx + 42, hy - 84), ORANGE_D)
    for sx, sy in ((hx - 142, hy + 30), (hx + 142, hy + 30)):
        fill(ellipse(sx, sy, 34, 14, 0.5 if sx < hx else -0.5),
             (sx - 44, sy - 30, sx + 44, sy + 30), ORANGE_D)
    # earplug in the near ear (of course)
    fill(circle(hx - 150, hy - 66, 22), (hx - 176, hy - 92, hx - 124, hy - 40), (90, 200, 220))
    fill(circle(hx - 150, hy - 66, 11), (hx - 165, hy - 81, hx - 135, hy - 51), (52, 150, 180))
    # shut, contented eyes (happy arcs), tiny nose, smug mouth
    stroke(arc_pts(hx - 72, hy - 18, 40, 0.25, math.pi - 0.25), 11, INK)
    stroke(arc_pts(hx + 72, hy - 18, 40, 0.25, math.pi - 0.25), 11, INK)
    nose, bb = polygon([(hx - 20, hy + 44), (hx + 20, hy + 44), (hx, hy + 68)])
    fill(nose, bb, (240, 110, 130))
    stroke(arc_pts(hx - 26, hy + 66, 27, 0.15, math.pi * 0.85), 8, INK)
    stroke(arc_pts(hx + 26, hy + 66, 27, 0.15, math.pi * 0.85), 8, INK)
    fill(ellipse(hx - 118, hy + 62, 34, 20), (hx - 158, hy + 36, hx - 78, hy + 88), (252, 170, 150))
    fill(ellipse(hx + 118, hy + 62, 34, 20), (hx + 78, hy + 36, hx + 158, hy + 88), (252, 170, 150))
    for sgn in (-1, 1):
        for k, dy in enumerate((-14, 6, 26)):
            stroke([(hx + sgn * 92, hy + 52 + dy * 0.4),
                    (hx + sgn * 196, hy + 40 + dy)], 5, (255, 250, 240))
    # paw stretched out, resting exactly on the snooze button
    stroke([(hx - 96, hy + 128), (330, 540)], 46, ORANGE)
    fill(ellipse(306, 532, 62, 44, -0.25), (238, 482, 376, 584), CREAM)
    for tx in (276, 304, 332):
        stroke([(tx, 510), (tx - 4, 540)], 5, ORANGE_D)
    # snooze button being pressed (drawn over paw edge, squashed)
    fill(rrect(306, 500, 40, 15, 8), (260, 480, 352, 522), (120, 120, 140))
    # drifting sleep bubbles (no text of any kind in the picture)
    for zx, zy, zs in ((648, 312, 17), (706, 240, 25), (762, 172, 34)):
        fill(ring(zx, zy, zs, 7), (zx - zs - 8, zy - zs - 8, zx + zs + 8, zy + zs + 8),
             (214, 236, 255))
        fill(circle(zx - zs * 0.35, zy - zs * 0.35, zs * 0.22),
             (zx - zs, zy - zs, zx, zy), (214, 236, 255))


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for py in range(H):
        raw.append(0)
        raw += buf[py * stride:(py + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    background()
    props()
    alarm()
    cat()
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png("/output/entry.png")
    except OSError:
        size = write_png("entry.png")
    print(f"alarm-cat 1024x1024 PNG bytes={size}")


if __name__ == "__main__":
    main()
