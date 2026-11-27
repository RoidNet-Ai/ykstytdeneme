#!/usr/bin/env python3
"""Frame real app renders (from `flutter test --tags screenshots`) into Play-size store images."""
import os
from PIL import Image, ImageDraw, ImageFont

SRC = '/tmp/yks_shots'
OUT = 'store/screenshots'
FONT = 'test/fonts/InterVariable.ttf'
W, H = 1080, 1920
SHOTS = [
    ('01_home', 'Hazırlığını tek ekranda gör'),
    ('02_topics', 'Konu konu TYT soru çöz'),
    ('06_quiz_wrong_explained', 'Her soruda açıklamalı çözüm'),
    ('03_deneme', 'Mini denemeyle netini ölç'),
    ('08_results', 'Yanlışlarını hemen gör'),
    ('04_stats', 'İlerlemeni gün gün takip et'),
]


def font(size):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name('ExtraBold')
    except Exception:
        pass
    return f


os.makedirs(OUT, exist_ok=True)
for i, (name, head) in enumerate(SHOTS, 1):
    bg = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(18 + 14 * t), int(30 + 22 * t), int(78 + 50 * t)))
    d.text((70, 90), 'YKS TYT', font=font(40), fill=(245, 158, 11))
    f = font(76)
    words, lines, cur = head.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) > W - 140 and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    lines.append(cur)
    y = 160
    for ln in lines:
        d.text((70, y), ln, font=f, fill=(255, 255, 255)); y += 96
    shot = Image.open(f'{SRC}/{name}.png').convert('RGB')
    pw = 900
    ph = int(shot.height * pw / shot.width)
    shot = shot.resize((pw, ph), Image.LANCZOS)
    top = 400
    vis = H - top
    crop = shot.crop((0, 0, pw, min(ph, vis)))
    mask = Image.new('L', crop.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, crop.width, crop.height + 80), radius=60, fill=255)
    pad = 14
    ImageDraw.Draw(bg).rounded_rectangle(((W - pw) // 2 - pad, top - pad, (W + pw) // 2 + pad, H + 80), radius=70, fill=(10, 16, 36))
    bg.paste(crop, ((W - pw) // 2, top), mask)
    bg.save(f'{OUT}/play_{i:02d}.png')
print('ok')
