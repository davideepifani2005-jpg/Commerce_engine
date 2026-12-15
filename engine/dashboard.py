"""Erzeugt das Handy-Dashboard als statische Seite (docs/index.html) mit eingebetteten Daten."""
import json
from .config import ROOT
from . import db

def collect(con):
    prods = [dict(r) for r in con.execute("SELECT * FROM product ORDER BY id DESC")]
    sales = [dict(r) for r in con.execute("SELECT * FROM sale")]
    log = [dict(r) for r in con.execute("SELECT ts,actor,action,detail FROM audit ORDER BY id DESC LIMIT 25")]
    real = [s for s in sales if not s["is_test"]]
    by = {}
    for s in sales:
        by[s["product_id"]] = by.get(s["product_id"], 0) + s["profit"]
    top = sorted(prods, key=lambda p: by.get(p["id"], 0), reverse=True)[:5]
    return {
        "generated": db.now(),
        "kpi": {"revenue": round(sum(s["revenue"] for s in real), 2),
                "profit": round(sum(s["profit"] for s in real), 2),
                "sales": len(real), "products": len(prods),
                "test_sales": len(sales) - len(real)},
        "pending": [p for p in prods if p["status"] == "pending_approval"],
        "errors": [p for p in prods if p["status"] == "qa_failed"],
        "products": prods[:30],
        "top": [{"title": p["title"], "profit": round(by.get(p["id"], 0), 2)} for p in top],
        "log": log,
        "platforms": {"KDP": "manuell (Upload-Paket)", "Printify": "noch nicht verbunden",
                      "Etsy": "noch nicht verbunden", "Pinterest": "noch nicht verbunden"},
    }

HTML = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Commerce Engine</title><link rel="manifest" href="manifest.json"><meta name="theme-color" content="#1f6feb">
<style>
:root{--bg:#f6f7f9;--card:#fff;--tx:#14171a;--mu:#667;--ac:#1f6feb;--ok:#1a7f37;--bad:#cf222e}
@media(prefers-color-scheme:dark){:root{--bg:#0d1117;--card:#161b22;--tx:#e6edf3;--mu:#8b949e;--ac:#58a6ff;--ok:#3fb950;--bad:#f85149}}
*{box-sizing:border-box}body{margin:0;font:16px system-ui,sans-serif;background:var(--bg);color:var(--tx);padding:max(12px,env(safe-area-inset-top)) 12px 40px}
h1{font-size:20px;margin:8px 0}h2{font-size:15px;color:var(--mu);margin:20px 0 8px;text-transform:uppercase;letter-spacing:.04em}
.g{display:grid;grid-template-columns:1fr 1fr;gap:8px}.c{background:var(--card);border-radius:12px;padding:12px}
.n{font-size:24px;font-weight:700}.l{color:var(--mu);font-size:13px}.r{padding:10px 0;border-bottom:1px solid var(--bg)}
.t{font-size:12px;padding:2px 8px;border-radius:9px;background:var(--bg);color:var(--mu)}.bad{color:var(--bad)}.ok{color:var(--ok)}
code{background:var(--bg);padding:1px 5px;border-radius:5px}small{color:var(--mu)}
</style></head><body><h1>Commerce Engine</h1><small id="gen"></small>
<div class="g" id="kpi"></div>
<h2>Freigaben noetig</h2><div class="c" id="pend"></div>
<h2>Fehler</h2><div class="c" id="err"></div>
<h2>Erfolgreichste Produkte</h2><div class="c" id="top"></div>
<h2>Produkte</h2><div class="c" id="prod"></div>
<h2>Plattformen</h2><div class="c" id="plat"></div>
<h2>Aktivitaet</h2><div class="c" id="log"></div>
<script>
const D=__DATA__;const $=i=>document.getElementById(i);const e=s=>String(s).replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const eur=v=>v.toFixed(2).replace(".",",")+" EUR";
$("gen").textContent="Stand: "+D.generated;
const k=D.kpi;$("kpi").innerHTML=[["Umsatz",eur(k.revenue)],["Gewinn",eur(k.profit)],["Verkaeufe",k.sales],["Produkte",k.products]]
.map(x=>`<div class="c"><div class="n">${x[1]}</div><div class="l">${x[0]}</div></div>`).join("")+
(k.test_sales?`<div class="c" style="grid-column:span 2"><small>${k.test_sales} Testverkaeufe sind nicht eingerechnet.</small></div>`:"");
const list=(a,f,empty)=>a.length?a.map(f).join(""):`<small>${empty}</small>`;
$("pend").innerHTML=list(D.pending,p=>`<div class="r"><b>${e(p.title)}</b><br><small>${p.pages} Seiten, Preis ${p.price}, Gewinn ca. ${p.est_profit} pro Verkauf</small><br>Freigeben: <code>approve ${p.id}</code></div>`,"Nichts offen.");
$("err").innerHTML=list(D.errors,p=>`<div class="r bad"><b>${e(p.title)}</b><br><small>${e(p.qa)}</small></div>`,"Keine Fehler.");
$("top").innerHTML=list(D.top,p=>`<div class="r">${e(p.title)} <span class="t">${p.profit} EUR</span></div>`,"Noch keine Verkaeufe.");
$("prod").innerHTML=list(D.products,p=>`<div class="r">${e(p.title)} <span class="t">${e(p.status)}</span>${p.is_test?' <span class="t">Test</span>':''}</div>`,"Noch keine Produkte.");
$("plat").innerHTML=Object.entries(D.platforms).map(([a,b])=>`<div class="r">${a} <span class="t">${e(b)}</span></div>`).join("");
$("log").innerHTML=list(D.log,l=>`<div class="r"><small>${l.ts.slice(5,16).replace("T"," ")}</small> ${e(l.action)} <small>${e(l.detail).slice(0,80)}</small></div>`,"-");
</script></body></html>"""

def build(con):
    data = collect(con)
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    (docs / "index.html").write_text(HTML.replace("__DATA__", payload), encoding="utf-8")
    (docs / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (docs / "manifest.json").write_text(json.dumps({
        "name": "Commerce Engine", "short_name": "Engine", "start_url": "./", "display": "standalone",
        "background_color": "#0d1117", "theme_color": "#1f6feb", "icons": []}), encoding="utf-8")
    return data
