#!/usr/bin/env python3
"""Frame real app renders (from `flutter test --tags screenshots`) into Play-size store images."""
import os
from PIL import Image, ImageDraw, ImageFont

SRC = '/tmp/yks_shots'
OUT = 'store/screenshots'
FONT = 'test/fonts/InterVariable.ttf'
SHOTS = [
    ('01_home', 'Hazırlığını tek ekranda gör'),
    ('02_topics', 'Konu konu TYT soru çöz'),
    ('06_quiz_wrong_explained', 'Her soruda açıklamalı çözüm'),
    ('03_deneme', 'Mini denemeyle netini ölç'),
    ('08_results', 'Yanlışlarını hemen gör'),
    ('09_plan', 'Her gün otomatik çalışma planı'),
    ('04_stats', 'Derse göre netini izle'),
]


def font(size):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name('ExtraBold')
    except Exception:
        pass
    return f


os.makedirs(OUT, exist_ok=True)


def frame(W, H, prefix):
    k = W / 1080
    for i, (name, head) in enumerate(SHOTS, 1):
        bg = Image.new('RGB', (W, H))
        d = ImageDraw.Draw(bg)
        for y in range(H):
            t = y / H
            d.line([(0, y), (W, y)], fill=(int(18 + 14 * t), int(30 + 22 * t), int(78 + 50 * t)))
        d.text((int(70 * k), int(90 * k)), 'YKS TYT', font=font(int(40 * k)), fill=(245, 158, 11))
        f = font(int(76 * k))
        words, lines, cur = head.split(), [], ''
        for w in words:
            t = (cur + ' ' + w).strip()
            if d.textlength(t, font=f) > W - int(140 * k) and cur:
                lines.append(cur); cur = w
            else:
                cur = t
        lines.append(cur)
        y = int(160 * k)
        for ln in lines:
            d.text((int(70 * k), y), ln, font=f, fill=(255, 255, 255)); y += int(96 * k)
        shot = Image.open(f'{SRC}/{name}.png').convert('RGB')
        pw = int(900 * k)
        ph = int(shot.height * pw / shot.width)
        shot = shot.resize((pw, ph), Image.LANCZOS)
        top = int(400 * k)
        vis = H - top
        crop = shot.crop((0, 0, pw, min(ph, vis)))
        mask = Image.new('L', crop.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, crop.width, crop.height + 80), radius=int(60 * k), fill=255)
        pad = int(14 * k)
        ImageDraw.Draw(bg).rounded_rectangle(((W - pw) // 2 - pad, top - pad, (W + pw) // 2 + pad, H + 80), radius=int(70 * k), fill=(10, 16, 36))
        bg.paste(crop, ((W - pw) // 2, top), mask)
        bg.save(f'{OUT}/{prefix}_{i:02d}.png')


frame(1080, 1920, 'play')
frame(1290, 2796, 'ios_6_9')


def feature_graphic():
    W, H = 1024, 500
    bg = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(bg)
    for x in range(W):
        t = x / W
        d.line([(x, 0), (x, H)], fill=(int(18 + 20 * t), int(30 + 30 * t), int(78 + 60 * t)))
    d.text((60, 70), 'YKS TYT', font=font(44), fill=(245, 158, 11))
    d.text((60, 130), 'TYT Deneme', font=font(84), fill=(255, 255, 255))
    d.text((60, 235), 've Soru Bankası', font=font(56), fill=(255, 255, 255))
    d.text((60, 330), 'Türkçe • Sosyal • Matematik • Fen', font=font(30), fill=(203, 213, 255))
    d.text((60, 380), 'Açıklamalı çözüm, deneme, net', font=font(30), fill=(203, 213, 255))
    shot = Image.open(f'{SRC}/01_home.png').convert('RGB')
    pw = 330
    ph = int(shot.height * pw / shot.width)
    shot = shot.resize((pw, ph), Image.LANCZOS)
    ch = 400  # ends right after the Türkçe card, inside the canvas
    crop = shot.crop((0, 0, pw, ch))
    m = Image.new('L', crop.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, pw, ch), radius=36, fill=255)
    x0, y0 = 650, 50
    ImageDraw.Draw(bg).rounded_rectangle((x0 - 8, y0 - 8, x0 + pw + 8, y0 + ch + 8), radius=42, fill=(10, 16, 36))
    bg.paste(crop, (x0, y0), m)
    bg.save(f'{OUT}/feature_graphic_1024x500.png')


feature_graphic()
print('ok')
