"""Redraw the English text in the Geneforge 1 - Mutagen UI images in Japanese.

usage:
    python -I make_images.py [ORIGINAL_DIR OUTPUT_DIR [PREVIEW_DIR]] [NAME ...]

With no directories the defaults are used:
    ORIGINAL_DIR = ../../Geneforge Mutagen Files/Graphics Core   (read only)
    OUTPUT_DIR   = ../img_out
    PREVIEW_DIR  = ../img_preview   (original | Japanese comparison sheets)
NAME: G158.png ... (default: every image in spec_gf.SPEC).

Each image keeps its size and mode (RGBA); only the areas listed in SPEC are erased and
redrawn, so clickable areas and transparency stay where they were.

Spec format (spec_gf.py):
    SPEC[name] = {'erase': [op, ...], 'texts': [text, ...], 'preview_bg': (r, g, b)}
    erase ops:  ('clear', box)                       -> fully transparent
                ('inpaint', box, kind, thr[, grow])  -> repaint RGB from the surroundings;
                    kind: 'light' (grey > thr), 'dark' (grey < thr), 'green', 'all'
                ('grain', box, patch_box, strength) -> add the fine texture of a clean patch
    text:       dict(box, lines, font, size, style, align='center', lead=..., min=...)
    box = (x0, y0, x1, y1), x1/y1 exclusive.  style = key of spec_gf.STYLES.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from spec_gf import SPEC, STYLES  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEF_SRC = os.path.join(HERE, '..', '..', 'Geneforge Mutagen Files', 'Graphics Core')
DEF_OUT = os.path.join(HERE, '..', 'img_out')
DEF_PREVIEW = os.path.join(HERE, '..', 'img_preview')


# ---------------------------------------------------------------- text placement

def load_font(font, size):
    path, index = font if isinstance(font, tuple) else (font, 0)
    return ImageFont.truetype(path, size, index=index)


def fit_font(t):
    """Largest size <= t['size'] at which every line fits the box."""
    x0, y0, x1, y1 = t['box']
    w, h = x1 - x0, y1 - y0
    lines = t['lines']
    lo = t.get('min', 8)
    for size in range(t['size'], lo - 1, -1):
        f = load_font(t['font'], size)
        lh = size + t.get('lead', max(1, size // 8))
        widths = [f.getlength(s) for s in lines]
        if max(widths) <= w and lh * (len(lines) - 1) + size <= h:
            return f, size, lh
    print('  !! text does not fit at min size:', lines)
    f = load_font(t['font'], lo)
    return f, lo, lo + t.get('lead', 1)


def text_mask(img_size, t):
    """Alpha mask (L) of the text lines placed in the box."""
    f, size, lh = fit_font(t)
    x0, y0, x1, y1 = t['box']
    mask = Image.new('L', img_size, 0)
    d = ImageDraw.Draw(mask)
    # vertical metrics from a full-height reference glyph, so every line shares a baseline grid
    rt, rb = f.getbbox('漢', anchor='ls')[1], f.getbbox('漢', anchor='ls')[3]
    gh = rb - rt
    total = lh * (len(t['lines']) - 1) + gh
    y = y0 + (y1 - y0 - total) / 2 - rt + t.get('dy', 0)
    align = t.get('align', 'center')
    for s in t['lines']:
        tw = f.getlength(s)
        if align == 'center':
            x = x0 + (x1 - x0 - tw) / 2
        elif align == 'right':
            x = x1 - tw
        else:
            x = x0
        d.text((round(x + t.get('dx', 0)), round(y)), s, font=f, fill=255, anchor='ls')
        y += lh
    if t.get('bold'):
        mask = ImageChops.lighter(mask, ImageChops.offset(mask, 1, 0))
    return mask, size


# ---------------------------------------------------------------- styles

def solid(size, colour, mask, alpha=1.0):
    if alpha != 1.0:
        mask = mask.point(lambda v: int(v * alpha))
    layer = Image.new('RGBA', size, tuple(colour) + (255,))
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    out.paste(layer, (0, 0), mask)
    return out


def gradient(size, mask, top, bottom):
    bb = mask.getbbox() or (0, 0, size[0], size[1])
    y0, y1 = bb[1], bb[3]
    col = np.zeros((size[1], 3), np.float32)
    for y in range(size[1]):
        k = min(1.0, max(0.0, (y - y0) / max(1, y1 - y0 - 1)))
        col[y] = [top[i] + (bottom[i] - top[i]) * k for i in range(3)]
    rgb = np.repeat(col[:, None, :], size[0], axis=1).astype(np.uint8)
    layer = Image.fromarray(rgb, 'RGB').convert('RGBA')
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    out.paste(layer, (0, 0), mask)
    return out


def shifted(mask, dx, dy):
    """Mask moved by (dx, dy) without wrap-around."""
    out = Image.new('L', mask.size, 0)
    out.paste(mask, (dx, dy))
    return out


def apply_style(img, mask, st):
    size = img.size
    if 'glow' in st:              # soft halo / drop shadow under everything
        g = st['glow']
        gm = mask
        if g.get('grow', 1) > 1:
            gm = gm.filter(ImageFilter.MaxFilter(g['grow']))
        if g.get('blur'):
            gm = gm.filter(ImageFilter.GaussianBlur(g['blur']))
        dx, dy = g.get('offset', (0, 0))
        img.alpha_composite(solid(size, g['colour'], shifted(gm, dx, dy), g.get('alpha', 1.0)))
    if 'shadow' in st:            # hard-ish offset shadow (white labels)
        s = st['shadow']
        sm = Image.new('L', size, 0)
        for dx, dy in s['offsets']:
            sm = ImageChops.lighter(sm, shifted(mask, dx, dy))
        if s.get('blur'):
            sm = sm.filter(ImageFilter.GaussianBlur(s['blur']))
        img.alpha_composite(solid(size, s['colour'], sm, s.get('alpha', 1.0)))
    if 'edge' in st:              # outline
        e = st['edge']
        em = mask.filter(ImageFilter.MaxFilter(e.get('width', 3)))
        img.alpha_composite(solid(size, e['colour'], em, e.get('alpha', 1.0)))
    if 'fill_top' in st:
        img.alpha_composite(gradient(size, mask, st['fill_top'], st['fill_bottom']))
    else:
        img.alpha_composite(solid(size, st['fill'], mask))
    if 'lo' in st:                # shade on the lower-right edges of the strokes
        lo = st['lo']
        lm = Image.new('L', size, 0)
        for d in range(1, lo.get('width', 1) + 1):
            part = ImageChops.subtract(mask, shifted(mask, -d, -d))
            if d > 1:
                part = part.point(lambda v: v // 2)
            lm = ImageChops.lighter(lm, part)
        img.alpha_composite(solid(size, lo['colour'], lm, lo.get('alpha', 1.0)))
    if 'hi' in st:                # highlight on the upper-left edges
        hi = st['hi']
        hm = ImageChops.subtract(mask, shifted(mask, 1, 1))
        img.alpha_composite(solid(size, hi['colour'], hm, hi.get('alpha', 1.0)))


# ---------------------------------------------------------------- erasing

def erase(img, ops):
    arr = np.array(img)
    for op in ops:
        kind = op[0]
        x0, y0, x1, y1 = op[1]
        if kind == 'clear':
            arr[y0:y1, x0:x1] = 0
        elif kind == 'inpaint':
            how, thr = op[2], op[3]
            grow = op[4] if len(op) > 4 else 1
            rgb = np.ascontiguousarray(arr[:, :, :3])
            sub = rgb[y0:y1, x0:x1].astype(int)
            grey = sub.mean(axis=2)
            if how == 'light':
                hit = grey > thr
            elif how == 'dark':
                hit = grey < thr
            elif how == 'green':
                hit = (sub[:, :, 1] > sub[:, :, 0] + thr) & (sub[:, :, 1] > sub[:, :, 2] + thr)
            else:
                hit = np.ones(grey.shape, bool)
            m = np.zeros(rgb.shape[:2], np.uint8)
            m[y0:y1, x0:x1] = hit.astype(np.uint8) * 255
            if grow:
                m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=grow)
            m[:y0] = 0
            m[y1:] = 0
            m[:, :x0] = 0
            m[:, x1:] = 0
            bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
            bgr = cv2.inpaint(bgr, m, 4, cv2.INPAINT_TELEA)
            arr[:, :, :3] = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        elif kind == 'grain':
            # put back the fine grain of a clean patch (its high-pass part, mirrored tiles)
            # over an area an inpaint left too smooth
            px0, py0, px1, py1 = op[2]
            patch = arr[py0:py1, px0:px1, :3].astype(np.float32)
            hp = patch - cv2.GaussianBlur(patch, (0, 0), 2.0)
            tile = np.concatenate([hp, hp[:, ::-1]], axis=1)
            tile = np.concatenate([tile, tile[::-1]], axis=0)
            reps = ((y1 - y0) // tile.shape[0] + 1, (x1 - x0) // tile.shape[1] + 1, 1)
            noise = np.tile(tile, reps)[:y1 - y0, :x1 - x0]
            sub = arr[y0:y1, x0:x1, :3].astype(np.float32) + noise * op[3]
            arr[y0:y1, x0:x1, :3] = np.clip(sub, 0, 255).astype(np.uint8)
        else:
            raise ValueError(kind)
    return Image.fromarray(arr, 'RGBA')


# ---------------------------------------------------------------- main

def render(name, src_dir):
    spec = SPEC[name]
    src = Image.open(os.path.join(src_dir, name))
    img = erase(src.convert('RGBA'), spec.get('erase', []))
    for t in spec['texts']:
        mask, size = text_mask(img.size, t)
        apply_style(img, mask, STYLES[t['style']])
        print('   %-28s %2dpx' % ('/'.join(t['lines']), size))
    # ('restore', box, thr, grow): put back original pixels darker than thr (plus a grow-pixel
    # border) inside box, e.g. a black-outlined arrow that crosses a redrawn label
    if spec.get('restore'):
        orig = np.array(src.convert('RGBA'))
        arr = np.array(img)
        for op in spec['restore']:
            if op[0] == 'poly':   # ('poly', [(x, y), ...]): original pixels inside the polygon
                m = np.zeros(arr.shape[:2], np.uint8)
                cv2.fillPoly(m, [np.array(op[1], np.int32)], 1)
                arr[m > 0] = orig[m > 0]
                continue
            _, (x0, y0, x1, y1), thr, grow = op
            m = np.zeros(arr.shape[:2], np.uint8)
            m[y0:y1, x0:x1] = (orig[y0:y1, x0:x1, :3].mean(axis=2) < thr).astype(np.uint8)
            # keep only big connected parts (the arrow), not the dark edges of the old letters
            n, lab, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
            keep = [i for i in range(1, n) if stats[i, cv2.CC_STAT_HEIGHT] >= 20]
            m = np.isin(lab, keep).astype(np.uint8)
            if grow:
                m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=grow)
            m[:y0] = 0
            m[y1:] = 0
            m[:, :x0] = 0
            m[:, x1:] = 0
            arr[m > 0] = orig[m > 0]
        img = Image.fromarray(arr, 'RGBA')
    if src.mode != 'RGBA':
        img = img.convert(src.mode)
    return src, img


def preview(src, out, bg, scale):
    """Original (left) and Japanese (right) on a solid background, scaled with NEAREST."""
    w, h = src.size
    sheet = Image.new('RGBA', (w * 2 + 12, h), (40, 40, 40, 255))
    for i, im in enumerate((src.convert('RGBA'), out.convert('RGBA'))):
        b = Image.new('RGBA', (w, h), tuple(bg) + (255,))
        b.alpha_composite(im)
        sheet.paste(b, (i * (w + 12), 0))
    if scale != 1:
        sheet = sheet.resize((sheet.width * scale, sheet.height * scale), Image.NEAREST)
    return sheet.convert('RGB')


def main(argv):
    is_name = re.compile(r'^G\d+(\.png)?$', re.I).match
    dirs = [a for a in argv if not is_name(a)]
    names = [a if a.lower().endswith('.png') else a + '.png' for a in argv if is_name(a)]
    src_dir = dirs[0] if len(dirs) > 0 else DEF_SRC
    out_dir = dirs[1] if len(dirs) > 1 else DEF_OUT
    pv_dir = dirs[2] if len(dirs) > 2 else DEF_PREVIEW
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(pv_dir, exist_ok=True)
    for name in names or list(SPEC):
        print(name)
        src, out = render(name, src_dir)
        assert out.size == src.size and out.mode == src.mode
        out.save(os.path.join(out_dir, name))
        spec = SPEC[name]
        preview(src, out, spec.get('preview_bg', (255, 0, 255)), spec.get('preview_scale', 2)).save(
            os.path.join(pv_dir, name.rsplit('.', 1)[0] + '_cmp.png'))
    return 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main(sys.argv[1:]))
