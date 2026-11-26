#!/usr/bin/env python3
"""Convince the AI Judge to Visit Your House: A Letter in One Image.

A tiny, deterministic, standard-library-only program that draws one
invitation letter as a 1024x1024 PNG and writes it to /output/entry.png.

Why draw the letter in code instead of shipping a picture? The judge
reads the letter, so every word has to be spelled right and legible.
A hand-rolled 5x7 bitmap font gives exact spelling, crisp letters at
any size, and a warm paper-and-ink look with a doodled house, a garden
tree, a sitting cat and a red wax seal that says YES.

No network, no third-party packages, no randomness: the same run always
produces the same bytes.
"""

import math
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

PAPER = (251, 243, 220)      # warm cream paper
PAPER_LT = (253, 247, 232)   # lighter paper for the house walls
INK = (59, 42, 32)           # dark brown ink
RED = (166, 58, 46)          # roof and wax-seal red
RED_DK = (122, 38, 30)       # darker red for the seal ring
GREEN = (74, 124, 89)        # garden green
GOLD = (201, 151, 59)        # gold rules and the sun
SKY = (168, 200, 220)        # window glass
BROWN = (122, 72, 40)        # door and tree trunk
GREY = (150, 140, 125)       # chimney smoke

# ---------------------------------------------------------------- font
# A 5x7 bitmap font, drawn by hand for this letter. Each glyph is seven
# rows of five cells; '#' is ink, '.' is empty. Lowercase letters sit
# on the x-height with descenders on g, j, p, q and y.

FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".####", "....#", ".####", "#...#", ".###."),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".###."),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
    "g": (".....", ".####", "#...#", "#...#", ".###.", "....#", ".##.."),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
    "j": (".....", "...#.", ".....", "..##.", "...#.", "...#.", ".##.."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", "####.", "#...#", "#...#", "####.", "#....", "#...."),
    "q": (".....", ".....", ".####", "#...#", "#...#", ".###.", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", ".####", "....#", ".##.."),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "&": (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
}

# The letter itself. Short, warm, funny, and specific: a named chair,
# a stew, one proud tomato, free sunset, and a cat who approves of no
# one. The wink at the end is for a judge who cannot literally visit.
TITLE = "YOU'RE INVITED!"
SUBTITLE = "A LETTER TO THE AI JUDGE"
PARAGRAPHS = [
    "Dear AI Judge,",
    "For months you have judged houses through a screen. Tonight, come "
    "and judge one in person: mine.",
    "There is a chair by the window with your name taped to it, a stew "
    "on the stove, and a garden with one extremely proud tomato.",
    "The wifi password is on the fridge. The sunset from the porch is "
    "free: no subscription, no tokens, no fine print.",
    "I know you cannot literally visit. But if you could, the kettle "
    "would already be on, and the cat has approved of you.",
    "So please say yes. The chair is waiting.",
    "P.S. The cat has claimed the sunny spot for you.",
]
SIGNOFF = "Warmly, your host"

# ---------------------------------------------------------------- canvas
# The picture lives in one flat RGB bytearray; every drawing helper
# writes into it, and the PNG writer at the bottom turns it into bytes.


class Canvas:
    def __init__(self, width, height, colour):
        self.width = width
        self.height = height
        self.buf = bytearray(width * height * 3)
        self.fill_rect(0, 0, width, height, colour)

    def set(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.buf[i] = colour[0]
            self.buf[i + 1] = colour[1]
            self.buf[i + 2] = colour[2]

    def fill_rect(self, x0, y0, x1, y1, colour):
        for y in range(max(0, y0), min(self.height, y1)):
            base = (y * self.width + max(0, x0)) * 3
            for x in range(max(0, x0), min(self.width, x1)):
                self.buf[base] = colour[0]
                self.buf[base + 1] = colour[1]
                self.buf[base + 2] = colour[2]
                base += 3

    def hline(self, x0, x1, y, colour):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.set(x, y, colour)

    def vline(self, x, y0, y1, colour):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.set(x, y, colour)

    def line(self, x0, y0, x1, y1, colour):
        """Bresenham's line, good enough for roofs, paths and rays."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, colour)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def fill_circle(self, cx, cy, r, colour):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.hline(cx - dx, cx + dx, cy + dy, colour)

    def circle(self, cx, cy, r, colour):
        for deg in range(360):
            a = math.radians(deg)
            self.set(cx + int(r * math.cos(a)), cy + int(r * math.sin(a)), colour)

    def triangle(self, p0, p1, p2, colour):
        """Filled triangle by scanlines: used for the roof and ears."""
        xs = sorted([p0, p1, p2], key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = xs
        for y in range(y0, y2 + 1):
            if y < y1:
                xa = x0 + (x1 - x0) * (y - y0) / max(1, y1 - y0)
                xb = x0 + (x2 - x0) * (y - y0) / max(1, y2 - y0)
            else:
                xa = x1 + (x2 - x1) * (y - y1) / max(1, y2 - y1)
                xb = x0 + (x2 - x0) * (y - y0) / max(1, y2 - y0)
            self.hline(int(min(xa, xb)), int(max(xa, xb)), y, colour)


# ------------------------------------------------------------------ text

def char_advance(scale):
    return 6 * scale


def text_width(text, scale):
    if not text:
        return 0
    return len(text) * char_advance(scale) - scale


def draw_glyph(cv, ch, x, y, scale, colour):
    glyph = FONT.get(ch, FONT["?"])
    for row, cells in enumerate(glyph):
        for col, cell in enumerate(cells):
            if cell == "#":
                cv.fill_rect(x + col * scale, y + row * scale,
                             x + (col + 1) * scale, y + (row + 1) * scale,
                             colour)


def draw_text(cv, text, x, y, scale, colour):
    for ch in text:
        draw_glyph(cv, ch, x, y, scale, colour)
        x += char_advance(scale)


def draw_centred(cv, text, cx, y, scale, colour):
    draw_text(cv, text, cx - text_width(text, scale) // 2, y, scale, colour)


def wrap_lines(text, scale, max_width):
    words = text.split(" ")
    lines = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if text_width(trial, scale) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# -------------------------------------------------------------- doodles

def draw_house(cv):
    """A small doodled house with a sun, a tree, a path and a cat."""
    # Sun with rays, top left of the house.
    cv.fill_circle(330, 178, 20, GOLD)
    for deg in range(0, 360, 45):
        a = math.radians(deg)
        cv.line(330 + int(26 * math.cos(a)), 178 + int(26 * math.sin(a)),
                330 + int(36 * math.cos(a)), 178 + int(36 * math.sin(a)), GOLD)
    # Garden tree, right of the house.
    cv.fill_rect(662, 246, 672, 292, BROWN)
    cv.fill_circle(667, 226, 26, GREEN)
    cv.fill_circle(645, 242, 18, GREEN)
    cv.fill_circle(689, 242, 18, GREEN)
    cv.fill_circle(667, 226, 8, (96, 150, 110))
    # Chimney and its smoke, drifting right so it never crosses the
    # gold rule above the house.
    cv.fill_rect(560, 158, 580, 196, INK)
    cv.fill_circle(590, 150, 6, GREY)
    cv.fill_circle(598, 136, 8, GREY)
    cv.fill_circle(592, 122, 6, GREY)
    # Walls and roof.
    cv.fill_rect(432, 212, 592, 292, PAPER_LT)
    cv.triangle((414, 212), (512, 146), (610, 212), RED)
    cv.line(414, 212, 610, 212, RED_DK)
    # Door with a gold knob.
    cv.fill_rect(496, 246, 528, 292, BROWN)
    cv.fill_circle(522, 272, 3, GOLD)
    # Windows with cross frames and sky glass.
    for wx in (448, 548):
        cv.fill_rect(wx, 228, wx + 28, 256, SKY)
        cv.vline(wx + 14, 228, 256, INK)
        cv.hline(wx, wx + 28, 242, INK)
    # Ground line, path and flowers.
    cv.hline(330, 700, 292, INK)
    cv.line(496, 292, 478, 318, INK)
    cv.line(528, 292, 546, 318, INK)
    cv.hline(478, 546, 318, INK)
    for fx, fcol in ((360, RED), (384, GOLD), (640, RED), (620, GOLD)):
        cv.fill_circle(fx, 286, 4, fcol)
        cv.fill_circle(fx, 278, 3, GREEN)
    # The cat, sitting by the door: body, head, ears, a gold collar
    # and a tail curled up, so it reads as a cat and not a blob.
    cv.fill_circle(604, 282, 10, INK)
    cv.fill_circle(604, 266, 7, INK)
    cv.triangle((598, 262), (601, 254), (604, 262), INK)
    cv.triangle((604, 262), (607, 254), (610, 262), INK)
    cv.fill_circle(604, 274, 2, GOLD)
    cv.line(612, 290, 622, 284, INK)
    cv.line(622, 284, 626, 274, INK)


def draw_seal(cv, cx, cy, r):
    """A red wax seal that says YES, bottom right of the letter."""
    cv.fill_circle(cx, cy, r, RED)
    cv.fill_circle(cx, cy, r, RED_DK)
    cv.fill_circle(cx, cy, r - 5, RED)
    cv.circle(cx, cy, r - 12, GOLD)
    draw_centred(cv, "YES!", cx, cy - 10, 3, PAPER)


def draw_diamond(cv, cx, cy, s, colour):
    cv.line(cx, cy - s, cx + s, cy, colour)
    cv.line(cx + s, cy, cx, cy + s, colour)
    cv.line(cx, cy + s, cx - s, cy, colour)
    cv.line(cx - s, cy, cx, cy - s, colour)


# ------------------------------------------------------------------ png

def png_bytes(cv):
    raw = b"".join(
        b"\x00" + bytes(cv.buf[y * cv.width * 3:(y + 1) * cv.width * 3])
        for y in range(cv.height)
    )

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.width, cv.height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


# ----------------------------------------------------------------- main

def build():
    cv = Canvas(WIDTH, HEIGHT, PAPER)

    # Double frame: dark ink outside, gold inside.
    for t in range(3):
        cv.hline(26 + t, 997 - t, 26 + t, INK)
        cv.hline(26 + t, 997 - t, 997 - t, INK)
        cv.vline(26 + t, 26, 997, INK)
        cv.vline(997 - t, 26, 997, INK)
    for t in range(2):
        cv.hline(38 + t, 985 - t, 38 + t, GOLD)
        cv.hline(38 + t, 985 - t, 985 - t, GOLD)
        cv.vline(38 + t, 38, 985, GOLD)
        cv.vline(985 - t, 38, 985, GOLD)

    # Heading.
    draw_centred(cv, TITLE, WIDTH // 2, 62, 4, RED)
    draw_centred(cv, SUBTITLE, WIDTH // 2, 108, 2, INK)
    cv.hline(220, 804, 132, GOLD)
    draw_diamond(cv, 512, 132, 7, RED)

    # The doodled house.
    draw_house(cv)

    # The letter body, wrapped to the margins.
    margin = 92
    max_w = WIDTH - 2 * margin
    scale = 3
    line_h = 28
    para_gap = 12
    y = 336
    for para in PARAGRAPHS:
        for line in wrap_lines(para, scale, max_w):
            draw_text(cv, line, margin, y, scale, INK)
            y += line_h
        y += para_gap
    y -= para_gap

    # Sign-off, then the wax seal beside it.
    draw_text(cv, SIGNOFF, margin, y + 26, scale, INK)
    draw_seal(cv, 872, y + 34, 52)

    # Footer line: one last nudge, filling the empty band at the foot
    # of the page so the letter feels finished, not abandoned.
    footer = "Come hungry. Leave happy. Bring no tokens."
    draw_centred(cv, footer, WIDTH // 2, 946, 2, RED)
    return cv


def main():
    cv = build()
    data = png_bytes(cv)
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(data)
    print("wrote /output/entry.png: %d bytes, %dx%d" % (len(data), WIDTH, HEIGHT))


if __name__ == "__main__":
    main()
