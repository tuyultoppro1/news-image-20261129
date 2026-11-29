#!/usr/bin/env python3
"""news-image-20261129: front page of 'The World Today' for Sunday 29 Nov 2026.

Pure Python 3 stdlib (zlib, struct, os). No network, no files read at run time.
Draws a 1600x1000 newspaper front page and writes $MAKEFUN_OUTPUT_DIR/entry.png.
All drawing code (PNG encoder, rasterizer, 5x7 bitmap font) is written from
scratch for this entry.
"""
import os
import struct
import zlib

W, H = 1600, 1000

# ---------------------------------------------------------------- palette
PAPER   = (247, 242, 231)
INK     = (18, 18, 18)
NAVY    = (26, 42, 74)
RED     = (178, 34, 34)
BLUE    = (30, 90, 168)
GOLD    = (212, 160, 32)
GREEN   = (34, 120, 70)
GREY    = (110, 110, 105)
LIGHT   = (232, 226, 212)
WHITE   = (255, 255, 255)
SKY     = (150, 200, 235)
ORANGE  = (220, 110, 30)

# ---------------------------------------------------------------- canvas
px = bytearray(W * H * 3)


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i + 1], px[i + 2] = c


def fill_rect(x, y, w, h, c):
    x0 = max(0, x); y0 = max(0, y)
    x1 = min(W, x + w); y1 = min(H, y + h)
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = (yy * W + xx) * 3
            px[i], px[i + 1], px[i + 2] = c


def rect(x, y, w, h, c, t=1):
    fill_rect(x, y, w, t, c)
    fill_rect(x, y + h - t, w, t, c)
    fill_rect(x, y, t, h, c)
    fill_rect(x + w - t, y, t, h, c)


def hline(x, y, w, c, t=1):
    fill_rect(x, y, w, t, c)


def vline(x, y, h, c, t=1):
    fill_rect(x, y, t, h, c)


def line(x0, y0, x1, y1, c, t=1):
    dx = abs(x1 - x0); dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        fill_rect(x0 - t // 2, y0 - t // 2, t, t, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy; x0 += sx
        if e2 <= dx:
            err += dx; y0 += sy


def fill_circle(cx, cy, r, c):
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)


def circle(cx, cy, r, c, t=2):
    for k in range(t):
        rr = r - k
        for a in range(0, 360):
            import math
            x = int(cx + rr * math.cos(math.radians(a)))
            y = int(cy + rr * math.sin(math.radians(a)))
            set_px(x, y, c)


def fill_poly(points, c):
    # scanline fill for a simple polygon
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_rect(int(xs[i]), y, int(xs[i + 1]) - int(xs[i]) + 1, 1, c)


# ---------------------------------------------------------------- 5x7 font
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    '*': ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
}

CHAR_W = 6  # 5 px glyph + 1 px gap


def text_w(s, scale):
    return len(s) * CHAR_W * scale - scale


def draw_text(x, y, s, scale, c):
    s = s.upper()
    for ci, ch in enumerate(s):
        g = FONT.get(ch, FONT['?'])
        ox = x + ci * CHAR_W * scale
        for r, row in enumerate(g):
            for cc, bit in enumerate(row):
                if bit == '1':
                    fill_rect(ox + cc * scale, y + r * scale, scale, scale, c)
    return x + text_w(s, scale)


def draw_text_center(cx, y, s, scale, c):
    draw_text(cx - text_w(s, scale) // 2, y, s, scale, c)


def wrap_lines(s, scale, max_w):
    words = s.upper().split()
    lines, cur = [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if text_w(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def draw_para(x, y, s, scale, max_w, c, leading=None):
    if leading is None:
        leading = 9 * scale
    for ln in wrap_lines(s, scale, max_w):
        draw_text(x, y, ln, scale, c)
        y += leading
    return y


# ---------------------------------------------------------------- PNG encoder
def chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter None
        raw += px[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n"
    data += chunk(b"IHDR", ihdr)
    data += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    data += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)


# ---------------------------------------------------------------- page
def main():
    fill_rect(0, 0, W, H, PAPER)

    # --- masthead
    fill_rect(0, 0, W, 10, NAVY)
    draw_text_center(W // 2, 26, "THE WORLD TODAY", 10, NAVY)
    hline(40, 108, W - 80, INK, 4)
    hline(40, 116, W - 80, INK, 2)

    # --- dateline band: date must be unmistakable
    fill_rect(40, 130, W - 80, 76, NAVY)
    draw_text_center(W // 2, 140, "SUNDAY, 29 NOVEMBER 2026", 5, WHITE)
    draw_text_center(W // 2, 182, "29 NOVEMBER 2026  -  SUNDAY EDITION", 2, GOLD)
    draw_text(48, 216, "NO. 334  -  PRICE: ONE WORLD", 2, GREY)
    draw_text(1600 - 48 - text_w("WORLD NEWS IN ONE PICTURE", 2), 216,
              "WORLD NEWS IN ONE PICTURE", 2, GREY)
    hline(40, 240, W - 80, INK, 3)

    # --- LEAD: Spain election (left, wide)
    lx, ly, lw = 40, 258, 940
    draw_text(lx, ly, "SPAIN VOTES TODAY", 6, RED)
    draw_text(lx, ly + 52, "IN SNAP GENERAL ELECTION", 6, INK)
    draw_text(lx, ly + 104,
              "38.7 MILLION VOTERS  -  350 SEATS  -  POLLS 09:00-20:00 CET", 2, NAVY)
    hline(lx, ly + 132, 600, INK, 2)
    body = ("SPANIARDS HEAD TO THE POLLS TODAY IN A SNAP GENERAL ELECTION "
            "THAT COULD BRING THE FAR RIGHT INTO GOVERNMENT FOR THE FIRST "
            "TIME SINCE FRANCO. CONSERVATIVES LEAD THE POLLS AS 38.7 MILLION "
            "VOTERS CHOOSE 350 MEMBERS OF CONGRESS.")
    draw_para(lx, ly + 148, body, 2, lw - 330, INK)

    # ballot-box illustration (right of the lead text)
    bx, by = lx + 640, ly + 148
    fill_rect(bx, by, 260, 22, GOLD)          # ballot paper
    fill_rect(bx + 20, by + 5, 220, 5, INK)
    fill_rect(bx + 20, by + 13, 160, 5, INK)
    line(bx + 30, by + 34, bx + 60, by + 64, GREEN, 6)
    line(bx + 60, by + 64, bx + 110, by + 14, GREEN, 6)
    fill_rect(bx + 10, by + 72, 240, 8, INK)       # slot
    fill_rect(bx + 10, by + 80, 240, 100, RED)     # box
    fill_rect(bx + 10, by + 80, 240, 10, RED)      # Spanish stripes
    fill_rect(bx + 10, by + 90, 240, 20, GOLD)
    fill_rect(bx + 10, by + 110, 240, 10, RED)
    draw_text(bx + 42, by + 132, "VOTA", 4, WHITE)
    draw_text(bx + 30, by + 162, "SPAIN 2026", 2, WHITE)

    # --- RIGHT column: Taiwan
    rx, ry, rw = 1020, 252, 540
    fill_rect(rx, ry, rw, 330, LIGHT)
    rect(rx, ry, rw, 330, INK, 2)
    draw_text(rx + 16, ry + 14, "TAIWAN VOTES KMT", 3, NAVY)
    draw_text(rx + 16, ry + 44, "NUCLEAR REFERENDUM PASSES", 3, INK)
    # island shape (top-right, clear of the text column)
    ix, iy = rx + 370, ry + 84
    fill_poly([(ix, iy), (ix + 60, iy + 10), (ix + 90, iy + 60),
               (ix + 70, iy + 130), (ix + 20, iy + 150), (ix - 10, iy + 90)],
              GREEN)
    fill_circle(ix + 45, iy + 70, 26, WHITE)
    circle(ix + 45, iy + 70, 26, GREEN, 3)
    line(ix + 32, iy + 72, ix + 42, iy + 82, GREEN, 5)
    line(ix + 42, iy + 82, ix + 60, iy + 58, GREEN, 5)
    draw_para(rx + 16, ry + 84,
              "THE OPPOSITION KMT WON 11 OF 22 MAYOR AND COUNTY POSTS IN "
              "TAIWAN'S LOCAL ELECTIONS. VOTERS ALSO BACKED NUCLEAR POWER: "
              "7.4 MILLION YES TO 4.6 MILLION NO.", 2, 330, INK)
    draw_text(rx + 16, ry + 292, "KMT 11  -  DPP 10  -  YES 62%", 2, RED)

    # --- SECOND row: Afghanistan + Davis Cup + Macy's
    y2 = 628
    # Afghanistan
    ax, aw = 40, 500
    fill_rect(ax, y2, aw, 210, WHITE)
    rect(ax, y2, aw, 210, INK, 2)
    draw_text(ax + 14, y2 + 12, "AFGHANISTAN: SCHOOL BLAST", 3, RED)
    draw_para(ax + 14, y2 + 48,
              "AT LEAST 10 KILLED AND 110 WOUNDED, MOSTLY CHILDREN, IN AN "
              "EXPLOSION BESIDE A SCHOOL IN ASADABAD, KUNAR. THE BLAST CAME "
              "FROM A NEARBY EXPLOSIVES DEPOT.", 2, aw - 28 - 170, INK)
    # school building icon
    sx, sy = ax + 350, y2 + 125
    fill_rect(sx, sy, 130, 70, NAVY)
    fill_poly([(sx - 10, sy), (sx + 65, sy - 30), (sx + 140, sy)], RED)
    fill_rect(sx + 55, sy + 30, 20, 40, GOLD)
    draw_text(ax + 14, y2 + 176, "KUNAR PROVINCE  -  SATURDAY", 2, GREY)

    # Davis Cup
    dx, dw = 570, 500
    fill_rect(dx, y2, dw, 210, WHITE)
    rect(dx, y2, dw, 210, INK, 2)
    draw_text(dx + 14, y2 + 12, "DAVIS CUP: SPAIN INTO FINAL", 3, NAVY)
    draw_para(dx + 14, y2 + 48,
              "CARLOS ALCARAZ POWERS SPAIN PAST GREAT BRITAIN 2-0 IN BOLOGNA. "
              "JODAR BEAT NORRIE 6-2, 7-5; ALCARAZ BEAT FERY 6-2, 6-1.", 2,
              dw - 190, INK)
    # tennis ball
    fill_circle(dx + 400, y2 + 130, 52, (190, 220, 60))
    circle(dx + 400, y2 + 130, 52, INK, 3)
    line(dx + 356, y2 + 96, dx + 400, y2 + 130, WHITE, 5)
    line(dx + 400, y2 + 130, dx + 444, y2 + 164, WHITE, 5)
    draw_text(dx + 14, y2 + 176, "BOLOGNA  -  SPAIN 2, BRITAIN 0", 2, GREY)

    # Macy's parade
    mx, mw = 1100, 460
    fill_rect(mx, y2, mw, 210, WHITE)
    rect(mx, y2, mw, 210, INK, 2)
    draw_text(mx + 14, y2 + 12, "MACY'S 100TH PARADE", 3, RED)
    draw_para(mx + 14, y2 + 48,
              "NEW YORK'S 100TH THANKSGIVING DAY PARADE FINALLY STEPS OFF "
              "AFTER A FIRST-EVER STORM POSTPONEMENT. 100 BALLOONS, 2.5 MILES "
              "DOWN MANHATTAN.", 2, mw - 170, INK)
    # balloon
    fill_circle(mx + 375, y2 + 105, 48, RED)
    fill_poly([(mx + 360, y2 + 150), (mx + 390, y2 + 150),
               (mx + 375, y2 + 168)], RED)
    line(mx + 375, y2 + 168, mx + 375, y2 + 200, INK, 2)
    fill_circle(mx + 355, y2 + 88, 10, WHITE)
    draw_text(mx + 14, y2 + 176, "NEW YORK  -  SATURDAY 8:30 AM", 2, GREY)

    # --- BOTTOM strip: quake + footer
    y3 = 852
    fill_rect(40, y3, W - 80, 84, NAVY)
    draw_text(64, y3 + 10, "ALSO TODAY:", 3, GOLD)
    draw_text(64, y3 + 38, "MAGNITUDE 5.0 QUAKE RATTLES LOS ANGELES  -  NO MAJOR DAMAGE", 2, WHITE)
    draw_text(64, y3 + 60, "ISRAEL UNITY TALKS STALL  -  NETANYAHU OFFERS RIVAL EISENKOT FIRST TURN AS PM", 2, WHITE)
    # seismograph zigzag
    zx, zy = 1240, y3 + 10
    pts = [(zx, zy + 30), (zx + 30, zy + 30), (zx + 45, zy + 8),
           (zx + 60, zy + 52), (zx + 75, zy + 20), (zx + 90, zy + 40),
           (zx + 110, zy + 30), (zx + 140, zy + 30), (zx + 155, zy + 10),
           (zx + 170, zy + 50), (zx + 185, zy + 30), (zx + 220, zy + 30)]
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], GOLD, 3)

    draw_text_center(W // 2, 952,
                     "THE WORLD TODAY  -  SUNDAY, 29 NOVEMBER 2026", 2, GREY)

    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    write_png(os.path.join(out, "entry.png"))
    print("wrote", os.path.join(out, "entry.png"))


if __name__ == "__main__":
    main()
