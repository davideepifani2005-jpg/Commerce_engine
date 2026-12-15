"""Kalkulation pro Produkt. Alle Gebuehrensaetze sind Parameter, keine versteckten Annahmen."""

def calc_profit(price, production=0.0, shipping=0.0, platform_pct=0.0, platform_fixed=0.0,
                payment_pct=0.0, payment_fixed=0.0, ads=0.0, vat_pct=0.0):
    """Echter Gewinn pro Verkauf vor Einkommensteuer. price = Bruttopreis."""
    net = price / (1 + vat_pct / 100)
    vat = price - net
    fees = net * platform_pct / 100 + platform_fixed + net * payment_pct / 100 + payment_fixed
    profit = net - production - shipping - fees - ads
    return {"price": round(price, 2), "vat": round(vat, 2), "net": round(net, 2),
            "production": round(production, 2), "shipping": round(shipping, 2),
            "fees": round(fees, 2), "ads": round(ads, 2), "profit": round(profit, 2),
            "margin_pct": round(profit / net * 100, 1) if net else 0.0}

def kdp_print_cost(pages, cfg):
    return cfg["print_fixed_cost"] + cfg["print_cost_per_page"] * pages

def kdp_royalty(list_price, pages, cfg):
    """Tantieme = Rate * Listenpreis - Druckkosten (0 wenn negativ)."""
    cost = kdp_print_cost(pages, cfg)
    return round(max(0.0, cfg["royalty_rate"] * list_price - cost), 2)

def kdp_min_price(pages, cfg, target_profit=2.0):
    """Kleinster Preis (aufgerundet auf x.x9) mit mindestens target_profit pro Verkauf."""
    raw = (target_profit + kdp_print_cost(pages, cfg)) / cfg["royalty_rate"]
    price = int(raw) + 0.99
    if price < raw:
        price += 1
    return round(price, 2)

def is_viable(profit_per_sale, min_profit=1.5):
    return profit_per_sale >= min_profit
