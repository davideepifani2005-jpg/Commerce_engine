"""Bildquellen. 'procedural' erzeugt einfache Linienmuster lokal (kostenlos, nur zum Testen
des Ablaufs). Echte KI-Illustrationen kommen ueber einen weiteren Provider (siehe unten)."""
import math, random
from PIL import Image, ImageDraw

W, H = 2550, 3300  # 8.5x11 Zoll bei 300 dpi
LINE = 9

def _petal(cx, cy, r0, r1, ang, width):
    a0, a1 = ang - width, ang + width
    pts = [(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang))]
    for t in range(0, 11):
        a = a0 + (a1 - a0) * t / 10
        rr = r0 + (r1 - r0) * math.sin(math.pi * t / 10) ** 0.6
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts

def _mandala(d, rnd):
    cx, cy = W // 2, H // 2
    rings = rnd.randint(5, 7)
    for i in range(rings):
        r0, r1 = 150 + i * 190, 150 + (i + 1) * 190
        n = rnd.choice([8, 10, 12, 16, 20])
        for k in range(n):
            ang = 2 * math.pi * k / n
            d.polygon(_petal(cx, cy, r0, r1, ang, math.pi / n * 0.9), outline="black", width=LINE)
        d.ellipse([cx - r1, cy - r1, cx + r1, cy + r1], outline="black", width=LINE)
    d.ellipse([cx - 90, cy - 90, cx + 90, cy + 90], outline="black", width=LINE)

def _flowers(d, rnd):
    for _ in range(rnd.randint(4, 6)):
        cx, cy = rnd.randint(500, W - 500), rnd.randint(700, H - 1100)
        r, n = rnd.randint(170, 280), rnd.choice([5, 6, 8])
        for k in range(n):
            ang = 2 * math.pi * k / n
            d.polygon(_petal(cx, cy, r * 0.35, r * 1.6, ang, math.pi / n * 0.8), outline="black", width=LINE)
        d.ellipse([cx - r * .35, cy - r * .35, cx + r * .35, cy + r * .35], outline="black", width=LINE)
        d.line([(cx, cy + r * 1.6), (cx + rnd.randint(-120, 120), H - 300)], fill="black", width=LINE)

def _geometric(d, rnd):
    cx, cy = W // 2, H // 2
    for i in range(rnd.randint(7, 10)):
        r = 1150 - i * 120
        n = rnd.choice([3, 4, 5, 6, 8])
        rot = rnd.random() * math.pi
        pts = [(cx + r * math.cos(rot + 2 * math.pi * k / n), cy + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]
        d.polygon(pts, outline="black", width=LINE)

THEMES = {"mandala": _mandala, "flowers": _flowers, "geometric": _geometric}

def procedural_page(theme, seed):
    fn = THEMES.get(theme)
    if fn is None:
        raise ValueError(f"Unbekanntes Thema '{theme}'. Verfuegbar: {', '.join(THEMES)}")
    img = Image.new("L", (W, H), 255)
    fn(ImageDraw.Draw(img), random.Random(seed))
    return img

def get_page(provider, theme, seed):
    if provider == "procedural":
        return procedural_page(theme, seed)
    raise NotImplementedError(
        f"Bild-Provider '{provider}' ist noch nicht angebunden. Er braucht einen API-Schluessel "
        "und muss einmal gegen die echte Schnittstelle getestet werden.")
