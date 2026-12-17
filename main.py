#!/usr/bin/env python3
"""Draw "Ta-da! It rose... sideways." -- a proud little robot baker.

One clear comic idea, readable at a glance: a tiny, earnest kitchen robot,
dusted head-to-boot in flour, hoists its first sourdough loaf overhead like
a trophy. The loaf is hilariously lopsided -- one huge golden dome on the
left, a thin droopy tail sagging down on the right -- and the robot could
not be prouder. Steam curls, sparkles, flour footprints and a tipped flour
sack sell the moment.

The picture is painted programmatically with Pillow at 3x size and
downscaled to a square 1024x1024 PNG written to /output/entry.png.
Everything is deterministic: fixed coordinates, fixed palette, no fonts,
no randomness, no external assets.
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024          # final picture is SIZE x SIZE
SS = 3               # supersampling factor for smooth storybook edges
W = SIZE * SS        # working canvas edge

# ---------------------------------------------------------------- palette
INK = (38, 62, 58)            # deep teal-brown outline ink
WALL_TOP = (255, 233, 199)    # warm morning cream
WALL_BOT = (255, 205, 155)    # baked-peach wall
TILE = (168, 216, 196)        # sage kitchen tiles
TILE_LINE = (140, 192, 172)
SKY = (174, 226, 245)
SKY_DEEP = (120, 198, 235)
SUN = (255, 214, 92)
CURTAIN = (244, 114, 96)      # coral curtains / boots / cheeks family
CURTAIN_DK = (214, 84, 70)
WOOD = (196, 132, 78)
WOOD_DK = (160, 102, 56)
WOOD_LT = (222, 164, 104)
MINT = (126, 211, 193)        # robot enamel
MINT_DK = (84, 172, 156)
MINT_LT = (186, 236, 224)
FACE = (255, 246, 226)        # warm cream face plate
CORAL = (244, 114, 96)
CHEEK = (255, 158, 138)
MUSTARD = (246, 183, 74)
APRON = (255, 252, 244)
APRON_SHADE = (238, 228, 205)
CRUST = (222, 150, 72)        # sourdough crust
CRUST_DK = (178, 106, 44)
CRUST_LT = (246, 192, 110)
CRUMB = (255, 238, 199)       # pale scored crumb
FLOUR = (255, 255, 252)
FLOUR_SHADE = (232, 236, 238)
STEAM = (255, 255, 255)
SACK = (238, 214, 170)
SACK_DK = (205, 176, 126)
STEEL = (150, 176, 178)


def s(v):
    """Scale a 1024-space coordinate to the supersampled canvas."""
    return v * SS


def pts(seq):
    return [(s(x), s(y)) for x, y in seq]


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def catmull_rom(points, closed=True, samples=14):
    """Smooth a polygon through its control points (Catmull-Rom spline)."""
    p = list(points)
    if closed:
        ext = [p[-1]] + p + [p[0], p[1]]
    else:
        ext = [p[0]] + p + [p[-1]]
    out = []
    for i in range(len(ext) - 3):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            out.append((
                0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
            ))
    if not closed:
        out.append(p[-1])
    return out


def blob_points(cx, cy, rx, ry, wobbles):
    """A lumpy closed blob: radii modulated by a fixed wobble list."""
    out = []
    n = len(wobbles)
    for i in range(72):
        a = 2 * math.pi * i / 72
        # interpolate the wobble ring so the lumpiness stays smooth
        f = i / 72 * n
        k = int(f) % n
        frac = f - int(f)
        w = wobbles[k] * (1 - frac) + wobbles[(k + 1) % n] * frac
        out.append((cx + rx * w * math.cos(a), cy + ry * w * math.sin(a)))
    return out


class Painter:
    """Thin wrapper: draw in 1024-space on the supersampled canvas."""

    def __init__(self, img):
        self.img = img
        self.d = ImageDraw.Draw(img, "RGBA")

    def poly(self, points, fill, outline=INK, width=7):
        p = pts(points)
        self.d.polygon(p, fill=fill)
        if outline and width:
            self.d.line(p + [p[0]], fill=outline, width=s(width),
                        joint="curve")

    def smooth(self, points, fill, outline=INK, width=7, samples=14):
        self.poly(catmull_rom(points, True, samples), fill, outline, width)

    def ellipse(self, x0, y0, x1, y1, fill, outline=INK, width=7):
        self.d.ellipse(box(x0, y0, x1, y1), fill=fill,
                       outline=outline, width=s(width) if outline else 1)
        # fill=None leaves the interior untouched (a true ring)

    def circle(self, cx, cy, r, fill, outline=INK, width=7):
        self.ellipse(cx - r, cy - r, cx + r, cy + r, fill, outline, width)

    def rrect(self, x0, y0, x1, y1, r, fill, outline=INK, width=7):
        self.d.rounded_rectangle(box(x0, y0, x1, y1), radius=s(r),
                                 fill=fill, outline=outline,
                                 width=s(width) if outline else 1)

    def line(self, points, fill, width=7, smooth=False):
        p = catmull_rom(points, False, 16) if smooth else points
        q = pts(p)
        self.d.line(q, fill=fill, width=s(width), joint="curve")
        # round caps: PIL lines are square-ended, so dot both ends
        for x, y in (q[0], q[-1]):
            r = s(width) / 2
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def arc(self, x0, y0, x1, y1, start, end, fill, width=7):
        self.d.arc(box(x0, y0, x1, y1), start, end, fill=fill,
                   width=s(width))

    def pieslice(self, x0, y0, x1, y1, start, end, fill,
                 outline=INK, width=6):
        self.d.pieslice(box(x0, y0, x1, y1), start, end, fill=fill,
                        outline=outline, width=s(width) if outline else 1)


def soft_layer(base, draw_fn, blur):
    """Paint on a transparent layer, blur it, composite over base."""
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw_fn(Painter(layer))
    base.alpha_composite(layer.filter(ImageFilter.GaussianBlur(s(blur))))


# ------------------------------------------------------------------- room
def paint_room(img):
    p = Painter(img)
    # warm vertical wall gradient, one strip at a time
    for y in range(SIZE):
        c = lerp(WALL_TOP, WALL_BOT, y / SIZE)
        p.d.line([(0, s(y)), (s(SIZE), s(y))], fill=c, width=s(1) + 1)
    # sage tile band behind the counter
    p.rrect(-10, 618, 1034, 792, 4, TILE, outline=None)
    for x in range(0, SIZE + 1, 86):
        p.line([(x, 622), (x, 788)], TILE_LINE, 4)
    for y in (676, 734):
        p.line([(0, y), (SIZE, y)], TILE_LINE, 4)
    p.line([(0, 618), (SIZE, 618)], INK, 6)

    # arched morning window, upper left
    p.smooth([(86, 452), (86, 210), (128, 116), (214, 78), (300, 116),
              (342, 210), (342, 452)], SKY, INK, 9)
    p.smooth([(108, 432), (108, 216), (144, 140), (214, 106), (284, 140),
              (320, 216), (320, 432)], SKY_DEEP, outline=None)
    p.circle(150, 168, 40, SUN, outline=None)          # low sun
    p.circle(150, 168, 58, SUN + (70,), outline=None)
    for cx, cy, r in ((252, 168, 30), (286, 182, 24), (222, 186, 22),
                       (140, 300, 24), (176, 314, 18)):  # puffy clouds
        p.circle(cx, cy, r, (255, 255, 255, 215), outline=None)
    p.line([(214, 92), (214, 446)], INK, 8)            # window cross
    p.line([(92, 292), (336, 292)], INK, 8)
    # coral curtains, tied back with a sagging swag
    p.smooth([(86, 452), (78, 240), (104, 128), (150, 96), (168, 150),
              (140, 250), (156, 360), (128, 452)], CURTAIN, INK, 7)
    p.smooth([(342, 452), (350, 240), (324, 128), (278, 96), (260, 150),
              (288, 250), (272, 360), (300, 452)], CURTAIN, INK, 7)
    for x0, x1 in ((104, 146), (282, 324)):            # curtain folds
        p.line([(x0 + 8, 170), (x0 + 2, 300), (x0 + 10, 430)],
               CURTAIN_DK, 5, smooth=True)
    p.rrect(64, 440, 364, 468, 12, WOOD, INK, 7)       # sill
    # little potted herb on the sill
    p.smooth([(286, 442), (292, 406), (330, 406), (336, 442)],
             CURTAIN, INK, 6)
    for dx, dy in ((-14, -34), (0, -46), (14, -34), (-6, -26), (8, -26)):
        p.line([(311, 408), (311 + dx, 408 + dy)], (74, 160, 96), 7,
               smooth=True)
        p.circle(311 + dx, 406 + dy, 10, (96, 190, 112), INK, 4)

    # shelf with jam jars and a spare bowl, upper right
    p.rrect(726, 238, 978, 262, 10, WOOD, INK, 7)
    p.line([(752, 262), (752, 292)], WOOD_DK, 10)
    p.line([(952, 262), (952, 292)], WOOD_DK, 10)
    jars = [(748, 168, (232, 84, 96)), (812, 146, (246, 183, 74)),
            (880, 176, (120, 190, 120))]
    for x, top, jam in jars:
        p.rrect(x, top, x + 52, 240, 12, (255, 252, 240), INK, 6)
        p.rrect(x + 6, top + 26, x + 46, 234, 9, jam, outline=None)
        p.rrect(x - 3, top - 14, x + 55, top + 4, 7, CURTAIN, INK, 6)
        p.rrect(x + 10, top + 44, x + 42, top + 74, 6, APRON, outline=None)
    # hanging whisk and ladle under the shelf
    p.line([(792, 292), (792, 336)], STEEL, 7)
    for dx in (-18, -6, 6, 18):
        p.line([(792, 336), (792 + dx, 392), (792, 404)], STEEL, 5,
               smooth=True)
    p.line([(918, 292), (918, 352)], WOOD_DK, 8)
    p.ellipse(892, 348, 944, 398, STEEL, INK, 6)
    p.ellipse(902, 356, 934, 386, (196, 216, 218), outline=None)

    # diagonal sunbeam from the window across the scene
    def beam(q):
        q.poly([(120, 120), (330, 130), (760, 760), (330, 790)],
               (255, 226, 150, 52), outline=None)
    soft_layer(img, beam, 26)


def paint_counter(img):
    p = Painter(img)
    # wooden counter top the tiny robot stands on
    p.poly([(-10, 792), (1034, 792), (1034, 1034), (-10, 1034)],
           WOOD, outline=None)
    p.line([(0, 792), (SIZE, 792)], INK, 8)
    for y in (852, 918, 978):                          # plank seams
        p.line([(0, y), (SIZE, y)], WOOD_DK, 5)
    for x, y, ln in ((90, 822, 210), (640, 822, 260), (240, 886, 300),
                     (760, 886, 190), (70, 948, 260), (560, 948, 330),
                     (330, 1006, 240)):                # grain streaks
        p.line([(x, y), (x + ln, y)], WOOD_LT, 5)
    # a dusting of flour where the action happened
    def dust(q):
        q.poly(blob_points(512, 892, 372, 74,
                           [1.0, 0.86, 1.08, 0.92, 1.04, 0.88, 1.0, 0.94]),
               FLOUR + (150,), outline=None)
        q.poly(blob_points(196, 928, 150, 44,
                           [1.0, 0.9, 1.1, 0.94, 1.02, 0.9]),
               FLOUR + (140,), outline=None)
    soft_layer(img, dust, 10)


# ------------------------------------------------------------------ props
def paint_props_back(img):
    p = Painter(img)
    # tipped flour sack, spilling at lower left
    p.smooth([(66, 918), (58, 812), (96, 748), (176, 736), (224, 792),
              (216, 918)], SACK, INK, 8)
    p.smooth([(96, 748), (120, 706), (168, 700), (196, 736), (176, 762),
              (120, 768)], SACK_DK, INK, 7)            # folded sack mouth
    p.poly(blob_points(148, 726, 52, 20, [1, 0.9, 1.08, 0.94, 1.02]),
           FLOUR, INK, 5)                              # flour heaped in it
    p.rrect(96, 812, 196, 872, 10, APRON, INK, 5)      # sack label
    p.line([(116, 834), (176, 834)], CURTAIN, 7)
    p.line([(126, 854), (166, 854)], MUSTARD, 7)
    # spill trailing toward the robot
    p.poly(blob_points(268, 926, 96, 26, [1, 0.88, 1.1, 0.92, 1.04, 0.9]),
           FLOUR, outline=None)
    # mixing bowl with dough, lower right
    p.smooth([(764, 842), (790, 920), (852, 950), (916, 920), (942, 842)],
             (96, 178, 196), INK, 8)
    p.ellipse(758, 818, 948, 862, (140, 208, 222), INK, 7)
    p.poly(blob_points(852, 830, 74, 26, [1, 0.92, 1.06, 0.95, 1.02]),
           CRUMB, INK, 5)                              # risen dough dome
    p.line([(812, 896), (896, 896)], (70, 146, 166), 7)
    # wooden spoon resting in the bowl
    p.line([(902, 826), (966, 736)], WOOD_DK, 13)
    p.ellipse(942, 700, 992, 752, WOOD_LT, INK, 6)
    p.ellipse(954, 712, 980, 740, WOOD, outline=None)
    # rolling pin lying on the counter, front right
    p.rrect(700, 946, 908, 984, 19, WOOD_LT, INK, 7)
    p.rrect(660, 954, 706, 976, 11, WOOD_DK, INK, 6)
    p.rrect(902, 954, 948, 976, 11, WOOD_DK, INK, 6)
    p.line([(724, 958), (884, 958)], (255, 255, 255, 170), 6)
    # scattered flour footprints marching across the counter
    for cx, cy, ang in ((300, 968, -18), (362, 940, 14), (300, 906, -14),
                        (660, 902, 16), (716, 934, -12)):
        a = math.radians(ang)
        dx, dy = 26 * math.cos(a), 26 * math.sin(a)
        p.ellipse(cx - 17, cy - 10, cx + 17, cy + 10, FLOUR + (220,),
                  outline=None)
        p.circle(cx + dx, cy + dy, 8, FLOUR + (220,), outline=None)


# ------------------------------------------------------------------ robot
def paint_arms(img):
    """Long stretchy arms reaching up to hoist the loaf (drawn first)."""
    p = Painter(img)
    for shoulder, elbow, hand in (((356, 652), (296, 486), (332, 322)),
                                  ((664, 652), (736, 470), (692, 292))):
        p.line([shoulder, elbow, hand], INK, 46, smooth=True)
        p.line([shoulder, elbow, hand], MINT, 34, smooth=True)
        p.line([shoulder, elbow, hand], MINT_LT, 12, smooth=True)
        # elbow joint ring and segment bands: it is a robot, after all
        p.circle(elbow[0], elbow[1], 27, MINT_DK, INK, 7)
        p.circle(elbow[0], elbow[1], 11, MUSTARD, INK, 5)
        mx = (shoulder[0] + elbow[0]) // 2
        my = (shoulder[1] + elbow[1]) // 2
        p.circle(mx, my, 24, MINT_DK, outline=None)
        p.circle(mx, my, 24, None, INK, 5)


def paint_robot_body(img):
    p = Painter(img)
    # soft shadow pooling under the boots
    def shadow(q):
        q.ellipse(318, 884, 706, 946, (120, 70, 40, 110), outline=None)
    soft_layer(img, shadow, 16)

    # stubby legs and big coral boots, planted wide with pride
    for hip, boot in (((448, 812), (404, 892)), ((576, 812), (620, 892))):
        p.line([hip, (boot[0] + 18, 862)], INK, 44)
        p.line([hip, (boot[0] + 18, 862)], MINT_DK, 32)
    for x, flip in ((404, -1), (620, 1)):
        toe, heel = x + 88 * flip, x - 46 * flip
        p.smooth([(heel, 918), (heel, 868), (x - 12 * flip, 846),
                  (x + 36 * flip, 850), (toe, 884), (toe, 918)],
                 CORAL, INK, 8)
        p.line([(heel + 2 * flip, 904), (toe - 2 * flip, 904)],
               CURTAIN_DK, 8)
        p.poly(blob_points(x + 14 * flip, 866, 30, 12, [1, 0.9, 1.08, 0.94]),
               FLOUR + (215,), outline=None)           # flour on the boots

    # rounded enamel torso, chest puffed out
    p.smooth([(372, 640), (392, 800), (448, 852), (576, 852), (632, 800),
              (652, 640), (588, 592), (436, 592)], MINT, INK, 9)
    p.smooth([(404, 648), (420, 780), (456, 824), (492, 824), (470, 700),
              (452, 624)], MINT_LT + (150,), outline=None)  # enamel shine
    # shoulder caps where the arms bolt on
    p.circle(362, 652, 40, MINT_DK, INK, 8)
    p.circle(662, 652, 40, MINT_DK, INK, 8)
    p.circle(362, 652, 15, MUSTARD, INK, 5)
    p.circle(662, 652, 15, MUSTARD, INK, 5)
    # chest gauge peeking above the apron, needle pinned at "proud"
    p.circle(512, 640, 32, FACE, INK, 7)
    for ang in (-120, -60, 0, 60, 120):
        a = math.radians(ang - 90)
        p.line([(512 + 21 * math.cos(a), 640 + 21 * math.sin(a)),
                (512 + 27 * math.cos(a), 640 + 27 * math.sin(a))], INK, 4)
    p.line([(512, 640), (533, 620)], CURTAIN, 6)
    p.circle(512, 640, 6, INK, outline=None)

    # cream apron with coral hem stripe and a pocket
    p.smooth([(428, 682), (596, 682), (622, 806), (580, 846), (444, 846),
              (402, 806)], APRON, INK, 8)
    p.line([(434, 684), (466, 612)], APRON_SHADE, 14)  # neck straps
    p.line([(590, 684), (558, 612)], APRON_SHADE, 14)
    p.smooth([(410, 796), (614, 796), (606, 828), (580, 844), (444, 844),
              (418, 828)], CORAL, outline=None)        # hem stripe
    p.smooth([(458, 740), (566, 740), (556, 806), (468, 806)],
             APRON_SHADE, INK, 6)                      # pocket
    p.line([(462, 762), (562, 762)], INK, 5)
    # a little stitched heart on the pocket
    p.smooth([(512, 798), (488, 776), (496, 756), (512, 768),
              (528, 756), (536, 776)], CORAL, INK, 5)
    # floury handprint slapped on the apron -- evidence of honest work
    p.circle(452, 712, 17, FLOUR_SHADE, outline=None)
    for dx, dy in ((-18, -16), (-6, -24), (7, -24), (18, -15)):
        p.line([(452 + dx // 2, 700), (452 + dx, 700 + dy)],
               FLOUR_SHADE, 9)
    # extra flour smears across the apron
    for cx, cy, rx, ry in ((566, 700, 34, 13), (486, 820, 44, 12),
                           (430, 770, 26, 10)):
        p.poly(blob_points(cx, cy, rx, ry, [1, 0.88, 1.1, 0.94]),
               FLOUR + (200,), outline=None)


def paint_robot_head(img):
    p = Painter(img)
    # ear knobs with coral centres
    for cx in (318, 706):
        p.circle(cx, 486, 40, MINT_DK, INK, 8)
        p.circle(cx, 486, 19, CORAL, INK, 6)
        p.circle(cx, 486, 7, MUSTARD, outline=None)
    # big round head
    p.ellipse(322, 322, 702, 622, MINT, INK, 9)
    p.ellipse(348, 348, 676, 598, FACE, INK, 7)        # face plate
    p.ellipse(372, 362, 520, 452, (255, 255, 255, 120),
              outline=None)                            # glossy forehead

    # flour dusted over the head: a white cap of it on one side
    p.poly(blob_points(392, 372, 52, 26, [1, 0.86, 1.1, 0.92, 1.04, 0.9]),
           FLOUR + (215,), outline=None)
    p.poly(blob_points(630, 566, 34, 18, [1, 0.9, 1.08, 0.94]),
           FLOUR + (190,), outline=None)
    for cx, cy, r in ((352, 452, 9), (668, 430, 8), (646, 372, 7),
                      (386, 566, 8), (512, 352, 7)):
        p.circle(cx, cy, r, FLOUR + (230,), outline=None)

    # huge earnest eyes, gazing up at the loaf in wonder
    for cx in (440, 584):
        p.ellipse(cx - 46, 414, cx + 46, 516, (255, 255, 255), INK, 7)
        p.circle(cx + 10, 448, 27, INK, outline=None)  # pupil, up and proud
        p.circle(cx + 20, 436, 10, (255, 255, 255), outline=None)
        p.circle(cx - 2, 462, 5, (255, 255, 255), outline=None)
        p.arc(cx - 46, 414, cx + 46, 516, 200, 340, INK, 8)  # upper lid
    # raised delighted eyebrows
    p.arc(398, 372, 482, 424, 195, 335, INK, 9)
    p.arc(542, 372, 626, 424, 205, 345, INK, 9)
    # button nose and a wide open grin
    p.circle(512, 512, 13, MUSTARD, INK, 6)
    p.pieslice(448, 500, 576, 606, 12, 168, (122, 52, 48), INK, 7)
    p.pieslice(472, 538, 552, 600, 8, 172, (238, 120, 118),
               outline=None)                           # tongue
    # rosy cheeks, one of them flour-smudged
    p.ellipse(364, 508, 436, 556, CHEEK + (205,), outline=None)
    p.ellipse(588, 508, 660, 556, CHEEK + (205,), outline=None)
    p.poly(blob_points(404, 532, 26, 13, [1, 0.9, 1.08, 0.94]),
           FLOUR + (200,), outline=None)
    # chin rivets
    for cx in (462, 512, 562):
        p.circle(cx, 592, 6, MINT_DK, outline=None)


def paint_chef_hat(img):
    """A chef hat knocked sideways by the effort, flour puffing off it."""
    p = Painter(img)
    # band, knocked sideways: a slanted slab slipping over the left brow,
    # so the hat still reads even with the loaf hoisted above it
    p.smooth([(302, 408), (296, 340), (356, 296), (450, 310), (462, 362),
              (386, 406)], APRON, INK, 8)
    p.line([(308, 386), (388, 406), (456, 362)], APRON_SHADE, 10,
           smooth=True)
    # billowing crown lobes leaning left, peeking out from behind the loaf
    for cx, cy, r in ((316, 322, 58), (388, 282, 70), (456, 312, 52),
                      (352, 348, 54)):
        p.circle(cx, cy, r, APRON, outline=None)
    for cx, cy, r in ((316, 322, 58), (388, 282, 70), (456, 312, 52)):
        p.arc(cx - r, cy - r, cx + r, cy + r, 120, 330, INK, 8)
    p.line([(296, 380), (316, 330)], INK, 8, smooth=True)
    p.line([(462, 356), (480, 318)], INK, 8, smooth=True)
    # flour settled on the hat, and a puff escaping sideways
    p.poly(blob_points(384, 258, 58, 22, [1, 0.88, 1.1, 0.94, 1.02]),
           FLOUR, outline=None)
    p.poly(blob_points(240, 302, 38, 24, [1, 0.9, 1.12, 0.92, 1.04]),
           FLOUR + (225,), outline=None)
    p.poly(blob_points(206, 254, 25, 17, [1, 0.9, 1.1, 0.94]),
           FLOUR + (200,), outline=None)


# ------------------------------------------------------------------- loaf
def paint_loaf(img):
    """The star: one huge golden dome, one sad droopy tail. Lopsided!"""
    p = Painter(img)
    outline_pts = [
        (292, 318), (252, 226), (292, 128), (392, 66), (512, 52),
        (622, 84), (706, 140), (800, 214), (848, 282), (812, 330),
        (742, 300), (664, 268), (566, 300), (470, 332), (372, 336),
    ]
    p.smooth(outline_pts, CRUST, INK, 10)
    # darker baked underside band
    p.smooth([(292, 318), (372, 336), (470, 332), (566, 300), (664, 268),
              (742, 300), (812, 330), (800, 296), (724, 262), (640, 232),
              (548, 264), (452, 296), (362, 300), (306, 288)],
             CRUST_DK, outline=None)
    # golden dome highlight sweeping over the big left lobe
    p.smooth([(306, 210), (330, 128), (414, 82), (512, 76), (586, 104),
              (520, 128), (428, 124), (362, 168), (330, 232)],
             CRUST_LT + (190,), outline=None)
    # the droopy tail gets its own paler, sadder shading
    p.smooth([(706, 140), (800, 214), (848, 282), (812, 330), (776, 262),
              (724, 196)], CRUST_LT + (140,), outline=None)
    # a crack where the tail nearly gave up, steam escaping (drawn later)
    p.line([(716, 196), (752, 232), (742, 264)], CRUST_DK, 7, smooth=True)
    # three proud scoring slashes opening on the dome
    for x, y, ln in ((372, 150, 108), (478, 118, 124), (584, 140, 96)):
        p.smooth([(x, y + 26), (x + ln * 0.4, y - 12), (x + ln, y + 6),
                  (x + ln * 0.55, y + 34), (x + 14, y + 40)],
                 CRUMB, INK, 5)
        p.line([(x + 16, y + 22), (x + ln - 14, y + 10)], CRUST_DK, 4,
               smooth=True)
    # flour dusting still sitting on the crust
    for cx, cy, rx, ry in ((420, 98, 58, 15), (596, 110, 40, 12),
                           (326, 200, 30, 16), (764, 240, 27, 11),
                           (500, 236, 34, 12)):
        p.poly(blob_points(cx, cy, rx, ry, [1, 0.82, 1.14, 0.9, 1.06, 0.86]),
               FLOUR + (165,), outline=None)
    # one brave blister bubble on the dome
    p.circle(452, 208, 17, CRUST_LT, INK, 5)
    p.circle(446, 202, 6, (255, 255, 255, 200), outline=None)
    # sesame-like speckles in the crust
    for cx, cy in ((356, 252), (512, 196), (640, 196), (428, 282),
                   (566, 252), (700, 252), (330, 150)):
        p.ellipse(cx - 9, cy - 5, cx + 9, cy + 5, CRUST_DK + (170,),
                  outline=None)


def paint_hands(img):
    """Oven-mitt hands gripping the loaf from underneath, fingers curled."""
    p = Painter(img)
    for cx, cy, flip in ((332, 330, -1), (692, 292, 1)):
        # mitt body
        p.smooth([(cx - 44, cy + 34), (cx - 50, cy - 18), (cx - 16, cy - 44),
                  (cx + 30, cy - 40), (cx + 48, cy - 2), (cx + 38, cy + 36)],
                 CORAL, INK, 8)
        # thumb bump on the outer side
        p.circle(cx + 44 * flip, cy + 6, 21, CORAL, INK, 7)
        # curled finger grooves over the crust
        for i in range(3):
            fx = cx - 26 + i * 26
            p.arc(fx - 15, cy - 48, fx + 15, cy - 6, 180, 360,
                  CURTAIN_DK, 6)
        # checked mitt cuff
        p.rrect(cx - 40, cy + 30, cx + 40, cy + 58, 10, APRON, INK, 7)
        for i in range(-2, 3):
            p.line([(cx + i * 16, cy + 32), (cx + i * 16, cy + 56)],
                   CORAL, 5)
        # flour all over the mitts, naturally
        p.poly(blob_points(cx - 8, cy - 16, 30, 15, [1, 0.9, 1.08, 0.94]),
               FLOUR + (215,), outline=None)


# ----------------------------------------------------------------- finish
def paint_air(img):
    p = Painter(img)
    # steam curls rising off the hot loaf
    for x, y, hgt in ((392, 66, 48), (540, 58, 46), (752, 196, 58)):
        curl = [(x, y), (x - 20, y - hgt * 0.35), (x + 16, y - hgt * 0.66),
                (x - 8, y - hgt)]
        p.line(curl, STEAM + (215,), 15, smooth=True)
        p.line(curl, (214, 232, 238, 200), 6, smooth=True)
    # celebration sparkles around the trophy loaf
    for cx, cy, r in ((212, 128, 26), (884, 150, 30), (852, 392, 22),
                      (168, 356, 20), (640, 60, 18)):
        star = []
        for i in range(8):
            a = math.pi * i / 4 - math.pi / 2
            rad = r if i % 2 == 0 else r * 0.36
            star.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        p.poly(star, SUN, INK, 5)
    # a small heart of pure pride beside the robot's cheek
    hx, hy, hr = 786, 486, 29
    p.smooth([(hx, hy + hr), (hx - hr * 1.15, hy - hr * 0.25),
              (hx - hr * 0.55, hy - hr * 1.05), (hx, hy - hr * 0.45),
              (hx + hr * 0.55, hy - hr * 1.05),
              (hx + hr * 1.15, hy - hr * 0.25)], CURTAIN, INK, 6)
    # flour motes drifting in the sunbeam
    for cx, cy, r in ((238, 520, 7), (300, 600, 5), (196, 636, 6),
                      (742, 640, 6), (800, 560, 5), (262, 446, 5),
                      (706, 430, 6), (158, 540, 5)):
        p.circle(cx, cy, r, FLOUR + (215,), outline=None)
    # flour puffs kicked up around the boots
    for cx, cy, rx, ry in ((330, 922, 44, 18), (700, 922, 46, 19),
                           (512, 938, 58, 17)):
        p.poly(blob_points(cx, cy, rx, ry, [1, 0.88, 1.1, 0.94, 1.02]),
               FLOUR + (205,), outline=None)
    # gentle vignette so the hero pops from the corners
    def vig(q):
        for i in range(26):
            inset = i * 7
            q.rrect(inset, inset, SIZE - inset, SIZE - inset, 60,
                    None, (120, 66, 30, 7), 14)
    soft_layer(img, vig, 30)


def render():
    img = Image.new("RGBA", (W, W), WALL_TOP + (255,))
    paint_room(img)
    paint_counter(img)
    paint_props_back(img)
    paint_arms(img)
    paint_robot_body(img)
    paint_robot_head(img)
    paint_loaf(img)
    paint_chef_hat(img)
    paint_hands(img)
    paint_air(img)
    return img.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    picture = render()
    assert picture.size == (SIZE, SIZE)
    folder = os.path.dirname(os.path.abspath(out))
    os.makedirs(folder, exist_ok=True)
    picture.save(out, format="PNG", optimize=True)
    # verify the gate's terms before declaring victory
    with Image.open(out) as check:
        assert check.size == (SIZE, SIZE), check.size
        assert check.format == "PNG", check.format
    size = os.path.getsize(out)
    assert size <= 1024 * 1024, f"entry.png is {size} bytes, over 1 MiB"
    print(f"wrote {out}: {SIZE}x{SIZE} PNG, {size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
