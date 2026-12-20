"""Post Saispress (photo): photo kamla 4:5, dégradé mdlam l t7t, titre kbir byed l t7t (l imin),
label 7mer «عاجل» fo9 titre (ila 3ajel), w logo l fo9 3la l imin. B7al posts d l akhbar (breaking news).

Tajriba: python post.py in.jpg out.jpg "العنوان" [عاجل|دولي]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from montage import (ASSETS, FONT_PILL, FONT_TITLE, GOLD, RED, WHITE, _font, _fit_title, _width,
                     clean_title, urgent_cat)

PW, PH = 1080, 1350          # 4:5 (Instagram feed)
MARGIN = 64                  # jnab
BOTTOM = 92                  # ta7t l ktaba
FOCUS_Y = 0.3                # crop: n7aydo ktar men ta7t (l wjouh ghaliban l fo9)
SHADE = (6, 10, 24)          # lon d dégradé (k7el mnavy)
SHADE_TOP = 0.42             # dégradé kaybda men hna (a9sa, nisba men l 3lou)
LINE_H = 1.12
LABEL_GAP = 26               # bin label w titre


def _cover(src: Image.Image) -> Image.Image:
    """Photo kat3mer 1080x1350 (crop f l wost, chwiya l fo9 f l 3lou)."""
    im = ImageOps.exif_transpose(src).convert("RGB")
    k = max(PW / im.width, PH / im.height)
    w, h = round(im.width * k), round(im.height * k)
    im = im.resize((w, h), Image.LANCZOS)
    x, y = (w - PW) // 2, round((h - PH) * FOCUS_Y)
    return im.crop((x, y, x + PW, y + PH))


def _shade(y0: int, y1: int, a0: int, a1: int, curve: float) -> Image.Image:
    lay = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    n = max(1, y1 - y0 - 1)
    col = Image.new("L", (1, y1 - y0))
    col.putdata([round(a0 + (a1 - a0) * (i / n) ** curve) for i in range(y1 - y0)])
    lay.paste(Image.new("RGBA", (PW, y1 - y0), (*SHADE, 255)), (0, y0), col.resize((PW, y1 - y0)))
    return lay


def _fit(text: str):
    maxw = PW - 2 * MARGIN
    return _fit_title(text, FONT_TITLE, maxw, [(2, 96, 80), (3, 96, 66), (4, 66, 54)])


def make_post(photo: Path, dst: Path, title: str, category: str | None = None) -> Path:
    im = _cover(Image.open(photo)).convert("RGBA")
    title = clean_title(title)
    fnt, lines = _fit(title)
    lh = round(fnt.size * LINE_H)
    right = PW - MARGIN

    # label: «عاجل» 7mer, wla #rkn dahbi (ikhtiyari)
    urgent = urgent_cat(category)
    cat = (category or "").strip().strip("#").strip("!")
    lab_h = 0
    if urgent or cat:
        lf = _font(FONT_PILL if not urgent else FONT_TITLE, 40)
        lab = "عاجل" if urgent else f"#{cat}"
        tw = _width(lab, lf)
        lab_h = 64
    text_h = lh * len(lines)
    y_text = PH - BOTTOM - text_h
    y_lab = y_text - LABEL_GAP - lab_h

    # dégradé: l t7t mdlam (ktar 3la titre twil), w chwiya l fo9 l logo
    top = min(round(PH * SHADE_TOP), y_lab - 340)
    im.alpha_composite(_shade(top, y_lab, 0, 175, 1.3))
    im.alpha_composite(_shade(y_lab, PH, 175, 250, 0.8))
    im.alpha_composite(_shade(0, 240, 120, 0, 1.0))

    # titre (shadow r9i9 bach yban 3la ay fond)
    txt = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    for i, ln in enumerate(lines):
        d.text((right, y_text + i * lh), ln, font=fnt, fill=WHITE, anchor="ra", direction="rtl")
    sh = Image.new("RGBA", (PW, PH), (*SHADE, 0))
    sh.putalpha(txt.getchannel("A").point(lambda a: a * 0.55).filter(ImageFilter.GaussianBlur(8)))
    im.alpha_composite(sh, (0, 3))
    im.alpha_composite(txt)

    d = ImageDraw.Draw(im)
    if lab_h:
        pad = 26
        x1, x0 = right, right - tw - 2 * pad
        if urgent:
            d.rectangle((x0, y_lab, x1, y_lab + lab_h), fill=(*RED, 255))
            fill = WHITE
        else:
            d.rectangle((x1 - 8, y_lab, x1, y_lab + lab_h), fill=(*GOLD, 255))
            x1 -= 8
            fill = GOLD
        d.text((x1 - pad, y_lab + lab_h / 2 + 3), lab, font=lf, fill=fill, anchor="rm", direction="rtl")

    # logo l fo9 l imin
    lg = Image.open(ASSETS / "logo.png").convert("RGBA")
    lw = 150
    lg = lg.resize((lw, round(lg.height * lw / lg.width)), Image.LANCZOS)
    im.alpha_composite(lg, (PW - MARGIN - lw, 52))

    dst = Path(dst)
    im.convert("RGB").save(dst, "JPEG", quality=95, subsampling=0)
    return dst


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 3:
        sys.exit(__doc__)
    make_post(Path(a[0]), Path(a[1]), a[2], a[3] if len(a) > 3 else None)
