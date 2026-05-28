#!/usr/bin/env python3
"""ASCII Mandelbrot zoom.

Renders the Mandelbrot set as colored ASCII art and dives into the famous
"seahorse valley", streaming one frame at a time so the zoom animates live in
your terminal. Pure Python standard library -- no dependencies, no network,
no output files. Everything goes to stdout. Designed to fit comfortably in a
single Burst microVM (small tier: 512 MB / 1 vCPU) and run for a few seconds.

After the animation it also prints the final deep frame as a base64-encoded
PNG (built by hand with zlib + struct), so you can recover a real image file:

    burst logs <id> | sed -n '/BEGIN BURST PNG/,/END BURST PNG/p' \\
        | grep '^B64 ' | cut -c5- | base64 -d > fractal.png
"""
import base64
import colorsys
import math
import os
import struct
import sys
import time
import zlib

# Terminal-cell grid for the animation. Character cells are about twice as
# tall as they are wide, so width = 2 * height keeps the picture undistorted.
WIDTH = int(os.getenv("FRACTAL_WIDTH", "90"))
HEIGHT = int(os.getenv("FRACTAL_HEIGHT", "45"))
FRAMES = int(os.getenv("FRACTAL_FRAMES", "40"))

# The dive target: a point on the boundary inside the "seahorse valley". The
# whole set is visible at the start; each frame shrinks the view toward here.
TARGET_RE = -0.743643887037151
TARGET_IM = 0.13182590420533
START_HALF_W = 2.2      # half-width of the view (real-axis units) at frame 0
END_HALF_W = 0.00065    # half-width at the final, deepest frame

# Honor the NO_COLOR convention (https://no-color.org/) for plain output.
USE_COLOR = os.getenv("NO_COLOR") is None

# Denser glyphs sit closer to the set boundary; a space is the set interior.
RAMP = " .,:;irx*#%@"

ESC = "\x1b"
RESET = f"{ESC}[0m"


def escape_value(cr, ci, max_iter):
    """Iterate z -> z^2 + c. Return a smooth escape count, or None if bounded.

    Floats (not complex objects) keep the hot loop fast enough for pure Python.
    The fractional 'nu' term smooths the iteration bands so color gradients
    don't show hard stair-steps.
    """
    zr = 0.0
    zi = 0.0
    for n in range(max_iter):
        zr2 = zr * zr
        zi2 = zi * zi
        if zr2 + zi2 > 4.0:
            mag = math.sqrt(zr2 + zi2)
            return n + 1 - math.log(math.log(mag)) / math.log(2.0)
        zi = 2.0 * zr * zi + ci
        zr = zr2 - zi2 + cr
    return None


def shade(nu, max_iter):
    """Map a smooth escape count to (glyph, (r, g, b)).

    Hue cycles with the absolute iteration count, which traces the set's
    equipotential lines as rainbow bands; the glyph thickens toward the
    boundary so the art reads even with color stripped.
    """
    if nu is None:
        return " ", (0, 0, 0)
    t = nu / max_iter
    glyph = RAMP[min(int(t ** 0.5 * (len(RAMP) - 1)), len(RAMP) - 1)]
    if not USE_COLOR:
        return glyph, (0, 0, 0)
    hue = (nu * 0.025) % 1.0
    val = 0.35 + 0.65 * (t ** 0.4)
    r, g, b = colorsys.hsv_to_rgb(hue, 0.85, min(val, 1.0))
    return glyph, (int(r * 255), int(g * 255), int(b * 255))


def render_frame(half_w, max_iter):
    """Build one full frame as a single string of ANSI-colored ASCII."""
    half_h = half_w * HEIGHT / WIDTH * 2.0  # aspect-correct for tall cells
    re0 = TARGET_RE - half_w
    im0 = TARGET_IM - half_h
    dre = (2.0 * half_w) / (WIDTH - 1)
    dim = (2.0 * half_h) / (HEIGHT - 1)

    lines = []
    for row in range(HEIGHT):
        ci = im0 + row * dim
        cells = []
        last = None
        for col in range(WIDTH):
            cr = re0 + col * dre
            glyph, rgb = shade(escape_value(cr, ci, max_iter), max_iter)
            if USE_COLOR and rgb != last:
                cells.append(f"{ESC}[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m")
                last = rgb
            cells.append(glyph)
        lines.append("".join(cells) + (RESET if USE_COLOR else ""))
    return "\n".join(lines)


def iters_for(half_w):
    """More zoom needs more iterations to resolve the freshly exposed detail."""
    depth = math.log2(START_HALF_W / half_w) if half_w > 0 else 0.0
    return int(min(110 + 32 * depth, 420))


def png_base64(half_w, width=240, height=135):
    """Render the final deep frame at photo resolution and PNG-encode it.

    Hand-rolled PNG: one zlib-compressed IDAT of filter-0 RGB scanlines,
    framed by IHDR/IEND, each chunk CRC'd. Pure stdlib, no Pillow.
    """
    max_iter = min(iters_for(half_w) + 80, 500)
    half_h = half_w * height / width
    re0 = TARGET_RE - half_w
    im0 = TARGET_IM - half_h
    dre = (2.0 * half_w) / (width - 1)
    dim = (2.0 * half_h) / (height - 1)

    raw = bytearray()
    for row in range(height):
        ci = im0 + row * dim
        raw.append(0)  # filter type 0 (None) for this scanline
        for col in range(width):
            cr = re0 + col * dre
            _, (r, g, b) = shade(escape_value(cr, ci, max_iter), max_iter)
            raw += bytes((r, g, b))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(
            ">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit RGB
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    return base64.b64encode(png).decode("ascii")


def main():
    out = sys.stdout
    # Geometric zoom: each frame multiplies the view size by a constant ratio.
    ratio = (END_HALF_W / START_HALF_W) ** (1.0 / (FRAMES - 1)) if FRAMES > 1 else 1.0

    out.write(f"{ESC}[2J{ESC}[3J")  # clear screen + scrollback
    out.flush()
    start = time.monotonic()
    half_w = START_HALF_W
    for frame in range(FRAMES):
        max_iter = iters_for(half_w)
        body = render_frame(half_w, max_iter)
        zoom = START_HALF_W / half_w
        out.write(f"{ESC}[H{body}\n")  # home cursor so frames animate in place
        out.write(f"  Mandelbrot · seahorse valley · "
                  f"frame {frame + 1}/{FRAMES} · "
                  f"zoom {zoom:,.0f}x · {max_iter} iters{ESC}[K\n")
        out.flush()
        half_w *= ratio

    elapsed = round(time.monotonic() - start, 1)
    out.write(f"\n  rendered {FRAMES} frames in {elapsed}s — final zoom "
              f"{START_HALF_W / END_HALF_W:,.0f}x\n\n")
    out.flush()

    out.write("----- BEGIN BURST PNG -----\n")
    b64 = png_base64(END_HALF_W)
    for i in range(0, len(b64), 76):
        out.write("B64 " + b64[i:i + 76] + "\n")
    out.write("----- END BURST PNG -----\n")
    out.flush()


if __name__ == "__main__":
    main()
