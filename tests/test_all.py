import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine import db, finance, guardrails, cli, dashboard, config

class T(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self._old = (cli.ROOT, dashboard.ROOT)
        cli.ROOT = dashboard.ROOT = self.tmp
        self.cfg = config.load(); self.con = db.connect(self.tmp / "t.db")
    def tearDown(self):
        cli.ROOT, dashboard.ROOT = self._old

    def test_finance_kdp(self):
        k = self.cfg["kdp"]
        self.assertAlmostEqual(finance.kdp_print_cost(62, k), 1.744)
        price = finance.kdp_min_price(62, k, 2.0)
        self.assertGreaterEqual(finance.kdp_royalty(price, 62, k), 2.0)
        self.assertTrue(str(price).endswith(".99"))

    def test_finance_profit(self):
        r = finance.calc_profit(24.99, 11.0, 4.5, 6.5, 0.2, 4, 0.3, 0, 19)
        self.assertAlmostEqual(r["net"], 21.0, places=1)
        self.assertAlmostEqual(r["profit"], 21.0 - 11 - 4.5 - (21*.065 + .2 + 21*.04 + .3), delta=0.03)

    def test_guardrails(self):
        self.assertTrue(guardrails.check_text("Elsa Malbuch"))
        self.assertFalse(guardrails.check_text("Mandala Malbuch"))
        with self.assertRaises(ValueError):
            guardrails.assert_clean("Pokemon Ausmalbilder")

    def test_full_flow(self):
        pid, status = cli.new_book(self.con, self.cfg, "mandala", n_images=12, test=True)
        self.assertEqual(status, "pending_approval")
        p = self.con.execute("SELECT * FROM product").fetchone()
        self.assertEqual(p["pages"], 28)  # 2 Titel/Impressum-Paare + 12 Bilder je mit Leerseite
        meta = cli.approve(self.con, self.cfg, pid)
        self.assertTrue(Path(p["folder"], "interior.pdf").exists())
        self.assertTrue(Path(p["folder"], "cover.pdf").exists())
        self.assertGreaterEqual(meta["royalty_estimate"], 2.0)
        data = dashboard.build(self.con)
        self.assertEqual(data["kpi"]["products"], 1)
        self.assertTrue((self.tmp / "docs" / "index.html").exists())

    def test_qa_catches_short_book(self):
        _, status = cli.new_book(self.con, self.cfg, "flowers", n_images=5, test=True)
        self.assertEqual(status, "qa_failed")

if __name__ == "__main__":
    unittest.main(verbosity=2)
