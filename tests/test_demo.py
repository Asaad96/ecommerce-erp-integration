import csv
import tempfile
import unittest
from pathlib import Path
from demo.parsers import parse_csv, parse_pdf, Line
from demo.store import Store
from demo.api import stock_request_plan

ROOT=Path(__file__).resolve().parents[1]
def sample(name,market,account):
    return parse_csv((ROOT/"fixtures"/name).read_text(),market,account)

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.store=Store(Path(self.temp.name)/"test.sqlite")
        self.store.seed()
        self.oz=sample("ozon.csv","ozon","demo-ozon")
        self.wb=sample("wildberries.csv","wildberries","demo-wb-a")
    def tearDown(self):
        self.temp.cleanup()
    def stock(self, sku):
        return next(x for x in self.store.snapshot()["products"] if x["sku"]==sku)
    def test_import_idempotent_and_account_isolation(self):
        self.assertEqual(self.store.import_lines(self.oz),(2,0))
        self.assertEqual(self.store.import_lines(self.oz),(0,2))
        self.assertEqual(self.store.import_lines(self.wb),(2,0))
        self.assertEqual(self.store.import_lines(sample("wildberries_b.csv","wildberries","demo-wb-b")),(1,0))
        self.assertEqual(len(self.store.snapshot()["orders"]),5)
        self.assertEqual(self.stock("P-100")["available"],24)
    def test_confirm_shipment_once(self):
        self.store.import_lines(self.oz)
        self.assertTrue(self.store.ship(1))
        self.assertFalse(self.store.ship(1))
        self.assertEqual(self.stock("P-100")["available"],21)
        self.assertEqual(self.stock("P-200")["available"],7)
        self.assertEqual(len(self.store.snapshot()["movements"]),2)
    def test_insufficient_atomic(self):
        self.store.import_lines([Line("ozon","demo-ozon","X","O-NOTE",3),Line("ozon","demo-ozon","X","O-LAMP",20)])
        with self.assertRaisesRegex(ValueError,"Not enough"):
            self.store.ship(1)
        self.assertEqual(self.stock("P-100")["available"],24)
        self.assertEqual(len(self.store.snapshot()["movements"]),0)
    def test_unmatched_and_mapping(self):
        self.store.import_lines(self.wb)
        with self.assertRaisesRegex(ValueError,"Unmatched"):
            self.store.ship(2)
        self.store.map_sku("wildberries","demo-wb-a","W-UNKNOWN","P-300")
        self.assertTrue(self.store.ship(2))
        self.assertEqual(self.stock("P-300")["available"],14)
    def test_return_classification_and_duplicate(self):
        self.store.import_lines(self.oz)
        self.store.ship(1)
        self.assertTrue(self.store.return_item(1,"P-100",1,"resalable","R1"))
        self.assertFalse(self.store.return_item(1,"P-100",1,"resalable","R1"))
        self.assertTrue(self.store.return_item(1,"P-100",1,"damaged","R2"))
        self.assertEqual(self.stock("P-100")["available"],22)
        self.assertEqual(self.stock("P-100")["damaged"],1)
        with self.assertRaisesRegex(ValueError,"exceeds"):
            self.store.return_item(1,"P-100",2,"damaged","R3")
    def test_conflicting_order_duplicate(self):
        self.store.import_lines(self.oz)
        with self.assertRaisesRegex(ValueError,"Conflicting"):
            self.store.import_lines([Line("ozon","demo-ozon","DEMO-OZ-001","O-NOTE",999)])
    def test_invalid_quantity(self):
        for quantity in ("0","-1","1.5","bad"):
            with self.assertRaises(ValueError):
                parse_csv(f"posting_number,offer_id,quantity\nX,O-NOTE,{quantity}","ozon","demo-ozon")
    def test_aggregate_aliases(self):
        self.store.map_sku("ozon","demo-ozon","OTHER-NOTE","P-100")
        self.store.import_lines([Line("ozon","demo-ozon","X","O-NOTE",13),Line("ozon","demo-ozon","X","OTHER-NOTE",12)])
        with self.assertRaisesRegex(ValueError,"Not enough"):
            self.store.ship(1)
        self.assertEqual(self.stock("P-100")["available"],24)
    def test_pdf_if_available(self):
        try: import fitz
        except ImportError: self.skipTest("PyMuPDF optional")
        for file,market,account in [("ozon.csv","ozon","demo-ozon"),("wildberries.csv","wildberries","demo-wb-a")]:
            p=Path(self.temp.name)/(file+".pdf")
            with fitz.open() as doc:
                page=doc.new_page()
                page.insert_text((40,60),(ROOT/"fixtures"/file).read_text(),fontsize=11)
                doc.save(p)
            self.assertEqual(parse_pdf(p,market,account),sample(file,market,account))
    def test_api_dry_run(self):
        p=stock_request_plan(1,2,3,"DEMO-X")
        self.assertEqual(p["illustrative_payload"]["qty"],-3)
        self.assertIn("dry-run",p["mode"])

if __name__=="__main__":unittest.main()
