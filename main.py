#!/usr/bin/env python3
"""One Image: The Cat Is Innocent - make.fun free bounty entry.

Deterministic Pillow render: 2x supersample then LANCZOS to 1024x1024.
Scene: smug orange tabby sits innocently beside a birthday cake with a
paw-shaped scoop missing and a trail of pink frosting pawprints leading
straight to its frosting-coated paw. No text anywhere.
"""

import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

S = 2
W = H = 1024
CW, CH = W * S, H * S
SEED = 34780271


def R(v):
    return int(round(v * S))


def P(x, y):
    return (x * S, y * S)


def B(x0, y0, x1, y1):
    return [x0 * S, y0 * S, x1 * S, y1 * S]


def vgrad(size, stops):
    w, h = size
    strip = Image.new("RGB", (1, h))
    px = strip.load()
    last = stops[-1][1]
    for y in range(h):
        t = y / (h - 1)
        col = last
        if t <= stops[0][0]:
            col = stops[0][1]
        else:
            for i in range(len(stops) - 1):
                p0, c0 = stops[i]
                p1, c1 = stops[i + 1]
                if p0 <= t <= p1:
                    f = (t - p0) / (p1 - p0) if p1 > p0 else 0.0
                    col = tuple(int(c0[k] + (c1[k] - c0[k]) * f) for k in range(3))
                    break
        px[0, y] = col
    return strip.resize(size, Image.BILINEAR)


def rot_ellipse(d, cx, cy, rx, ry, ang, fill, n=64):
    pts = []
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    for i in range(n):
        t = 2 * math.pi * i / n
        x = rx * math.cos(t)
        y = ry * math.sin(t)
        pts.append(P(cx + x * ca - y * sa, cy + x * sa + y * ca))
    d.polygon(pts, fill=fill)


def bar(d, p0, p1, w, fill):
    d.line([P(*p0), P(*p1)], fill=fill, width=R(w))
    hw = w / 2.0
    for p in (p0, p1):
        d.ellipse(B(p[0] - hw, p[1] - hw, p[0] + hw, p[1] + hw), fill=fill)


def drip(d, x, y, w, h, fill):
    d.ellipse(B(x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=fill)
    d.ellipse(B(x - w / 2, y + h - w / 2, x + w / 2, y + h + w / 2), fill=fill)
    d.rectangle(B(x - w / 2, y, x + w / 2, y + h), fill=fill)


def paw_tile(d_px, color, alpha=255):
    tile = Image.new("RGBA", (d_px, d_px), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    col = color + (alpha,)
    # wide oval pad at the bottom, then four small separated toes arcing above it
    td.ellipse([0.14 * d_px, 0.55 * d_px, 0.86 * d_px, 0.90 * d_px], fill=col)
    toes = [
        (0.170, 0.405, -16),
        (0.390, 0.310, -5),
        (0.610, 0.310, 5),
        (0.830, 0.405, 16),
    ]
    for fx, fy, ang in toes:
        rot_ellipse(td, fx * d_px, fy * d_px,
                    0.055 * d_px, 0.070 * d_px, ang, col)
    return tile


def paste_paw(canvas, cx, cy, size, color, alpha=255, angle=0.0):
    tile = paw_tile(R(size), color, alpha)
    if angle:
        tile = tile.rotate(angle, resample=Image.BICUBIC, center=(tile.width / 2, tile.height / 2))
    half = tile.width // 2
    canvas.alpha_composite(tile, (int(cx * S) - half, int(cy * S) - half))


def floor_paw(d, cx, cy, s=1.0, fill=(0, 0, 0, 255)):
    """Exact pawprint: one wide pad plus four separated toes, clear gaps between."""
    d.ellipse(B(cx - 30 * s, cy - 6 * s, cx + 30 * s, cy + 26 * s), fill=fill)
    for dx, dy in ((-36, -24), (-13, -36), (13, -36), (36, -24)):
        tx = cx + dx * s
        ty = cy + dy * s
        d.ellipse(B(tx - 10 * s, ty - 13 * s, tx + 10 * s, ty + 13 * s), fill=fill)


def soft_shadow(canvas, cx, cy, rx, ry, alpha=95, blur=28):
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    dl.ellipse(B(cx - rx, cy - ry, cx + rx, cy + ry), fill=(22, 12, 20, alpha))
    lay = lay.filter(ImageFilter.GaussianBlur(R(blur)))
    canvas.alpha_composite(lay)


def arch(d, x0, y0, x1, y1, fill):
    r = (x1 - x0) / 2.0
    d.rectangle(B(x0, y0 + r, x1, y1), fill=fill)
    d.pieslice(B(x0, y0, x1, y0 + 2 * r), 180, 360, fill=fill)


def shade_inside(layer, shapes_fn, blur=18, fill=(34, 14, 24, 74)):
    """Draw translucent right-side shade clipped to a layer's silhouette."""
    mask = layer.getchannel("A")
    sh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    shapes_fn(sd, fill)
    sh = sh.filter(ImageFilter.GaussianBlur(R(blur)))
    a = ImageChops.multiply(sh.getchannel("A"), mask)
    sh.putalpha(a)
    layer.alpha_composite(sh)


# ----------------------------------------------------------------------------
# palette
ORANGE = (233, 138, 56)
ORANGE_D = (188, 92, 34)
STRIPE = (186, 92, 36)
CREAM = (252, 238, 208)
CREAM_D = (236, 214, 178)
PINK = (240, 146, 172)
PINK_L = (250, 186, 202)
PINK_FROST = (242, 118, 164)
PINK_FROST_L = (250, 150, 188)
DEEP_PINK = (206, 66, 118)
DARK = (56, 34, 30)
RED = (186, 38, 52)
WOOD_LINE = (132, 84, 52)


def main():
    rng = random.Random(SEED)
    canvas = vgrad((CW, CH), [
        (0.0, (10, 43, 53)),
        (0.38, (28, 92, 100)),
        (0.62, (110, 178, 174)),
        (0.6836, (152, 214, 200)),
        (1.0, (172, 220, 206)),
    ]).convert("RGBA")

    # ---------------- layer 2: far wall details ----------------
    d = ImageDraw.Draw(canvas)

    # arched window / alcove behind cat (left)
    arch(d, 152, 168, 546, 706, (196, 234, 222, 120))
    d.arc(B(152, 168, 546, 562), 180, 360, fill=(240, 248, 240, 210), width=R(11))
    d.line([P(152, 365), P(152, 706)], fill=(240, 248, 240, 210), width=R(11))
    d.line([P(546, 365), P(546, 706)], fill=(240, 248, 240, 210), width=R(11))
    d.line([P(349, 168), P(349, 706)], fill=(236, 246, 238, 80), width=R(6))
    d.line([P(152, 470), P(546, 470)], fill=(236, 246, 238, 70), width=R(5))

    # skirting board
    d.rectangle(B(0, 692, W, 712), fill=(226, 234, 222, 235))
    d.line([P(0, 712), P(W, 712)], fill=(196, 206, 196, 200), width=R(4))

    # soft diagonal light shaft from upper-left
    shaft = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shaft)
    sd.polygon([P(-90, 0), P(250, 0), P(792, 702), P(414, 702)], fill=(255, 251, 232, 30))
    sd.polygon([P(-40, 0), P(120, 0), P(566, 700), P(360, 700)], fill=(255, 253, 240, 22))
    shaft = shaft.filter(ImageFilter.GaussianBlur(R(26)))
    canvas.alpha_composite(shaft)

    # ---------------- layer 4a: wood floor ----------------
    floor = vgrad((CW, CH), [
        (0.0, (118, 72, 44)),
        (0.6836, (150, 98, 62)),
        (1.0, (226, 176, 124)),
    ])
    canvas.paste(floor.crop((0, R(700), CW, CH)), (0, R(700)))
    d = ImageDraw.Draw(canvas)
    # plank seams
    for y in (762, 836, 912, 982):
        d.line([P(0, y), P(W, y)], fill=WOOD_LINE + (140,), width=R(3))
    planks = [(200, 700, 762), (640, 700, 762), (430, 762, 836), (860, 762, 836),
              (250, 836, 912), (690, 836, 912), (520, 912, 982), (900, 912, 982)]
    for x, ya, yb in planks:
        d.line([P(x, ya), P(x, yb)], fill=WOOD_LINE + (110,), width=R(3))

    # ground shadows
    soft_shadow(canvas, 318, 884, 205, 42, alpha=105, blur=30)
    soft_shadow(canvas, 728, 892, 238, 46, alpha=100, blur=30)

    # ---------------- layer 3: CAT ----------------
    cat = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cat)

    # tail curling around left/bottom side
    cd.arc(B(108, 648, 528, 992), 118, 302, fill=ORANGE, width=R(54))
    # tail stripes
    tc = (318.0, 820.0)
    trx, try_ = 210.0, 172.0
    for ang in (140, 174, 208, 242, 276):
        a = math.radians(ang)
        p1 = (tc[0] + 0.995 * trx * math.cos(a), tc[1] + 0.995 * try_ * math.sin(a))
        p2 = (tc[0] + 0.735 * trx * math.cos(a), tc[1] + 0.735 * try_ * math.sin(a))
        bar(cd, p1, p2, 16, STRIPE)

    # body (pear)
    cd.ellipse(B(180, 428, 440, 716), fill=ORANGE)
    cd.ellipse(B(128, 596, 488, 892), fill=ORANGE)
    # body stripes
    for x0, y0, x1, y1 in [(188, 596, 250, 574), (180, 656, 250, 636),
                           (194, 716, 262, 696), (404, 610, 456, 588)]:
        bar(cd, (x0, y0), (x1, y1), 17, STRIPE)

    # chest
    cd.ellipse(B(238, 470, 362, 706), fill=CREAM)
    # two straight front legs, side by side, paws together at the bottom
    cd.rounded_rectangle(B(236, 694, 296, 892), radius=R(24), fill=ORANGE)
    cd.rounded_rectangle(B(304, 694, 364, 892), radius=R(24), fill=ORANGE)
    cd.line([P(300, 704), P(300, 884)], fill=ORANGE_D + (210,), width=R(4))
    cd.line([P(238, 710), P(238, 884)], fill=ORANGE_D + (120,), width=R(3))
    cd.line([P(362, 710), P(362, 884)], fill=ORANGE_D + (150,), width=R(3))
    cd.ellipse(B(220, 862, 300, 920), fill=CREAM)
    cd.ellipse(B(300, 862, 380, 920), fill=CREAM)
    cd.line([P(300, 880), P(300, 914)], fill=CREAM_D + (255,), width=R(3))

    # ears (behind head)
    cd.polygon([P(176, 292), P(206, 142), P(276, 244)], fill=ORANGE)
    cd.polygon([P(424, 292), P(394, 142), P(324, 244)], fill=ORANGE)
    cd.polygon([P(196, 272), P(214, 190), P(254, 246)], fill=PINK)
    cd.polygon([P(404, 272), P(386, 190), P(346, 246)], fill=PINK)

    # head
    cd.ellipse(B(152, 186, 448, 484), fill=ORANGE)

    # head stripes (forehead + cheeks)
    for x0, y0, x1, y1 in [(258, 216, 272, 274), (296, 206, 300, 276),
                           (338, 216, 326, 274), (176, 316, 206, 356),
                           (430, 314, 402, 354)]:
        bar(cd, (x0, y0), (x1, y1), 15, STRIPE)

    # muzzle, nose, mouth
    cd.ellipse(B(236, 348, 364, 452), fill=CREAM)
    cd.polygon([P(284, 384), P(316, 384), P(300, 404)], fill=(236, 122, 146))
    cd.arc(B(272, 392, 328, 432), 20, 160, fill=DARK, width=R(4))
    cd.arc(B(284, 400, 316, 428), 30, 150, fill=DARK, width=R(4))

    # closed serene eyes
    cd.arc(B(214, 312, 298, 372), 18, 162, fill=DARK, width=R(9))
    cd.arc(B(302, 312, 386, 372), 18, 162, fill=DARK, width=R(9))
    cd.arc(B(214, 312, 298, 372), 30, 150, fill=(255, 250, 244, 70), width=R(3))

    # whiskers
    for x0, y0, x1, y1 in [(268, 400, 186, 386), (268, 410, 180, 408),
                           (268, 420, 188, 434), (332, 400, 412, 388),
                           (332, 418, 414, 432)]:
        cd.line([P(x0, y0), P(x1, y1)], fill=(246, 248, 242, 205), width=R(3))

    # shading (lit left, shaded right)
    shade_inside(cat, lambda sd, f: (
        sd.ellipse(B(296, 430, 470, 902), fill=f),
        sd.ellipse(B(292, 190, 470, 492), fill=f),
        sd.ellipse(B(300, 690, 386, 872), fill=f),
    ))

    # frosting-coated right paw: pink, with drips and toe separations
    cd = ImageDraw.Draw(cat)
    cd.ellipse(B(304, 842, 380, 902), fill=PINK_FROST)
    cd.ellipse(B(300, 858, 384, 922), fill=PINK_FROST)
    rf = ImageDraw.Draw(cat)
    drip(rf, 320, 908, 14, 22, PINK_FROST)
    drip(rf, 348, 914, 16, 28, PINK_FROST)
    drip(rf, 370, 906, 12, 18, PINK_FROST)
    rf.line([P(330, 882), P(326, 912)], fill=(214, 92, 136), width=R(3))
    rf.line([P(354, 882), P(358, 912)], fill=(214, 92, 136), width=R(3))
    rf.ellipse(B(308, 866, 338, 890), fill=PINK_FROST_L)

    # small paw-shaped pink smear on right cheek
    cheek = paw_tile(R(52), PINK_FROST, 240).rotate(28, resample=Image.BICUBIC)
    cat.alpha_composite(cheek, (int(404 * S) - cheek.width // 2, int(404 * S) - cheek.height // 2))

    canvas.alpha_composite(cat)

    # ---------------- layer 3: CAKE ----------------
    cake = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    kd = ImageDraw.Draw(cake)

    # plate
    kd.ellipse(B(466, 848, 974, 934), fill=(236, 238, 240))
    kd.ellipse(B(482, 856, 958, 920), fill=(214, 218, 224))
    kd.arc(B(466, 848, 974, 934), 0, 360, fill=(198, 202, 210), width=R(3))

    # bottom tier
    kd.rounded_rectangle(B(520, 606, 920, 870), radius=R(20), fill=PINK)
    kd.ellipse(B(518, 582, 922, 634), fill=PINK_L)
    # cream frosting drip band along the bottom tier's top edge
    kd.rounded_rectangle(B(520, 592, 920, 640), radius=R(12), fill=CREAM)
    for x in (530, 586, 644, 704, 764, 824, 884):
        drip(kd, x, 636, 24, rng.randint(20, 42), CREAM)
    # subtle vertical shading, darker on the right, clipped to the solid tier
    tier_shade = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(tier_shade).rounded_rectangle(
        B(842, 650, 906, 854), radius=R(14), fill=(176, 82, 118, 70))
    tier_sil = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(tier_sil).rounded_rectangle(B(520, 606, 920, 870), radius=R(20), fill=255)
    tier_shade.putalpha(ImageChops.multiply(tier_shade.getchannel("A"), tier_sil))
    cake.alpha_composite(tier_shade)
    kd = ImageDraw.Draw(cake)
    # sprinkles so the lower tier reads as cake
    sprinkle_cols = [(255, 236, 176), (120, 196, 210), (240, 146, 172), (250, 250, 236)]
    for _ in range(16):
        sx = rng.randint(542, 898)
        sy = rng.randint(664, 846)
        col = sprinkle_cols[rng.randrange(len(sprinkle_cols))]
        kd.ellipse(B(sx - 4, sy - 4, sx + 4, sy + 4), fill=col)

    # top tier
    kd.rounded_rectangle(B(574, 452, 866, 654), radius=R(16), fill=CREAM)
    kd.ellipse(B(574, 434, 866, 478), fill=(254, 248, 232))

    # shade cake
    shade_inside(cake, lambda sd, f: (
        sd.ellipse(B(738, 600, 940, 880), fill=f),
        sd.ellipse(B(700, 446, 886, 662), fill=f),
    ))

    kd = ImageDraw.Draw(cake)
    # top-tier pink frosting cap + drips
    kd.ellipse(B(566, 426, 874, 486), fill=PINK_FROST)
    x = 588
    while x < 856:
        drip(kd, x, 462, 30, rng.randint(16, 44), PINK_FROST)
        x += 39
    for x in (604, 668, 736, 800, 848):
        drip(kd, x, 610, 22, rng.randint(18, 40), PINK_FROST)
    # bottom-tier drips
    for x in (536, 596, 664, 736, 808, 878):
        drip(kd, x, 640, 26, rng.randint(20, 46), (246, 160, 184))

    # candles (one tilted)
    bar(kd, (646, 452), (646, 352), 17, (252, 244, 226))
    bar(kd, (732, 452), (732, 344), 17, (252, 244, 226))
    bar(kd, (806, 450), (836, 352), 16, (252, 244, 226))
    for i, y in enumerate(range(372, 442, 22)):
        bar(kd, (646, y), (646, y + 8), 17, (238, 140, 168))
    for i, y in enumerate(range(362, 434, 22)):
        bar(kd, (732, y), (732, y + 8), 17, (238, 140, 168))
    # flames
    def flame(cx, cy):
        kd.ellipse(B(cx - 6, cy - 22, cx + 6, cy + 2), fill=(255, 170, 60, 240))
        kd.ellipse(B(cx - 4, cy - 14, cx + 4, cy - 1), fill=(255, 232, 140))
        glow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse(B(cx - 22, cy - 34, cx + 22, cy + 12), fill=(255, 196, 120, 60))
        return glow.filter(ImageFilter.GaussianBlur(R(12)))
    for cx, cy in ((646, 334), (732, 326), (840, 334)):
        cake.alpha_composite(flame(cx, cy))

    # cherries
    kd = ImageDraw.Draw(cake)
    for cx, cy in ((604, 448), (692, 440), (782, 448)):
        kd.ellipse(B(cx - 15, cy - 15, cx + 15, cy + 15), fill=RED)
        kd.ellipse(B(cx - 10, cy - 11, cx + 2, cy - 1), fill=(238, 120, 116))
        kd.arc(B(cx - 6, cy - 40, cx + 16, cy - 6), 180, 330, fill=(72, 96, 44), width=R(3))

    # one large deep-pink pawprint stamped on the front face of the top tier
    scx, scy, ss = 720, 594, 1.5
    kd.ellipse(B(scx - 30 * ss, scy - 6 * ss, scx + 30 * ss, scy + 26 * ss),
               fill=DEEP_PINK + (245,))
    for dx, dy in ((-36, -24), (-13, -36), (13, -36), (36, -24)):
        tx = scx + dx * ss
        ty = scy + dy * ss
        kd.ellipse(B(tx - 10 * ss, ty - 13 * ss, tx + 10 * ss, ty + 13 * ss),
                   fill=DEEP_PINK + (245,))
    kd = ImageDraw.Draw(cake)
    # small frosting drip below the pawpad
    drip(kd, 734, 641, 16, 22, PINK_FROST)

    canvas.alpha_composite(cake)

    # ---------------- layer 4b: floor pawprints ----------------
    prints = [(556, 950), (480, 958), (408, 952), (340, 936)]
    pld = ImageDraw.Draw(canvas)
    for cx, cy in prints:
        floor_paw(pld, cx, cy, 1.0, DEEP_PINK + (242,))

    # ---------------- grain + finish ----------------
    nw, nh = 192, 192
    noise = Image.new("L", (nw, nh))
    noise.putdata([rng.randint(0, 255) for _ in range(nw * nh)])
    noise = noise.resize((CW, CH), Image.NEAREST).filter(ImageFilter.GaussianBlur(2.0))
    grain = Image.merge("RGBA", (noise, noise, noise, Image.new("L", (CW, CH), 7)))
    canvas.alpha_composite(grain)

    out = canvas.convert("RGB").resize((W, H), Image.LANCZOS)
    return out


def save(img):
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        img.save(path, "PNG", optimize=True)
        return path
    except OSError:
        path = "entry.png"
        img.save(path, "PNG", optimize=True)
        return path


if __name__ == "__main__":
    img = main()
    path = save(img)
    print("size", img.size, "bytes", os.path.getsize(path), "path", path)
