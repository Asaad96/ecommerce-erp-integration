"""Local ERP simulator: atomic stock movements, account-specific aliases and audit log."""
import sqlite3
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from .parsers import Line

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
 sku TEXT PRIMARY KEY, name TEXT NOT NULL, available INTEGER NOT NULL CHECK(available>=0),
 damaged INTEGER NOT NULL DEFAULT 0 CHECK(damaged>=0));
CREATE TABLE IF NOT EXISTS aliases (
 marketplace TEXT NOT NULL, account TEXT NOT NULL, external_sku TEXT NOT NULL,
 sku TEXT NOT NULL REFERENCES products(sku), PRIMARY KEY(marketplace, account, external_sku));
CREATE TABLE IF NOT EXISTS orders (
 id INTEGER PRIMARY KEY, marketplace TEXT NOT NULL, account TEXT NOT NULL, external_id TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','shipped')),
 UNIQUE(marketplace, account, external_id));
CREATE TABLE IF NOT EXISTS lines (
 order_id INTEGER NOT NULL REFERENCES orders(id), external_sku TEXT NOT NULL,
 quantity INTEGER NOT NULL CHECK(quantity>0), PRIMARY KEY(order_id,external_sku));
CREATE TABLE IF NOT EXISTS movements (
 id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
 sku TEXT NOT NULL REFERENCES products(sku), kind TEXT NOT NULL CHECK(kind IN ('shipment','resalable','damaged')),
 quantity INTEGER NOT NULL CHECK(quantity>0), reference TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(order_id,sku,kind,reference));
"""

class Store:
    def __init__(self, path: str | Path):
        self.path = str(path)
        with self.transaction() as con:
            con.executescript(SCHEMA)

    @contextmanager
    def transaction(self):
        con = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        try:
            con.execute("BEGIN IMMEDIATE")
            yield con
            con.commit()
        except BaseException:
            con.rollback()
            raise
        finally:
            con.close()

    def seed(self):
        with self.transaction() as con:
            con.executemany("INSERT OR IGNORE INTO products(sku,name,available) VALUES(?,?,?)",
                [("P-100","Demo notebook",24),("P-200","Demo desk lamp",8),("P-300","Demo pen set",15)])
            con.executemany("INSERT OR IGNORE INTO aliases VALUES(?,?,?,?)", [
                ("ozon","demo-ozon","O-NOTE","P-100"),("ozon","demo-ozon","O-LAMP","P-200"),
                ("wildberries","demo-wb-a","W-NOTE","P-100"),("wildberries","demo-wb-a","W-PEN","P-300"),
                ("wildberries","demo-wb-b","W-NOTE","P-100"),("wildberries","demo-wb-b","W-LAMP","P-200")])

    def map_sku(self, marketplace, account, external_sku, sku):
        with self.transaction() as con:
            con.execute("INSERT INTO aliases VALUES (?,?,?,?)", (marketplace,account,external_sku,sku))

    def import_lines(self, lines: list[Line]) -> tuple[int,int]:
        groups = defaultdict(lambda: defaultdict(int))
        for line in lines:
            if type(line.quantity) is not int or line.quantity <= 0:
                raise ValueError("Positive integer quantity required")
            groups[(line.marketplace,line.account,line.order_id)][line.sku] += line.quantity
        created = duplicates = 0
        with self.transaction() as con:
            for (market,account,external_id), items in groups.items():
                existing = con.execute("SELECT id FROM orders WHERE marketplace=? AND account=? AND external_id=?",
                                       (market,account,external_id)).fetchone()
                if existing:
                    old = {r["external_sku"]:r["quantity"] for r in con.execute(
                        "SELECT external_sku,quantity FROM lines WHERE order_id=?", (existing["id"],))}
                    if old != dict(items):
                        raise ValueError(f"Conflicting duplicate report: {external_id}")
                    duplicates += 1
                    continue
                cur = con.execute("INSERT INTO orders(marketplace,account,external_id) VALUES(?,?,?)",
                                  (market,account,external_id))
                con.executemany("INSERT INTO lines VALUES(?,?,?)",
                    [(cur.lastrowid,sku,qty) for sku,qty in items.items()])
                created += 1
        return created, duplicates

    @staticmethod
    def _review(con, order_id):
        return [dict(row) for row in con.execute("""
            SELECT l.external_sku, l.quantity, a.sku, p.name, p.available
            FROM lines l JOIN orders o ON o.id=l.order_id
            LEFT JOIN aliases a ON a.marketplace=o.marketplace AND a.account=o.account
                               AND a.external_sku=l.external_sku
            LEFT JOIN products p ON p.sku=a.sku WHERE l.order_id=?
            ORDER BY l.external_sku""", (order_id,))]

    def ship(self, order_id: int) -> bool:
        with self.transaction() as con:
            order = con.execute("SELECT status FROM orders WHERE id=?", (order_id,)).fetchone()
            if not order:
                raise ValueError("Order not found")
            if order["status"] == "shipped":
                return False
            lines = self._review(con, order_id)
            totals = defaultdict(int)
            if not lines:
                raise ValueError("No lines")
            for row in lines:
                if not row["sku"]:
                    raise ValueError(f"Unmatched SKU: {row['external_sku']}")
                totals[row["sku"]] += row["quantity"]
            for sku,qty in totals.items():
                changed = con.execute("UPDATE products SET available=available-? WHERE sku=? AND available>=?",
                                      (qty,sku,qty))
                if changed.rowcount != 1:
                    raise ValueError(f"Not enough stock: {sku}")
                con.execute("INSERT INTO movements(order_id,sku,kind,quantity,reference) VALUES(?,?,'shipment',?,?)",
                            (order_id,sku,qty,"ship"))
            con.execute("UPDATE orders SET status='shipped' WHERE id=?", (order_id,))
        return True

    def return_item(self, order_id, sku, quantity, condition, reference):
        if condition not in ("resalable","damaged") or type(quantity) is not int or quantity<=0 or not reference.strip():
            raise ValueError("Invalid return")
        with self.transaction() as con:
            existing = con.execute("SELECT kind,quantity FROM movements WHERE order_id=? AND sku=? AND reference=? AND kind!='shipment'",
                                   (order_id,sku,reference)).fetchone()
            if existing:
                if existing["kind"] != condition or existing["quantity"] != quantity:
                    raise ValueError("Conflicting return reference")
                return False
            shipped = con.execute("SELECT COALESCE(SUM(quantity),0) FROM movements WHERE order_id=? AND sku=? AND kind='shipment'",
                                  (order_id,sku)).fetchone()[0]
            returned = con.execute("SELECT COALESCE(SUM(quantity),0) FROM movements WHERE order_id=? AND sku=? AND kind!='shipment'",
                                   (order_id,sku)).fetchone()[0]
            if quantity > shipped-returned:
                raise ValueError("Return exceeds shipped quantity")
            column = "available" if condition=="resalable" else "damaged"
            con.execute(f"UPDATE products SET {column}={column}+? WHERE sku=?", (quantity,sku))
            con.execute("INSERT INTO movements(order_id,sku,kind,quantity,reference) VALUES(?,?,?,?,?)",
                        (order_id,sku,condition,quantity,reference))
        return True

    def snapshot(self):
        with self.transaction() as con:
            orders = [dict(r) for r in con.execute("SELECT * FROM orders ORDER BY id")]
            for order in orders:
                order["lines"] = self._review(con, order["id"])
            return {"orders":orders,
                    "products":[dict(r) for r in con.execute("SELECT * FROM products ORDER BY sku")],
                    "movements":[dict(r) for r in con.execute("SELECT * FROM movements ORDER BY id DESC")]}
