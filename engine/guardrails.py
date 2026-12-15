"""Zentrale Regeln: Marken-/Figurenfilter, Autonomiestufen, Limits, Kill-Switch."""
import re
from .config import ROOT

BLOCKED_TERMS = [
    "disney", "marvel", "pokemon", "pokémon", "nintendo", "mario", "pixar", "frozen", "elsa",
    "mickey", "minnie", "spiderman", "spider-man", "batman", "superman", "hello kitty",
    "paw patrol", "peppa", "bluey", "minecraft", "fortnite", "harry potter", "star wars",
    "barbie", "lego", "nike", "adidas", "supreme", "gucci", "louis vuitton", "coca-cola",
    "taylor swift", "ronaldo", "messi", "in the style of", "im stil von",
]

KILL_SWITCH = ROOT / "data" / "STOP"

def check_text(text):
    low = text.lower()
    return sorted({t for t in BLOCKED_TERMS if re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", low)})

def assert_clean(*texts):
    hits = sorted({h for t in texts for h in check_text(t or "")})
    if hits:
        raise ValueError("Blockierte Begriffe (Marken/Figuren/Stile): " + ", ".join(hits))

def kill_switch_active():
    return KILL_SWITCH.exists()

def may_publish_automatically(cfg):
    """Nur Stufe 2 darf ohne Freigabe veroeffentlichen. Start ist Stufe 1."""
    return cfg.get("autonomy_level", 0) >= 2

def daily_limit_reached(con, cfg):
    n = con.execute("SELECT COUNT(*) FROM product WHERE substr(created,1,10)=date('now')").fetchone()[0]
    return n >= cfg.get("max_new_products_per_day", 1)
