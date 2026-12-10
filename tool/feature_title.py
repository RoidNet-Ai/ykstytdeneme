#!/usr/bin/env python3
"""Redraw the feature graphic's title block in each language.

The banner design is the one already committed under fastlane/: a vertical
gradient, the app icon, a title, a subtitle and two phone mockups on one side.
Only the name changes per locale, so this tool measures the committed banner
(gradient, ink boxes, font sizes), repaints the old text with that gradient and
draws the locale's own name and subtitle in the same fonts, sizes and anchors.

  python3 tool/feature_title.py --selftest   # redraw what is there; expect a no-op
  python3 tool/feature_title.py --write      # write the locale names in
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FONTS = os.path.join(REPO, 'assets', 'fonts')
LAT_B = os.path.join(FONTS, 'ptsans', 'PTSans-Bold.ttf')
LAT_R = os.path.join(FONTS, 'ptsans', 'PTSans-Regular.ttf')
AR_B = os.path.join(FONTS, 'almarai', 'Almarai-ExtraBold.ttf')
AR_R = os.path.join(FONTS, 'almarai', 'Almarai-Regular.ttf')

# what each locale should say
TEXT = {
    'tr-TR': ('YKS TYT Deneme', 'Açıklamalı sorular ve süreli denemeler'),
    'en-US': ('YKS TYT Quiz & Mock Exams', 'Explained questions and timed mock exams'),
    'ar': ('اختبارات YKS TYT', 'أسئلة بالشرح واختبارات تجريبية موقوتة'),
}
# what the committed banners say today; the selftest redraws exactly this
CURRENT = {
    'tr-TR': ('YKS TYT Deneme', 'Açıklamalı sorular ve süreli denemeler'),
    'en-US': ('YKS TYT Deneme', 'Explained questions and timed mock exams'),
    'ar': ('YKS TYT Deneme', 'أسئلة بالشرح واختبارات تجريبية مؤقتة'),
}
CLEAN_X = {'tr-TR': (2, 40), 'en-US': (2, 40), 'ar': (995, 1022)}
TEXT_HALF = {'tr-TR': (0, 520), 'en-US': (0, 520), 'ar': (530, 1024)}
LINE = 46        # line advance measured off the committed banners
SUB_GAP = 24     # gap between the last title line and the first subtitle line
FG = (255, 255, 255)
FG2 = (222, 230, 255)


def path(loc):
    return os.path.join(REPO, 'fastlane', 'metadata', 'android', loc, 'images',
                        'featureGraphic.png')


def gradient_model(a, loc):
    x0, x1 = CLEAN_X[loc]
    ys = np.arange(a.shape[0])
    cols = a[:, x0:x1].mean(axis=1)
    A = np.c_[np.ones_like(ys), ys]
    return np.linalg.lstsq(A, cols, rcond=None)[0]


def gradient(coef, shape):
    ys = np.arange(shape[0])
    rows = coef[0][None, :] + coef[1][None, :] * ys[:, None]
    return np.broadcast_to(rows[:, None, :], (shape[0], shape[1], 3)).copy()


def ink_mask(a, grad, loc):
    x0, x1 = TEXT_HALF[loc]
    dev = np.abs(a - grad).max(axis=2)
    ink = dev > 12
    ink[:, :x0] = False
    ink[:, x1:] = False
    return ink


def bands_of(ink, min_rows=4):
    rows = ink.sum(axis=1)
    bands, start = [], None
    for y in range(ink.shape[0]):
        if rows[y] > 2:
            if start is None:
                start = y
        elif start is not None:
            if y - start > min_rows:
                bands.append((start, y - 1))
            start = None
    if start is not None:
        bands.append((start, ink.shape[0] - 1))
    out = []
    for (y0, y1) in bands:
        xs = np.nonzero(ink[y0:y1 + 1].any(axis=0))[0]
        out.append((y0, y1, int(xs.min()), int(xs.max())))
    return out


def probe(text, font_path, size):
    """Ink size, and how far the ink sits from the draw point."""
    f = ImageFont.truetype(font_path, size)
    box = ImageDraw.Draw(Image.new('L', (8, 8))).textbbox((0, 0), text, font=f)
    return (box[2] - box[0], box[3] - box[1], box[0], box[1])


def fit_size(text, font_path, target_w):
    best = None
    for size in range(12, 90):
        w = probe(text, font_path, size)[0]
        d = abs(w - target_w)
        if best is None or d < best[0]:
            best = (d, size)
    return best[1]


def wrap_balanced(text, font_path, size, max_w):
    """Two lines of similar weight rather than one word left on its own."""
    if probe(text, font_path, size)[0] <= max_w:
        return [text]
    words = text.split()
    best = None
    for i in range(1, len(words)):
        a, b = ' '.join(words[:i]), ' '.join(words[i:])
        wa, wb = probe(a, font_path, size)[0], probe(b, font_path, size)[0]
        if wa > max_w or wb > max_w:
            continue
        d = abs(wa - wb)
        # a second line that opens with a conjunction reads as a leftover
        if words[i].lower() in ('and', 'or', 've', 'و'):
            d += 400
        if words[i - 1].lower() in ('and', 'or', 've', 'و'):
            d += 400
        if best is None or d < best[0]:
            best = (d, [a, b])
    if best:
        return best[1]
    return wrap(text, font_path, size, max_w)


def wrap(text, font_path, size, max_w):
    lines, cur = [], ''
    for w in text.split():
        trial = (cur + ' ' + w).strip()
        if cur and probe(trial, font_path, size)[0] > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


GEO_SIZES = {}


def fit_global_sizes():
    """One title size and one subtitle size, read off the Turkish banner.

    The generator used a single size per role; the Turkish banner has a
    one-line title and a one-line subtitle, so both widths are unambiguous there
    and the same sizes carry to the other languages.
    """
    loc = 'tr-TR'
    a = np.asarray(Image.open(path(loc)).convert('RGB'), dtype=np.float64)
    grad = gradient(gradient_model(a, loc), a.shape[:2])
    icon, title, *subs = bands_of(ink_mask(a, grad, loc))
    GEO_SIZES['sub'] = fit_size(CURRENT[loc][1], LAT_R, subs[0][3] - subs[0][2] + 1)
    return GEO_SIZES


def measure(loc):
    a = np.asarray(Image.open(path(loc)).convert('RGB'), dtype=np.float64)
    coef = gradient_model(a, loc)
    grad = gradient(coef, a.shape[:2])
    ink = ink_mask(a, grad, loc)
    bands = bands_of(ink)
    rtl = loc == 'ar'
    bold, reg = (AR_B, AR_R) if rtl else (LAT_B, LAT_R)
    icon, title = bands[0], bands[1]
    subs = bands[2:]
    # the icon is part of the design and is not redrawn: keep it out of the mask
    iy0, iy1, ix0, ix1 = icon
    ink[max(iy0 - 3, 0):iy1 + 4, max(ix0 - 3, 0):ix1 + 4] = False
    title_size = fit_size(CURRENT[loc][0], bold, title[3] - title[2] + 1)
    widest = max(b[3] - b[2] + 1 for b in subs)
    sub_size = GEO_SIZES['sub']
    return dict(
        grad=grad, ink=ink, rtl=rtl,
        title_size=title_size, sub_size=sub_size,
        title_ink_top=title[0], sub_ink_top=subs[0][0],
        left=title[2], right=title[3],
        max_w=max(widest, title[3] - title[2] + 1) + 6,
        icon=icon, title=title, subs=subs,
    )


def draw_block(base, geo, loc, title, subtitle):
    out = base.copy()
    arr = np.asarray(out).astype(np.float64)
    mask = geo['ink'].copy()
    for _ in range(2):                      # dilate so the old antialiasing goes
        m = mask.copy()
        m[1:, :] |= mask[:-1, :]
        m[:-1, :] |= mask[1:, :]
        m[:, 1:] |= mask[:, :-1]
        m[:, :-1] |= mask[:, 1:]
        mask = m
    arr[mask] = geo['grad'][mask]
    out = Image.fromarray(np.clip(np.rint(arr), 0, 255).astype(np.uint8))

    rtl = geo['rtl']
    bold, reg = (AR_B, AR_R) if rtl else (LAT_B, LAT_R)
    d = ImageDraw.Draw(out)
    anchor = 'ra' if rtl else 'la'
    x = geo['right'] if rtl else geo['left']

    # the original drew every line from one anchor and let each line's own
    # bearing place its ink, so do the same rather than pinning each line
    title_lines = wrap(title, bold, geo['title_size'], geo['max_w'])
    _, _, dx, dy = probe(CURRENT[loc][0], bold, geo['title_size'])
    ax = x - dx
    y = geo['title_ink_top'] - dy
    for line in title_lines:
        d.text((ax, y), line, font=ImageFont.truetype(bold, geo['title_size']),
               fill=FG, anchor=anchor)
        y += LINE

    # the design keeps the subtitle on one line; if the locale's wording runs a
    # little long, take it down a size or two rather than break the line
    sub_size = geo['sub_size']
    if probe(subtitle, reg, sub_size)[0] > geo['max_w']:
        for size in range(sub_size - 1, int(sub_size * 0.85), -1):
            if probe(subtitle, reg, size)[0] <= geo['max_w']:
                sub_size = size
                break
    sub_lines = wrap_balanced(subtitle, reg, sub_size, geo['max_w'])
    _, _, _, sdy = probe(sub_lines[0], reg, sub_size)
    # the committed banners all have a one-line title, so a title that now takes
    # more than one line pushes the subtitle down by exactly those extra lines
    y = geo['sub_ink_top'] - sdy + LINE * (len(title_lines) - 1)
    for line in sub_lines:
        d.text((ax, y), line, font=ImageFont.truetype(reg, sub_size),
               fill=FG2, anchor=anchor)
        y += LINE
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--write', action='store_true')
    args = ap.parse_args(argv)
    print('sizes', fit_global_sizes())
    geos = {}
    for loc in ('tr-TR', 'en-US', 'ar'):
        geo = measure(loc)
        geos[loc] = geo
        print('%s title_size=%d sub_size=%d title_ink_top=%d sub_ink_top=%d left=%d right=%d max_w=%d bands=%s' % (
            loc, geo['title_size'], geo['sub_size'], geo['title_ink_top'],
            geo['sub_ink_top'], geo['left'], geo['right'], geo['max_w'],
            [geo['title']] + geo['subs']))
    if args.selftest:
        for loc in ('tr-TR', 'en-US', 'ar'):
            base = Image.open(path(loc)).convert('RGB')
            got = draw_block(base, geos[loc], loc, *CURRENT[loc])
            d = np.abs(np.asarray(got, dtype=np.float64) -
                       np.asarray(base, dtype=np.float64)).max(axis=2)
            print('%-6s selftest mean %.3f  >24 %.3f%%' % (loc, d.mean(), 100.0 * (d > 24).mean()))
            got.save('/tmp/selftest_%s.png' % loc)
        return 0
    if args.write:
        for loc in ('tr-TR', 'en-US', 'ar'):
            base = Image.open(path(loc)).convert('RGB')
            out = draw_block(base, geos[loc], loc, *TEXT[loc])
            out.save(path(loc))
            out.save('/tmp/new_%s.png' % loc)
            print('wrote', path(loc))
    return 0


if __name__ == '__main__':
    sys.exit(main())
