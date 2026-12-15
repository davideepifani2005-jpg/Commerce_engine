"""Bildquellen. 'procedural' erzeugt einfache Linienmuster lokal (kostenlos, nur zum Testen
des Ablaufs). Echte KI-Illustrationen kommen ueber einen weiteren Provider (siehe unten)."""
import base64, io, json, math, os, random
import urllib.error, urllib.request
from PIL import Image, ImageDraw, ImageOps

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

# ---------- Cloudflare Workers AI (FLUX.1 schnell) ----------
CF_MODEL = "@cf/black-forest-labs/flux-1-schnell"
MAX_CALLS_PER_RUN = 120
_calls = 0

SUBJECTS = {
    "mandala": ["round mandala with layered petals", "round mandala with leaves and dots", "round mandala with stars",
                "round mandala with waves", "round mandala with lotus petals", "round mandala with feathers",
                "round mandala with geometric diamonds", "round mandala with vines", "round mandala with suns",
                "round mandala with hearts and swirls", "round mandala with seashells", "round mandala with butterflies"],
    "flowers": ["a sunflower", "a bouquet of tulips", "a single rose", "a daisy", "a lotus flower", "poppies",
                "a lavender sprig", "a hibiscus", "a peony", "wildflowers in a vase", "a bluebell bunch", "a magnolia branch"],
    "waldtiere": ["a fox", "an owl on a branch", "a hedgehog", "a deer", "a squirrel with an acorn", "a bear",
                  "a rabbit", "a wolf", "a badger", "a woodpecker", "a raccoon", "a wild boar"],
    "meerestiere": ["a dolphin", "a sea turtle", "an octopus", "a seahorse", "a starfish", "a jellyfish",
                    "a whale", "a crab", "a tropical fish", "a manta ray", "a lobster", "a puffer fish"],
}
SETTINGS = ["centered, surrounded by simple leaves", "inside a decorative round frame", "with a simple patterned border"]

def prompt_for(theme, index):
    subs = SUBJECTS.get(theme)
    if subs is None:
        raise ValueError(f"Kein Themenvorrat fuer '{theme}'. Verfuegbar: {', '.join(SUBJECTS)}")
    subject = subs[index % len(subs)]
    setting = SETTINGS[(index // len(subs)) % len(SETTINGS)]
    return (f"coloring book page, {subject}, {setting}, clean black outline drawing on pure white background, "
            "thick even lines, simple closed shapes, no shading, no gray, no color, no text, no signature")

def _cf_request(prompt, seed, steps=4):
    acc, tok = os.environ.get("CLOUDFLARE_ACCOUNT_ID"), os.environ.get("CLOUDFLARE_API_TOKEN")
    if not acc or not tok:
        raise RuntimeError("CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_API_TOKEN fehlen (GitHub Secrets + env im Workflow).")
    url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{CF_MODEL}"
    req = urllib.request.Request(url, data=json.dumps({"prompt": prompt, "steps": steps, "seed": seed}).encode(),
                                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise RuntimeError("Cloudflare: Tageskontingent erschoepft oder zu viele Anfragen (HTTP 429). Morgen erneut.")
        raise RuntimeError(f"Cloudflare-Fehler HTTP {e.code}: {e.read()[:200]!r}")
    b64 = (data.get("result") or data).get("image")
    if not b64:
        raise RuntimeError("Cloudflare-Antwort ohne Bild: " + json.dumps(data)[:200])
    return Image.open(io.BytesIO(base64.b64decode(b64)))

def postprocess(img, margin=100):
    """Foto/Raster -> reine Linienkunst im Seitenformat (Schwarz/Weiss, zentriert)."""
    g = ImageOps.autocontrast(img.convert("L"))
    side = min(W - 2 * margin, H - 2 * margin)
    g = g.resize((side, round(side * g.height / g.width)), Image.LANCZOS)
    g = g.point(lambda p: 0 if p < 150 else 255)
    page = Image.new("L", (W, H), 255)
    page.paste(g, ((W - g.width) // 2, (H - g.height) // 2))
    return page

def _dark_pct(img):
    return img.point(lambda p: 255 if p < 128 else 0).histogram()[255] / (img.width * img.height) * 100

def cloudflare_page(theme, seed, index):
    global _calls
    prompt, last = prompt_for(theme, index), None
    for attempt in range(3):
        if _calls >= MAX_CALLS_PER_RUN:
            raise RuntimeError("Sicherheitslimit: zu viele Bildanfragen in diesem Lauf.")
        _calls += 1
        last = postprocess(_cf_request(prompt, seed + attempt * 7919))
        if 1.0 <= _dark_pct(last) <= 30.0:
            return last
    return last  # QA markiert das Buch, falls auch der dritte Versuch schlecht ist

def get_page(provider, theme, seed, index=0):
    if provider == "procedural":
        return procedural_page(theme, seed)
    if provider == "cloudflare":
        return cloudflare_page(theme, seed, index)
    raise NotImplementedError(f"Bild-Provider '{provider}' ist unbekannt.")
