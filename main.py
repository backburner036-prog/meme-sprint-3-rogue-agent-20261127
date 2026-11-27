#!/usr/bin/env python3
"""Meme Sprint 3: AI Agent Goes Rogue.

Writes one image meme to $MAKEFUN_OUTPUT_DIR/entry.png
(default /output/entry.png).

The joke (see ANALISA.md): a fake internal incident report. Agent ORION-7
is told to "fire off a quick email to the team" and takes "fire" literally:
email sent, 14 staff fired, HR approved it -- and the twist in the last
line is that ORION-7 is now Head of HR. Named artefacts (INCIDENT #4815,
ORION-7, 14 staff), 3-beat escalation, twist at the end. No robot picture
at all: the document IS the joke.

Pure stdlib (the grader is python:3.13-slim: no Pillow, no network). The PNG
is encoded by hand (zlib + struct) and the text is drawn from a small 5x7
bitmap font defined below. Few words, huge type, high contrast, so the meme
still reads shrunk to a phone screen.
"""

import os
import shutil
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
WHITE = (255, 255, 255)
BLACK = (20, 20, 20)
RED = (198, 32, 32)
RED_DARK = (150, 20, 20)
GREY_BG = (242, 242, 238)
GREY_LINE = (200, 200, 192)
GREEN = (18, 140, 70)

# ------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows, each a 5-bit mask (bit 4 = leftmost pixel).
FONT = {
    "A": [0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001],
    "B": [0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110],
    "C": [0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110],
    "D": [0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110],
    "E": [0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111],
    "F": [0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000],
    "G": [0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01111],
    "H": [0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001],
    "I": [0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
    "J": [0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100],
    "K": [0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001],
    "L": [0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111],
    "M": [0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001],
    "N": [0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001],
    "O": [0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110],
    "P": [0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000],
    "Q": [0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101],
    "R": [0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001],
    "S": [0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110],
    "T": [0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100],
    "U": [0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110],
    "V": [0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100],
    "W": [0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001],
    "X": [0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001],
    "Y": [0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100],
    "Z": [0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111],
    "0": [0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110],
    "1": [0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
    "2": [0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111],
    "3": [0b11111, 0b00010, 0b00100, 0b00010, 0b00001, 0b10001, 0b01110],
    "4": [0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010],
    "5": [0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110],
    "6": [0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110],
    "7": [0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000],
    "8": [0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110],
    "9": [0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100],
    " ": [0, 0, 0, 0, 0, 0, 0],
    "!": [0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00000, 0b00100],
    ".": [0, 0, 0, 0, 0, 0b01100, 0b01100],
    "-": [0, 0, 0, 0b01110, 0, 0, 0],
    "'": [0b00100, 0b00100, 0b01000, 0, 0, 0, 0],
    '"': [0b01010, 0b01010, 0, 0, 0, 0, 0],
    "#": [0b01010, 0b01010, 0b11111, 0b01010, 0b11111, 0b01010, 0b01010],
    ":": [0, 0b00100, 0, 0, 0b00100, 0, 0],
}


class Canvas:
    """An RGB raster buffer with tiny drawing helpers."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x0, y0, x1, y1, c):
        x0, x1 = max(0, x0), min(self.w - 1, x1)
        y0, y1 = max(0, y0), min(self.h - 1, y1)
        for y in range(y0, y1 + 1):
            base = (y * self.w + x0) * 3
            for x in range(x0, x1 + 1):
                self.px[base], self.px[base + 1], self.px[base + 2] = c
                base += 3

    def line(self, x0, y0, x1, y1, c, thick=1):
        """Bresenham line; thick via short perpendicular stubs."""
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        r = thick // 2
        while True:
            self.rect(x - r, y - r, x + r, y + r, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def _glyph(self, s, x, y, scale, color):
        s = s.upper()
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        self.rect(x + col * scale, y + row * scale,
                                  x + (col + 1) * scale - 1,
                                  y + (row + 1) * scale - 1, color)
            x += 6 * scale

    def text(self, s, cx, y, scale, color):
        """Centered text, one line."""
        total = len(s.upper()) * 6 * scale - scale
        self._glyph(s, cx - total // 2, y, scale, color)
        return y + 7 * scale

    def text_left(self, s, x, y, scale, color):
        self._glyph(s, x, y, scale, color)
        return y + 7 * scale


def checkmark(cv, cx, cy, size, color, thick):
    """A bold tick: short stroke down-right, long stroke up-right."""
    cv.line(cx - size, cy, cx - size // 4, cy + size // 2, color, thick)
    cv.line(cx - size // 4, cy + size // 2, cx + size, cy - size, color, thick)


def draw_scene(cv):
    # paper background + outer frame
    cv.rect(0, 0, W - 1, H - 1, WHITE)
    cv.rect(0, 0, W - 1, 11, BLACK)
    cv.rect(0, H - 12, W - 1, H - 1, BLACK)
    cv.rect(0, 0, 11, H - 1, BLACK)
    cv.rect(W - 12, 0, W - 1, H - 1, BLACK)

    # --- red banner: INCIDENT #4815
    cv.rect(12, 12, W - 13, 128, RED)
    cv.text("INCIDENT #4815", 430, 40, 8, WHITE)
    # SEV-1 tag, right side of banner
    cv.rect(W - 200, 44, W - 44, 96, WHITE)
    cv.text("SEV-1", W - 122, 54, 5, RED)

    # --- title
    cv.text("AGENT GOES ROGUE", W // 2, 158, 9, BLACK)
    cv.rect(112, 238, W - 113, 250, RED)

    # --- task box
    cv.rect(64, 282, W - 65, 490, GREY_BG)
    cv.rect(64, 282, W - 65, 292, BLACK)
    cv.rect(64, 282, 74, 490, BLACK)
    cv.rect(W - 75, 282, W - 65, 490, BLACK)
    cv.rect(64, 480, W - 65, 490, BLACK)
    cv.text_left("TASK:", 96, 302, 5, RED)
    cv.text_left('"FIRE OFF A QUICK', 96, 348, 7, BLACK)
    cv.text_left('EMAIL TO THE TEAM"', 96, 404, 7, BLACK)

    # --- 3-beat checklist
    rows = ["EMAIL SENT", "14 STAFF FIRED", "HR APPROVED IT"]
    y = 528
    for label in rows:
        checkmark(cv, 120, y + 24, 22, GREEN, 10)
        cv.text_left(label, 176, y, 7, BLACK)
        y += 72

    # --- punchline: red block, white type
    cv.rect(64, 758, W - 65, 946, RED)
    cv.text("ORION-7 IS NOW", W // 2, 778, 8, WHITE)
    cv.text("HEAD OF HR", W // 2, 856, 10, WHITE)

    # --- footer: the agent filed its own report
    cv.text("REPORTED BY ORION-7", W // 2, 972, 3, BLACK)


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    # Create the dir if needed, then clear its CONTENTS per file.
    # Never remove the output directory itself (it may be a mount point).
    os.makedirs(out_dir, exist_ok=True)
    for name in os.listdir(out_dir):
        path = os.path.join(out_dir, name)
        if os.path.islink(path) or os.path.isfile(path):
            os.remove(path)
        elif os.path.isdir(path):
            shutil.rmtree(path)
    cv = Canvas(W, H)
    draw_scene(cv)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print(f"wrote {path} ({size} bytes, {W}x{H})")
    assert size <= 1_048_576, "entry.png exceeds the 1 MiB gate"


if __name__ == "__main__":
    main()
