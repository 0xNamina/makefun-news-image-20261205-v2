#!/usr/bin/env python3
"""THE WORLD — 5 December 2026 in one image.

Draws a newspaper front page (1024x1024 PNG) in pure Python 3 stdlib:
a hand-written 5x7 bitmap font, a small canvas, and a hand-written PNG
encoder. Deterministic: every run produces the same bytes.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (245, 239, 224)
INK = (24, 24, 22)
RED = (178, 34, 34)
GREY = (110, 108, 100)
DARKGREY = (70, 70, 66)
LIGHT = (232, 226, 210)
SKY = (196, 214, 224)
GOLD = (201, 162, 39)
GREEN = (46, 125, 50)
BROWN = (122, 84, 40)
BLUE = (52, 96, 140)

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph: 7 rows of 5 bits, written as strings. Uppercase + digits +
# the punctuation this page needs. Written out by hand for this entry.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
}

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)
for _i in range(W * H):
    buf[_i * 3:_i * 3 + 3] = bytes(PAPER)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 3
        buf[o:o + 3] = bytes(c)


def rect(x, y, w, h, c):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            px(xx, yy, c)


def hline(x, y, w, c, t=1):
    rect(x, y, w, t, c)


def vline(x, y, h, c, t=1):
    rect(x, y, t, h, c)


def box(x, y, w, h, c, t=1):
    hline(x, y, w, c, t)
    hline(x, y + h - t, w, c, t)
    vline(x, y, h, c, t)
    vline(x + w - t, y, h, c, t)


def line(x0, y0, x1, y1, c, t=1):
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        for a in range(t):
            for b in range(t):
                px(x0 + a, y0 + b, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def disc(cx, cy, r, c):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                px(xx, yy, c)


def ring(cx, cy, r, c, t=2):
    for yy in range(cy - r - t, cy + r + t + 1):
        for xx in range(cx - r - t, cx + r + t + 1):
            d = (xx - cx) ** 2 + (yy - cy) ** 2
            if (r - t) ** 2 <= d <= (r + t) ** 2:
                px(xx, yy, c)


# ------------------------------------------------------------------- text
def text_w(s, s_):
    return len(s) * 6 * s_ - s_


def draw_text(x, y, s, s_, c):
    for ch in s:
        g = FONT.get(ch, FONT[" "])
        for r in range(7):
            row = g[r]
            for col in range(5):
                if row[col] == "1":
                    rect(x + col * s_, y + r * s_, s_, s_, c)
        x += 6 * s_


def draw_center(cx, y, s, s_, c):
    draw_text(cx - text_w(s, s_) // 2, y, s, s_, c)


def wrap(s, s_, max_w):
    words = s.split(" ")
    lines, cur = [], ""
    for wd in words:
        trial = wd if not cur else cur + " " + wd
        if text_w(trial, s_) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def para(x, y, s, s_, max_w, c, lead=4, align="left", cx=None):
    lines = wrap(s, s_, max_w)
    for ln in lines:
        if align == "center":
            draw_center(cx, y, ln, s_, c)
        else:
            draw_text(x, y, ln, s_, c)
        y += 7 * s_ + lead
    return y


def kicker(x, y, s, s_=2, c=RED):
    draw_text(x, y, s, s_, c)
    return y + 7 * s_ + 4


# -------------------------------------------------------------- pictures
def skyline_burst(x, y, w, h):
    """City skyline with an explosion burst over Beirut."""
    rect(x, y, w, h, SKY)
    base = y + h
    # buildings, back row lighter
    bx = x + 6
    heights = [52, 70, 44, 78, 58, 66, 48, 74, 56, 62, 46, 68]
    bw = (w - 12) // len(heights)
    for i, bh in enumerate(heights):
        by = base - bh - 26
        rect(bx + i * bw, by, bw - 3, bh + 26, (150, 152, 148))
        for wy in range(by + 6, base - 28, 12):
            for wx in range(bx + i * bw + 3, bx + (i + 1) * bw - 6, 8):
                rect(wx, wy, 3, 4, (228, 232, 234))
    # street
    rect(x, base - 26, w, 26, DARKGREY)
    # explosion burst (starburst) left of centre
    cx, cy = x + int(w * 0.30), y + 42
    for k in range(12):
        import math
        a = k * 30.0 * math.pi / 180.0
        r1 = 34 if k % 2 == 0 else 18
        x1 = int(cx + r1 * math.cos(a))
        y1 = int(cy + r1 * 0.8 * math.sin(a))
        line(cx, cy, x1, y1, (255, 176, 32), 3)
    disc(cx, cy, 15, (255, 210, 60))
    disc(cx, cy, 8, (255, 240, 170))
    # smoke puffs
    for sx, sy, sr in ((cx - 52, cy - 26, 12), (cx + 58, cy - 30, 14),
                       (cx + 96, cy - 12, 10), (cx - 84, cy - 6, 9)):
        disc(sx, sy, sr, (168, 166, 160))
        disc(sx + 4, sy + 3, sr - 4, (190, 188, 182))
    # three small figures on the street, light against the dark street
    for fx in (x + int(w * 0.72), x + int(w * 0.79), x + int(w * 0.86)):
        disc(fx, base - 24, 4, (225, 222, 212))
        rect(fx - 3, base - 20, 6, 14, (225, 222, 212))
        rect(fx - 5, base - 6, 10, 2, (225, 222, 212))


def bitcoin_chart(x, y, w, h):
    """Gold coin, falling red line, down arrow."""
    rect(x, y, w, h, LIGHT)
    disc(x + 52, y + h // 2, 30, GOLD)
    ring(x + 52, y + h // 2, 30, (150, 118, 20), 2)
    draw_center(x + 52, y + h // 2 - 17, "B", 5, (120, 88, 10))
    pts = [(x + 100, y + 18), (x + 140, y + 30), (x + 180, y + 24),
           (x + 220, y + 44), (x + 260, y + 40), (x + 300, y + 58),
           (x + 340, y + 52), (x + 380, y + 72)]
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], RED, 3)
    ax, ay = x + w - 34, y + 22
    line(ax, ay, ax, ay + 40, RED, 4)
    line(ax - 12, ay + 26, ax, ay + 44, RED, 4)
    line(ax + 12, ay + 26, ax, ay + 44, RED, 4)


def bars_gavel(x, y, w, h):
    """Prison bars with a judge's gavel in front."""
    rect(x, y, w, h, LIGHT)
    n = 9
    gap = w // n
    for i in range(n):
        bx = x + i * gap + gap // 2 - 4
        rect(bx, y + 6, 8, h - 12, (40, 40, 38))
    # gavel: head + handle, centred
    gx, gy = x + w // 2, y + h // 2
    rect(gx - 52, gy - 14, 104, 26, BROWN)
    rect(gx - 58, gy - 20, 12, 38, (90, 60, 26))
    rect(gx + 46, gy - 20, 12, 38, (90, 60, 26))
    line(gx - 6, gy + 12, gx + 26, gy + 44, BROWN, 7)
    rect(gx + 16, gy + 40, 30, 8, BROWN)
    # sound block under the gavel head
    rect(gx - 40, gy + 44, 80, 8, (90, 60, 26))


def bank_building(x, y, w, h):
    """Bank pediment on columns (left), big green 6% + rising arrow (right)."""
    rect(x, y, w, h, LIGHT)
    bw = int(w * 0.62)  # building zone; right zone stays clear for 6% + arrow
    # pediment: outline triangle over the building zone
    apex_x = x + bw // 2
    line(apex_x, y + 10, x + 16, y + 34, DARKGREY, 3)
    line(apex_x, y + 10, x + bw - 16, y + 34, DARKGREY, 3)
    hline(x + 16, y + 34, bw - 32, DARKGREY, 3)
    # columns
    for cx in range(x + 30, x + bw - 20, 44):
        rect(cx, y + 38, 12, h - 62, DARKGREY)
        rect(cx - 3, y + 34, 18, 5, DARKGREY)
        rect(cx - 3, y + h - 28, 18, 5, DARKGREY)
    rect(x + 12, y + h - 24, bw - 24, 7, DARKGREY)
    # right zone: 6% label above a rising arrow
    zx = x + bw + 10
    zw = w - bw - 10
    draw_center(zx + zw // 2, y + 8, "6%", 5, GREEN)
    line(zx + 8, y + h - 14, zx + zw - 8, y + h - 52, GREEN, 4)
    line(zx + zw - 8, y + h - 52, zx + zw - 28, y + h - 52, GREEN, 4)
    line(zx + zw - 8, y + h - 52, zx + zw - 8, y + h - 32, GREEN, 4)


def chess_board(x, y, w, h):
    """Small chessboard + the match score."""
    rect(x, y, w, h, LIGHT)
    bs = 84
    bx, by = x + 16, y + (h - bs) // 2
    for r in range(8):
        for c in range(8):
            if (r + c) % 2 == 0:
                rect(bx + c * (bs // 8), by + r * (bs // 8), bs // 8, bs // 8, INK)
    box(bx - 2, by - 2, bs + 4, bs + 4, INK, 2)
    tx = bx + bs + 18
    draw_text(tx, by + 2, "GUKESH", 3, INK)
    draw_text(tx, by + 28, "5.5 - 3.5", 3, RED)
    draw_text(tx, by + 54, "SINDAROV", 3, INK)


def globe_wheat(x, y, w, h):
    """Globe and a wheat stalk for the famine appeal."""
    rect(x, y, w, h, LIGHT)
    disc(x + 46, y + h // 2, 30, BLUE)
    disc(x + 36, y + h // 2 - 10, 9, GREEN)
    disc(x + 56, y + h // 2 + 8, 11, GREEN)
    disc(x + 52, y + h // 2 - 14, 6, GREEN)
    ring(x + 46, y + h // 2, 30, (30, 70, 110), 2)
    # wheat stalk
    wx = x + 108
    line(wx, y + h - 12, wx, y + 14, GOLD, 3)
    for k in range(5):
        gy = y + 20 + k * 13
        line(wx, gy, wx - 14, gy + 8, GOLD, 3)
        line(wx, gy, wx + 14, gy + 8, GOLD, 3)


# ------------------------------------------------------------------ layout
MX = 28                      # side margin
CW = W - 2 * MX              # content width 968
y = 22
draw_center(W // 2, y, "THE WORLD", 12, INK)
y += 7 * 12 + 10
hline(MX, y, CW, INK, 3)
y += 10
draw_center(W // 2, y, "SATURDAY, 5 DECEMBER 2026", 3, INK)
y += 7 * 3 + 5
draw_center(W // 2, y, "ONE DAY - ONE PAGE - SIX STORIES", 2, GREY)
y += 7 * 2 + 8
hline(MX, y, CW, INK, 2)
y += 14

# ---- lead story: Lebanon
y = kicker(MX, y, "LEBANON - MIDDLE EAST")
y = para(MX, y, "GRENADE BLAST HITS LEBANESE TROOPS", 5, CW, INK,
         lead=8, align="center", cx=W // 2)
y += 4
y = para(MX, y, "THREE SOLDIERS ARE WOUNDED AS A GRENADE EXPLODES DURING "
                "HEZBOLLAH PROTESTS IN BEIRUT.", 2, CW, INK,
         lead=4, align="center", cx=W // 2)
y += 8
skyline_burst(MX, y, CW, 96)
y += 96 + 10
hline(MX, y, CW, INK, 2)
y += 12

# ---- middle row: Bitcoin | Bolton (flow-based: advance past the taller column)
col_w = (CW - 24) // 2
x2 = MX + col_w + 24
yy = y
yy = kicker(MX, yy, "MARKETS")
yy = para(MX, yy, "BITCOIN FALLS BELOW $50,000", 4, col_w, INK, lead=6)
bitcoin_chart(MX, yy + 2, col_w, 78)
yy = para(MX, yy + 86, "CRYPTO SLIDES ON ENCRYPTION-SECURITY FEARS.", 2,
           col_w, INK, lead=4)
yy2 = y
yy2 = kicker(x2, yy2, "UNITED STATES")
yy2 = para(x2, yy2, "BOLTON JAILED FOR SIX MONTHS", 4, col_w, INK, lead=6)
bars_gavel(x2, yy2 + 2, col_w, 78)
yy2 = para(x2, yy2 + 86, "EX-TRUMP ADVISER SENTENCED FOR MISHANDLING "
                          "CLASSIFIED MATERIAL.", 2, col_w, INK, lead=4)
vline(MX + col_w + 12, y, max(yy, yy2) - y, INK, 1)
y = max(yy, yy2) + 10
hline(MX, y, CW, INK, 2)
y += 12

# ---- lower row: RBI | Chess
yy = y
yy = kicker(MX, yy, "INDIA - ECONOMY")
yy = para(MX, yy, "RBI LIFTS RATE TO 6%", 4, col_w, INK, lead=6)
bank_building(MX, yy + 2, col_w, 78)
yy = para(MX, yy + 86, "RESERVE BANK RAISES THE REPO RATE BY 50 POINTS "
                        "TO TAME INFLATION.", 2, col_w, INK, lead=4)
yy2 = y
yy2 = kicker(x2, yy2, "SPORT - CHESS")
yy2 = para(x2, yy2, "GUKESH DRAWS GAME 9", 4, col_w, INK, lead=6)
chess_board(x2, yy2 + 2, col_w, 78)
yy2 = para(x2, yy2 + 86, "SINDAROV HOLDS A TWO-POINT LEAD IN THE WORLD "
                          "TITLE MATCH IN GENEVA.", 2, col_w, INK, lead=4)
vline(MX + col_w + 12, y, max(yy, yy2) - y, INK, 1)
y = max(yy, yy2) + 10
hline(MX, y, CW, INK, 2)
y += 12

# ---- bottom strip: UN famine appeal
yy = y
globe_wheat(MX, yy, 150, 62)
tx = MX + 168
yy2 = kicker(tx, yy + 2, "AFRICA - AID")
yy2 = para(tx, yy2, "UN SEEKS $2.8BN TO FIGHT FAMINE", 3, CW - 168, INK, lead=5)
para(tx, yy2 + 2, "APPEAL TO TACKLE HUNGER AND FAMINE RISK IN THE HORN "
                  "OF AFRICA.", 2, CW - 168, INK, lead=4)
y += 62 + 12
hline(MX, y, CW, INK, 2)
y += 8
draw_center(W // 2, y, "THE WORLD - SATURDAY, 5 DECEMBER 2026", 2, GREY)

# -------------------------------------------------------------------- PNG
outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
os.makedirs(outdir, exist_ok=True)
path = os.path.join(outdir, "entry.png")


def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
raw = bytearray()
for yy in range(H):
    raw.append(0)
    raw += buf[yy * W * 3:(yy + 1) * W * 3]
png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
       + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
       + chunk(b"IEND", b""))
with open(path, "wb") as f:
    f.write(png)
print("wrote %s %d bytes" % (path, len(png)))
