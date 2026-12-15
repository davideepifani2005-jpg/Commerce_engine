"""KDP hat keine Upload-API. Dieses Modul erstellt ein fertiges Upload-Paket zum Kopieren."""
import json
from pathlib import Path
from .guardrails import assert_clean
from . import finance

THEME_DE = {"mandala": "Mandalas", "flowers": "Blumen", "geometric": "geometrische Muster",
            "waldtiere": "Waldtiere", "meerestiere": "Meerestiere"}

def make_listing(theme, pages_images):
    t = THEME_DE.get(theme, theme)
    title = f"{t.capitalize()} Malbuch fuer Erwachsene und Kinder"
    subtitle = f"{pages_images} einseitige Ausmalbilder zum Entspannen"
    desc = (f"Dieses Malbuch enthaelt {pages_images} einzigartige Ausmalbilder mit {t}. "
            "Jedes Motiv steht auf einer eigenen Seite, die Rueckseiten bleiben leer, damit nichts durchdrueckt. "
            "Ideal zum Entspannen, als Geschenk oder fuer kreative Pausen.")
    keywords = [f"{t} malbuch", "ausmalbuch erwachsene", "malbuch entspannung", "malbuch geschenk",
                "ausmalbilder", "kreativ beschaeftigung", f"{t} ausmalen"]
    assert_clean(title, subtitle, desc, " ".join(keywords))
    return {"title": title, "subtitle": subtitle, "description": desc, "keywords": keywords}

def make_package(folder, theme, n_images, total_pages, cfg):
    folder = Path(folder)
    listing = make_listing(theme, n_images)
    price = finance.kdp_min_price(total_pages, cfg["kdp"], target_profit=2.0)
    meta = {**listing, "list_price": price,
            "royalty_estimate": finance.kdp_royalty(price, total_pages, cfg["kdp"]),
            "pages": total_pages, "trim_size": "8.5 x 11 in", "interior": "Schwarz-Weiss, weisses Papier",
            "ai_content_disclosure": "JA: Bilder KI-/algorithmisch erstellt (in KDP als KI-generiert angeben).",
            "market_validated": False,
            "files": ["interior.pdf", "cover.pdf"],
            "note": cfg["kdp"]["note"]}
    (folder / "kdp_package.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    txt = [f"TITEL: {meta['title']}", f"UNTERTITEL: {meta['subtitle']}", "", "BESCHREIBUNG:", meta["description"], "",
           "STICHWOERTER (7):", *[f"- {k}" for k in listing["keywords"]], "",
           f"PREIS: {price} (geschaetzte Tantieme {meta['royalty_estimate']})",
           "KI-ANGABE: " + meta["ai_content_disclosure"], "DATEIEN: interior.pdf, cover.pdf"]
    (folder / "kdp_upload.txt").write_text("\n".join(txt), encoding="utf-8")
    return meta
