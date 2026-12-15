"""Befehle: python -m engine.cli <befehl>"""
import argparse, json
from pathlib import Path
from . import db, finance, guardrails, coloringbook, kdp, dashboard
from .config import load, ROOT

def new_book(con, cfg, theme, n_images=None, test=False):
    if guardrails.kill_switch_active():
        raise SystemExit("Kill-Switch aktiv (data/STOP). Abbruch.")
    if guardrails.daily_limit_reached(con, cfg) and not test:
        raise SystemExit("Tageslimit fuer neue Produkte erreicht.")
    n_images = n_images or cfg["pages_per_book"]
    listing = kdp.make_listing(theme, n_images)
    pid = (con.execute("SELECT COALESCE(MAX(id),0)+1 FROM product").fetchone()[0])
    folder = ROOT / "output" / f"book_{pid:04d}_{theme}"
    total, qa = coloringbook.build_book(listing["title"], listing["subtitle"], theme, n_images, folder, cfg, seed_base=pid * 1000)
    price = finance.kdp_min_price(total, cfg["kdp"])
    profit = finance.kdp_royalty(price, total, cfg["kdp"])
    status = "pending_approval" if qa["ok"] else "qa_failed"
    con.execute("INSERT INTO product(id,kind,title,theme,status,pages,price,est_profit,folder,qa,created,is_test) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (pid, "coloring_book", listing["title"], theme, status, total, price, profit, str(folder),
                 "; ".join(qa["problems"]) or "ok", db.now(), int(test)))
    db.log(con, "book_created", f"id={pid} status={status} pages={total}")
    return pid, status

def approve(con, cfg, pid):
    p = con.execute("SELECT * FROM product WHERE id=?", (pid,)).fetchone()
    if not p or p["status"] != "pending_approval":
        raise SystemExit(f"Produkt {pid} nicht freigabefaehig.")
    if not (Path(p["folder"]) / "interior.pdf").exists():
        raise SystemExit(f"Dateien fehlen in {p['folder']}.")
    meta = kdp.make_package(p["folder"], p["theme"], (p["pages"] - 4) // 2, p["pages"], cfg)
    con.execute("UPDATE product SET status='approved' WHERE id=?", (pid,))
    db.log(con, "approved", f"id={pid} paket={p['folder']}", actor="user")
    return meta

def main(argv=None):
    ap = argparse.ArgumentParser(prog="engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new-book"); s.add_argument("--theme", default=None); s.add_argument("--images", type=int)
    for name in ("approve", "reject", "mark-live"):
        s = sub.add_parser(name); s.add_argument("id", type=int)
    s = sub.add_parser("test-sale"); s.add_argument("id", type=int)
    sub.add_parser("dashboard"); sub.add_parser("run-cycle")
    a = ap.parse_args(argv)
    cfg, con = load(), db.connect()
    if a.cmd == "new-book":
        theme = a.theme or cfg["themes"][0]
        print(new_book(con, cfg, theme, a.images))
    elif a.cmd == "approve":
        print(json.dumps(approve(con, cfg, a.id), ensure_ascii=False, indent=1))
    elif a.cmd == "reject":
        con.execute("UPDATE product SET status='rejected' WHERE id=?", (a.id,)); db.log(con, "rejected", f"id={a.id}", "user")
    elif a.cmd == "mark-live":
        con.execute("UPDATE product SET status='live' WHERE id=? AND status='approved'", (a.id,)); db.log(con, "live", f"id={a.id}", "user")
    elif a.cmd == "test-sale":
        p = con.execute("SELECT * FROM product WHERE id=?", (a.id,)).fetchone()
        con.execute("INSERT INTO sale(product_id,platform,revenue,profit,ts,is_test) VALUES(?,?,?,?,?,1)", (a.id, "KDP", p["price"], p["est_profit"], db.now()))
        db.log(con, "test_sale", f"id={a.id}")
    elif a.cmd == "run-cycle":
        if not guardrails.daily_limit_reached(con, cfg):
            n = con.execute("SELECT COUNT(*) FROM product").fetchone()[0]
            print(new_book(con, cfg, cfg["themes"][n % len(cfg["themes"])]))
    con.commit()
    dashboard.build(con)

if __name__ == "__main__":
    main()
