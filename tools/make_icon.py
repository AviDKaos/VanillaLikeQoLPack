"""Draw the Thunderstore icon (256x256): four tiles, one for each mod in the pack.

Usage: python -I tools/make_icon.py thunderstore/icon.png   (needs Pillow)
"""
import sys

from PIL import Image, ImageDraw

S = 1024  # draw large, downscale for smooth edges

BG_TOP, BG_BOTTOM = (24, 70, 96), (10, 30, 44)
TILE, TILE_EDGE = (36, 52, 64), (120, 150, 170)
YELLOW, WHITE, RED = (255, 220, 80), (235, 240, 245), (230, 80, 80)
FISH, FISH_DARK = (110, 190, 230), (60, 130, 170)
CAN, CAN_DARK, CAN_TOP = (196, 120, 60), (150, 88, 40), (226, 164, 96)


def gradient(size, top, bottom):
    img = Image.new("RGB", (size, size))
    d = ImageDraw.Draw(img)
    for y in range(size):
        t = y / (size - 1)
        d.line([(0, y), (size, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return img


def tile(d, x, y, w):
    d.rounded_rectangle([x, y, x + w, y + w], radius=60, fill=TILE, outline=TILE_EDGE, width=14)


def checklist(d, cx, cy):
    """A fish with a check mark over it."""
    d.ellipse([cx - 150, cy - 75, cx + 70, cy + 75], fill=FISH)
    d.polygon([(cx + 50, cy), (cx + 150, cy - 85), (cx + 150, cy + 85)], fill=FISH_DARK)
    d.line([(cx - 110, cy + 10), (cx - 45, cy + 80), (cx + 95, cy - 110)], fill=YELLOW, width=46, joint="curve")


def slot_names(d, cx, cy):
    """Three reels with a name bar under them."""
    for i, color in enumerate((FISH, RED, FISH)):
        x = cx - 150 + i * 105
        d.rounded_rectangle([x, cy - 130, x + 90, cy + 30], radius=18, fill=WHITE)
        d.ellipse([x + 18, cy - 76, x + 72, cy - 22], fill=color)
    d.rounded_rectangle([cx - 150, cy + 70, cx + 150, cy + 120], radius=25, fill=YELLOW)


def bait_shop(d, cx, cy):
    """A bait can with fast-forward arrows."""
    d.rounded_rectangle([cx - 150, cy - 90, cx + 30, cy + 135], radius=30, fill=CAN)
    d.rectangle([cx - 150, cy + 5, cx + 30, cy + 45], fill=CAN_DARK)
    d.ellipse([cx - 160, cy - 125, cx + 40, cy - 55], fill=CAN_TOP)
    for x in (cx + 50, cx + 105):
        d.polygon([(x, cy - 60), (x + 60, cy + 10), (x, cy + 80)], fill=YELLOW)


def hotbar(d, cx, cy):
    """Two slots with an arrow swapping them."""
    w = 125
    for i, x in enumerate((cx - 150, cx + 25)):
        d.rounded_rectangle([x, cy - 20, x + w, cy + 105], radius=26, fill=TILE, outline=YELLOW if i == 0 else TILE_EDGE,
                            width=14)
    d.ellipse([cx - 125, cy + 15, cx - 50, cy + 70], fill=FISH)
    d.arc([cx - 90, cy - 150, cx + 90, cy + 40], 195, 335, fill=YELLOW, width=30)
    d.polygon([(cx + 112, cy - 20), (cx + 45, cy - 62), (cx + 100, cy - 105)], fill=YELLOW)


def main(out):
    img = gradient(S, BG_TOP, BG_BOTTOM)
    d = ImageDraw.Draw(img)

    w, gap = 420, 56
    a = (S - 2 * w - gap) // 2
    b = a + w + gap
    for x, y, draw in ((a, a, checklist), (b, a, slot_names), (a, b, bait_shop), (b, b, hotbar)):
        tile(d, x, y, w)
        draw(d, x + w // 2, y + w // 2)

    img.resize((256, 256), Image.LANCZOS).save(out)


if __name__ == "__main__":
    main(sys.argv[1])
