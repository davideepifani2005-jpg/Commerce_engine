"""Malbuch-Pipeline: Seiten erzeugen, Innen-PDF und Cover (KDP-Format) bauen, Qualitaet pruefen."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader
from . import imagegen
from .guardrails import assert_clean

DPI = 300

def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()

def _text_page(c, w, h, lines, size=18):
    c.setFont("Helvetica", size)
    y = h * 0.6
    for ln in lines:
        c.drawCentredString(w / 2, y, ln)
        y -= size * 1.8
    c.showPage()

def build_interior(title, pages_imgs, out_pdf, trim_in, author="Eigene Edition", blank_backs=True):
    w, h = trim_in[0] * 72, trim_in[1] * 72
    margin = 0.5 * 72
    c = canvas.Canvas(str(out_pdf), pagesize=(w, h))
    _text_page(c, w, h, [title], 28)
    if blank_backs:
        c.showPage()
    _text_page(c, w, h, [f"(c) {author}", "Alle Rechte vorbehalten.", "Dieses Buch enthaelt KI-gestuetzt erstellte Illustrationen."], 11)
    if blank_backs:
        c.showPage()
    for img in pages_imgs:
        c.drawImage(ImageReader(img), margin, margin, w - 2 * margin, h - 2 * margin, preserveAspectRatio=True)
        c.showPage()
        if blank_backs:
            c.showPage()
    c.save()
    return len(PdfReader(str(out_pdf)).pages)

def build_cover(title, subtitle, total_pages, trim_in, kdp_cfg, out_png, out_pdf, theme="mandala"):
    spine = total_pages * kdp_cfg["spine_in_per_page"]
    bleed = 0.125
    wi = 2 * trim_in[0] + spine + 2 * bleed
    hi = trim_in[1] + 2 * bleed
    img = Image.new("RGB", (round(wi * DPI), round(hi * DPI)), (250, 244, 225))
    d = ImageDraw.Draw(img)
    fx = round((bleed + trim_in[0] + spine) * DPI)       # Start Vorderseite
    fw = round(trim_in[0] * DPI)
    d.rectangle([fx + 150, 250, fx + fw - 150, img.height - 250], outline=(40, 40, 40), width=14)
    def wrap(text, font, maxw):
        lines, cur = [], ""
        for word in text.split():
            t = (cur + " " + word).strip()
            if d.textlength(t, font=font) <= maxw or not cur:
                cur = t
            else:
                lines.append(cur); cur = word
        return lines + [cur]
    maxw = fw - 500
    tfont, sfont = _font(140), _font(70)
    y = img.height * 0.14
    for ln in wrap(title, tfont, maxw):
        d.text((fx + fw // 2, y), ln, fill=(30, 30, 30), font=tfont, anchor="mm"); y += 175
    y += 60
    for ln in wrap(subtitle, sfont, maxw):
        d.text((fx + fw // 2, y), ln, fill=(60, 60, 60), font=sfont, anchor="mm"); y += 95
    thumb = imagegen.procedural_page(theme, 7).resize((1000, 1294)).convert("RGB")
    ty = round(img.height - 250 - 150 - thumb.height)
    img.paste(thumb, (fx + fw // 2 - 500, ty))
    img.save(out_png, dpi=(DPI, DPI))
    c = canvas.Canvas(str(out_pdf), pagesize=(wi * 72, hi * 72))
    c.drawImage(ImageReader(img), 0, 0, wi * 72, hi * 72)
    c.save()
    return {"width_in": round(wi, 3), "height_in": round(hi, 3), "spine_in": round(spine, 3)}

def qa_check(pages_imgs, interior_pdf, pages_expected, min_pages=24):
    problems = []
    if pages_expected < min_pages:
        problems.append(f"Nur {pages_expected} Seiten, KDP verlangt mindestens {min_pages}.")
    n_pdf = len(PdfReader(str(interior_pdf)).pages)
    if n_pdf != pages_expected:
        problems.append(f"PDF hat {n_pdf} statt {pages_expected} Seiten.")
    for i, img in enumerate(pages_imgs, 1):
        if img.size != (imagegen.W, imagegen.H):
            problems.append(f"Bild {i}: falsche Groesse {img.size}.")
        hist = img.convert("L").point(lambda p: 255 if p < 128 else 0).histogram()
        dark = hist[255] / (img.size[0] * img.size[1]) * 100
        if dark < 0.3:
            problems.append(f"Bild {i}: fast leer ({dark:.2f}% Linien).")
        elif dark > 35:
            problems.append(f"Bild {i}: zu dunkel ({dark:.1f}% Linien).")
    return {"ok": not problems, "problems": problems, "pages": n_pdf}

def build_book(title, subtitle, theme, n_images, folder, cfg, seed_base=0):
    assert_clean(title, subtitle, theme)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    provider = cfg["image_provider"]
    imgs = [imagegen.get_page(provider, theme, seed_base + i, i) for i in range(n_images)]
    kdp = cfg["kdp"]
    interior = folder / "interior.pdf"
    total = build_interior(title, imgs, interior, kdp["trim_in"])
    cover_info = build_cover(title, subtitle, total, kdp["trim_in"], kdp, folder / "cover.png", folder / "cover.pdf", theme)
    qa = qa_check(imgs, interior, total)
    qa["cover"] = cover_info
    return total, qa
