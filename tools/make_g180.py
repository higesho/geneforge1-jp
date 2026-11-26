"""Redraw the "THE ISLE OF SUCIA" plaque of the world map background (G180.jpg) as スーシア島.

usage: python -I make_g180.py ORIGINAL_G180_JPG OUT_JPG
The letters are inpainted away (parchment texture) and the Japanese name is drawn in the
green of the original lettering, like the G142 plaque made by make_images.py.
"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

POP = ('C:/Windows/Fonts/HGRPP1.TTC', 1)
TEXT_BOXES = [(98, 86, 368, 124), (128, 132, 340, 204)]   # "THE ISLE OF", "SUCIA"
DRAW_BOX = (75, 92, 400, 200)
TOP, BOTTOM = (86, 148, 58), (58, 114, 30)


def main(src, out):
    im = Image.open(src).convert('RGB')
    a = np.array(im)
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    mask = np.zeros(a.shape[:2], np.uint8)
    for x0, y0, x1, y1 in TEXT_BOXES:
        sub = a[y0:y1, x0:x1].astype(int)
        lum = sub.sum(axis=2) / 3
        green = (hsv[y0:y1, x0:x1, 0] > 30) & (hsv[y0:y1, x0:x1, 0] < 90) & (hsv[y0:y1, x0:x1, 1] > 60)
        mask[y0:y1, x0:x1] = ((lum < 150) | green) * 255
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))
    a = cv2.inpaint(a, mask, 6, cv2.INPAINT_TELEA)
    # bring back some parchment grain over the smooth inpainted area
    rng = np.random.default_rng(1)
    grain = rng.normal(0, 4, a.shape[:2])
    a = np.clip(a.astype(float) + (mask > 0)[..., None] * grain[..., None], 0, 255).astype(np.uint8)
    im = Image.fromarray(a)

    x0, y0, x1, y1 = DRAW_BOX
    text = 'スーシア島'
    for size in range(80, 20, -1):
        f = ImageFont.truetype(POP[0], size, index=POP[1])
        l, t, r, b = f.getbbox(text)
        if r - l <= x1 - x0 and b - t <= y1 - y0:
            break
    tm = Image.new('L', im.size, 0)
    px = x0 + (x1 - x0 - (r - l)) // 2 - l
    py = y0 + (y1 - y0 - (b - t)) // 2 - t
    ImageDraw.Draw(tm).text((px, py), text, font=f, fill=255)
    # vertical gradient fill
    grad = Image.new('RGB', im.size)
    gd = ImageDraw.Draw(grad)
    ty0, ty1 = py + t, py + b
    for y in range(im.size[1]):
        k = min(1, max(0, (y - ty0) / max(1, ty1 - ty0)))
        gd.line([(0, y), (im.size[0], y)], fill=tuple(int(TOP[i] + (BOTTOM[i] - TOP[i]) * k) for i in range(3)))
    shadow = tm.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: v * 0.35)
    im = Image.composite(Image.new('RGB', im.size, (40, 30, 20)), im, shadow)
    im = Image.composite(grad, im, tm)
    im.save(out, quality=95)
    print('wrote', out)


if __name__ == '__main__':
    main(*sys.argv[1:])
