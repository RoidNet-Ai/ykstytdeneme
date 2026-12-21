import json, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

cfg = json.load(open(sys.argv[1]))
S = cfg["scale"]                      # 1 for real size, use 0.5 for preview
BG = tuple(cfg["bg"]); INK = tuple(cfg["ink"]); ACC = tuple(cfg["accent"])
OUT = cfg["out"]; os.makedirs(OUT, exist_ok=True)

def font(path, size): return ImageFont.truetype(path, int(size*S))

def text_w(d, t, f):
    b = d.textbbox((0,0), t, font=f); return b[2]-b[0]

def wrap(d, t, f, maxw):
    words = t.split(); lines=[]; cur=""
    for w in words:
        c = (cur+" "+w).strip()
        if text_w(d, c, f) <= maxw or not cur: cur = c
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def phone(path, height):
    im = Image.open(path).convert("RGB")
    w = int(im.width * height / im.height)
    im = im.resize((w, int(height)), Image.LANCZOS)
    r = int(w*0.09)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0,0,im.width-1,im.height-1], radius=r, fill=255)
    out = Image.new("RGBA", im.size, (0,0,0,0)); out.paste(im, (0,0), mask)
    # hairline border so light screens read on light bg
    ImageDraw.Draw(out).rounded_rectangle([0,0,im.width-1,im.height-1], radius=r, outline=(0,0,0,28), width=max(2,int(3*S)))
    return out

def shadow(size, r):
    sh = Image.new("RGBA", size, (0,0,0,0))
    ImageDraw.Draw(sh).rounded_rectangle([0,0,size[0]-1,size[1]-1], radius=r, fill=(20,16,10,60))
    return sh.filter(ImageFilter.GaussianBlur(int(18*S)))

def place(canvas, im, xy):
    sh = shadow(im.size, int(im.width*0.09))
    canvas.alpha_composite(sh, (xy[0]+int(6*S), xy[1]+int(14*S)))
    canvas.alpha_composite(im, xy)

def header(c, L):
    W,H = int(3840*S), int(1646*S)
    canvas = Image.new("RGBA",(W,H), BG+(255,)); d = ImageDraw.Draw(canvas)
    rtl = L.get("rtl", False)
    pad = int(215*S)
    textcol = int(W*0.33)
    gap = int(44*S)
    f_t = font(L["title_font"], 190); f_s = font(L["sub_font"], 92)
    area_w = W - 2*pad - textcol - int(120*S)
    shots = list(reversed(L["shots"])) if L.get("rtl") else L["shots"]
    ims0 = [Image.open(p) for p in shots]
    ar = ims0[0].width/ims0[0].height
    ph = min(int(H*0.84), int((area_w - gap*2)/(len(ims0)*ar)))
    ims = [phone(p, ph) for p in shots]
    tw = sum(i.width for i in ims) + gap*(len(ims)-1)
    if rtl:
        sx = pad; tx = W-pad
    else:
        sx = W-pad-tw; tx = pad
    sy = int((H-ph)/2)
    for im in ims:
        place(canvas, im, (sx, sy)); sx += im.width + gap
    anchor = "ra" if rtl else "la"
    tlines = wrap(d, L["title"], f_t, textcol)
    slines = wrap(d, L["sub"], f_s, textcol)
    lh_t = int(190*0.74*S); lh_s = int(92*1.24*S)
    block = len(tlines)*lh_t + int(46*S) + len(slines)*lh_s
    y = int((H-block)/2)
    for ln in tlines:
        d.text((tx,y), ln, font=f_t, fill=INK, anchor=anchor); y += lh_t
    y += int(24*S)
    d.rounded_rectangle([tx-int(96*S) if rtl else tx, y+int(8*S), tx if rtl else tx+int(96*S), y+int(17*S)], radius=int(4*S), fill=ACC)
    y += int(22*S)+int(24*S)
    for ln in slines:
        d.text((tx,y), ln, font=f_s, fill=INK+(190,), anchor=anchor); y += lh_s
    canvas.convert("RGB").save(os.path.join(OUT, L["out_header"]), quality=95)

def search(c, L):
    W,H = int(3840*S), int(2560*S)
    canvas = Image.new("RGBA",(W,H), BG+(255,)); d = ImageDraw.Draw(canvas)
    rtl = L.get("rtl", False)
    pad = int(240*S)
    f_t = font(L["title_font"], 132); f_s = font(L["sub_font"], 70); f_l = font(L["sub_font"], 62)
    anchor = "ra" if rtl else "la"; tx = W-pad if rtl else pad
    y = int(150*S)
    for ln in wrap(d, L["title"], f_t, W-2*pad):
        d.text((tx,y), ln, font=f_t, fill=INK, anchor=anchor); y += int(165*S)
    y += int(10*S)
    for ln in wrap(d, L["sub"], f_s, W-2*pad):
        d.text((tx,y), ln, font=f_s, fill=INK+(190,), anchor=anchor); y += int(92*S)
    ph = int(H*0.62); gap = int(70*S)
    shots = list(reversed(L["shots"])) if rtl else L["shots"]
    labels = list(reversed(L.get("labels", []))) if rtl else L.get("labels", [])
    ims = [phone(p, ph) for p in shots]
    tw = sum(i.width for i in ims) + gap*(len(ims)-1)
    sx = int((W-tw)/2); sy = H - ph - int(210*S)
    for idx, im in enumerate(ims):
        place(canvas, im, (sx, sy))
        if idx < len(labels):
            lx = sx + im.width//2
            d.text((lx, sy+ph+int(74*S)), labels[idx], font=f_l, fill=INK+(230,), anchor="ma")
        sx += im.width + gap
    canvas.convert("RGB").save(os.path.join(OUT, L["out_search"]), quality=95)

for L in cfg["langs"]:
    header(cfg, L); search(cfg, L)
print("ok", OUT)
