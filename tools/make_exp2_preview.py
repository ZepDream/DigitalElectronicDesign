# -*- coding: utf-8 -*-
"""Pixel-accurate preview renderer for exp2 (ST7735S 128x160, scale x4).

The header band (name / student ID, 12x12 Chinese font) is copied from the
existing preview.png; the key area is redrawn from font.h with the same layout
constants as USER/Src/main.c (KEY_ZOOM / KEY_Y), so the picture always matches
the code.

usage:
    python tools/make_exp2_preview.py            # key 10 -> "A"
    python tools/make_exp2_preview.py 7          # key  7 -> "7"
"""
import io
import os
import re
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP2 = os.path.join(ROOT, "exp2", "Exp2_Keypad")
FONT_H = os.path.join(EXP2, "HARDWARE", "TFT", "font.h")
PREVIEW = os.path.join(EXP2, "preview.png")

SCALE = 4                 # png upscale factor
LCD_W, LCD_H = 128, 160

# main.c layout constants
HEADER_H = 28
KEY_ZOOM = 4
KEY_X = 48
KEY_Y = 62


# --------------------------------------------------------------------- PNG I/O
def read_png(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    i, idat, w, h = 8, b"", 0, 0
    while i < len(data):
        ln = struct.unpack(">I", data[i:i + 4])[0]
        typ = data[i + 4:i + 8]
        body = data[i + 8:i + 8 + ln]
        if typ == b"IHDR":
            w, h, bd, ct, _, _, il = struct.unpack(">IIBBBBB", body)
            assert (bd, ct, il) == (8, 2, 0), (bd, ct, il)
        elif typ == b"IDAT":
            idat += body
        i += 12 + ln
    raw = zlib.decompress(idat)
    stride = w * 3
    px, prev = [], bytearray(stride)
    pos = 0
    for _ in range(h):
        ft = raw[pos]
        pos += 1
        line = bytearray(raw[pos:pos + stride])
        pos += stride
        for x in range(stride):
            a = line[x - 3] if x >= 3 else 0
            b = prev[x]
            c = prev[x - 3] if x >= 3 else 0
            if ft == 1:
                line[x] = (line[x] + a) & 0xFF
            elif ft == 2:
                line[x] = (line[x] + b) & 0xFF
            elif ft == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 0xFF
            elif ft == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 0xFF
        px.append(bytes(line))
        prev = line
    return w, h, px


def write_png(path, w, h, rows):
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(typ, body):
        return (struct.pack(">I", len(body)) + typ + body +
                struct.pack(">I", zlib.crc32(typ + body) & 0xFFFFFFFF))

    out = b"\x89PNG\r\n\x1a\n"
    out += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    out += chunk(b"IDAT", zlib.compress(raw, 9))
    out += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(out)


# ---------------------------------------------------------------------- font
def load_asc2_1608():
    src = io.open(FONT_H, encoding="utf-8", errors="replace").read()
    start = src.index("asc2_1608[95][16]")
    end = src.index("};", start)
    body = re.sub(r"/\*.*?\*/", "", src[start:end], flags=re.S)
    vals = [int(v, 16) for v in re.findall(r"0x([0-9A-Fa-f]{2})", body)]
    assert len(vals) == 95 * 16, len(vals)
    return [vals[i * 16:(i + 1) * 16] for i in range(95)]


ASC2 = load_asc2_1608()


class Canvas(object):
    def __init__(self, w, h, color=(0, 0, 0)):
        self.w, self.h = w, h
        self.px = [[color] * w for _ in range(h)]

    def fill(self, x1, y1, x2, y2, color):
        for y in range(y1, y2 + 1):
            row = self.px[y]
            for x in range(x1, x2 + 1):
                row[x] = color

    def char_zoom(self, x, y, ch, fc, bc, zoom):
        """LCD_ShowCharZoom(): 8x16 glyph, each pixel becomes zoom x zoom."""
        glyph = ASC2[ord(ch) - 0x20]
        self.fill(x, y, x + 8 * zoom - 1, y + 16 * zoom - 1, bc)
        for row in range(16):
            temp = glyph[row]
            for t in range(8):
                if temp & 0x01:
                    px, py = x + t * zoom, y + row * zoom
                    self.fill(px, py, px + zoom - 1, py + zoom - 1, fc)
                temp >>= 1


def palette():
    """Colours used by the shipped preview: RGB565 expanded with <<3 / <<2."""
    return {
        "black":  (0, 0, 0),        # BLACK  0x0000
        "white":  (248, 252, 248),  # WHITE  0xFFFF
        "cyan":   (0, 252, 248),    # CYAN   0x07FF
        "yellow": (248, 252, 0),    # YELLOW 0xFFE0
        "gray":   (128, 128, 128),  # GRAY   0x8410
    }


def render(pal, key):
    c = Canvas(LCD_W, LCD_H)

    # header: copied verbatim from the shipped preview (never changes)
    src_w, src_h, src = read_png(PREVIEW)
    assert (src_w, src_h) == (LCD_W * SCALE, LCD_H * SCALE)
    for y in range(HEADER_H + 1):
        srow = src[y * SCALE + SCALE // 2]
        for x in range(LCD_W):
            o = (x * SCALE + SCALE // 2) * 3
            c.px[y][x] = (srow[o], srow[o + 1], srow[o + 2])

    ch = "%X" % key                      # 10 -> "A" ... 15 -> "F"
    color = pal["white"] if ch <= "9" else pal["yellow"]
    c.char_zoom(KEY_X, KEY_Y, ch, color, pal["black"], KEY_ZOOM)
    return c


def to_rows(c):
    rows = []
    for y in range(c.h):
        line = bytearray()
        for x in range(c.w):
            line += bytes(c.px[y][x]) * SCALE
        for _ in range(SCALE):
            rows.append(bytes(line))
    return rows


def main():
    key = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    c = render(palette(), key)
    write_png(PREVIEW, LCD_W * SCALE, LCD_H * SCALE, to_rows(c))
    print("wrote %s  (%dx%d, key %d -> '%s')"
          % (PREVIEW, LCD_W * SCALE, LCD_H * SCALE, key, "%X" % key))
    return 0


if __name__ == "__main__":
    sys.exit(main())
