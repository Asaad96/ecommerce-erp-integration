"""Local-only review UI; never contacts live marketplaces or ERP servers."""
import argparse
import html
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs
from .store import Store
from .parsers import parse_csv
from .api import stock_request_plan

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = {"ozon":("ozon.csv","ozon","demo-ozon"),
           "wb-a":("wildberries.csv","wildberries","demo-wb-a"),
           "wb-b":("wildberries_b.csv","wildberries","demo-wb-b")}
CSS = """
*{box-sizing:border-box}body{margin:0;background:#f2f5fb;color:#14243b;font:15px system-ui,sans-serif}
header{background:#14243b;color:white;padding:28px 5vw}header p{color:#b6c8dd;margin:8px 0}
main{max-width:1160px;margin:auto;padding:28px}h1{margin:0;font-size:28px}h2{font-size:19px;margin:0 0 15px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:15px;margin-bottom:20px}
.card,section{background:white;border:1px solid #dfe5ef;border-radius:14px;padding:20px;margin-bottom:18px}
.card{margin:0}.metric{font-size:30px;font-weight:700;color:#1d5ac4}.muted{color:#65758a}
table{width:100%;border-collapse:collapse;font-size:14px}th{text-align:left;color:#53677f;font-weight:600}
td,th{padding:10px;border-bottom:1px solid #e6ebf2;vertical-align:top}
button{border:0;border-radius:8px;padding:9px 13px;background:#1d5ac4;color:white;font-weight:600;cursor:pointer}
button:hover{background:#17468e}form{display:inline-block;margin:3px}input,select{padding:7px;border:1px solid #bec9d9;border-radius:5px}
.badge{display:inline-block;padding:4px 8px;border-radius:20px;background:#e6edf9;color:#164eaa;font-size:12px}
.good{background:#e2f4e9;color:#1a7142}.warn{color:#a6551a}.notice{background:#fef4d4;border:1px solid #edcd65;padding:12px;border-radius:8px;margin:0 0 16px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef3fa;padding:14px;border-radius:8px}
"""
def esc(x):
    return html.escape(str(x),quote=True)

def build_handler(store):
    token = secrets.token_urlsafe(24)
    def form(action, fields, label):
        hidden = {"token":token, "action":action, **fields}
        return '<form method="post">' + ''.join(f'<input type="hidden" name="{esc(k)}" value="{esc(v)}">' for k,v in hidden.items()) + f'<button>{esc(label)}</button></form>'
    def page(message=""):
        state = store.snapshot()
        orders, products, movements = state["orders"],state["products"],state["movements"]
        pending=sum(o["status"]=="pending" for o in orders)
        cards = "".join(f'<div class="card"><span class="muted">{esc(label)}</span><div class="metric">{value}</div></div>' for label,value in [("Pending orders",pending),("Shipped orders",len(orders)-pending),("Available units",sum(p["available"] for p in products)),("Damaged units",sum(p["damaged"] for p in products))])
        stock = "".join(f'<tr><td>{esc(p["sku"])}</td><td>{esc(p["name"])}</td><td>{p["available"]}</td><td>{p["damaged"]}</td></tr>' for p in products)
        rows = []
        for o in orders:
            details = []
            for line in o["lines"]:
                available=line["available"]
                status = "Unmapped" if line["sku"] is None else ("Insufficient" if available < line["quantity"] else f'{available} available')
                style="warn" if status in ("Unmapped","Insufficient") else "muted"
                details.append(f'{esc(line["external_sku"])} → {esc(line["sku"] or "—")} × {line["quantity"]} <span class="{style}">({esc(status)})</span>')
            btn = form("ship",{"order_id":o["id"]},"Approve & ship") if o["status"]=="pending" else "Completed"
            rows.append(f'<tr><td><strong>{esc(o["external_id"])}</strong><br><span class="muted">{esc(o["marketplace"])} / {esc(o["account"])}</span></td><td>{"<br>".join(details)}</td><td><span class="badge {"good" if o["status"]=="shipped" else ""}">{esc(o["status"])}</span></td><td>{btn}</td></tr>')
        ledger = "".join(f'<tr><td>{m["order_id"]}</td><td>{esc(m["sku"])}</td><td>{esc(m["kind"])}</td><td>{m["quantity"]}</td><td>{esc(m["reference"])}</td></tr>' for m in movements)
        import json
        plan = esc(json.dumps(stock_request_plan(1,1,3,"DEMO-OZ-001"), indent=2))
        return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Marketplace ERP | Portfolio Demo</title><style>{CSS}</style><header><span class="badge">PORTFOLIO • SYNTHETIC DATA</span><h1>Marketplace Order Manager</h1><p>Import → SKU mapping → stock review → shipment → audit</p></header><main>
        {f'<div class="notice">{esc(message)}</div>' if message else ''}
        <div class="grid">{cards}</div>
        <section><h2>Import sample reports</h2><p class="muted">Each source has its own report schema and account. Re-imports are deduplicated.</p>{''.join(form("import",{"sample":x},label) for x,label in [("ozon","Import Ozon"),("wb-a","Import WB account A"),("wb-b","Import WB account B")])}</section>
        <section><h2>Shipment review</h2><table><tr><th>Order / account</th><th>Source SKU → ERP SKU</th><th>Status</th><th>Action</th></tr>{''.join(rows) or '<tr><td colspan="4">Import the sample reports to begin.</td></tr>'}</table><p class="muted">Inventory changes only after confirmation and all lines pass stock validation.</p></section>
        <section><h2>Warehouse inventory</h2><table><tr><th>Internal SKU</th><th>Product</th><th>Available</th><th>Damaged</th></tr>{stock}</table></section>
        <section><h2>Resolve an unmatched SKU</h2><form method="post"><input type="hidden" name="token" value="{token}"><input type="hidden" name="action" value="map"><select name="account"><option>demo-wb-a</option><option>demo-wb-b</option><option>demo-ozon</option></select><input name="external_sku" value="W-UNKNOWN" required><select name="sku">{''.join(f'<option>{esc(p["sku"])}</option>' for p in products)}</select><button>Map product</button></form></section>
        <section><h2>Process a return</h2><form method="post"><input type="hidden" name="token" value="{token}"><input type="hidden" name="action" value="return"><input type="number" min="1" name="order_id" placeholder="Order ID" required><select name="sku">{''.join(f'<option>{esc(p["sku"])}</option>' for p in products)}</select><input type="number" min="1" value="1" name="quantity" required><select name="condition"><option>resalable</option><option>damaged</option></select><input name="reference" placeholder="Unique demo return ID" required><button>Record return</button></form></section>
        <section><h2>Movement audit log</h2><table><tr><th>Order ID</th><th>SKU</th><th>Event</th><th>Units</th><th>Reference</th></tr>{ledger or '<tr><td colspan="5">No stock movements yet.</td></tr>'}</table></section>
        <section><h2>Illustrative ERP API request</h2><p class="muted">Dry-run only. Validate fields in a real Dolibarr API explorer before implementing live writes.</p><pre>{plan}</pre></section><p class="muted">Independent reconstruction • SQLite simulation • No company data or external requests</p></main></html>"""
    class Handler(BaseHTTPRequestHandler):
        def respond(self, message="", status=200):
            body=page(message).encode()
            self.send_response(status)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            if self.path!="/":
                self.send_error(404); return
            self.respond()
        def do_POST(self):
            if self.path!="/":
                self.send_error(404); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 0<length<8192:
                    raise ValueError("Invalid form length")
                fields={k:v[0] for k,v in parse_qs(self.rfile.read(length).decode(),strict_parsing=True).items()}
                if not secrets.compare_digest(fields.get("token",""),token):
                    self.send_error(403); return
                action=fields["action"]
                if action=="import":
                    file,market,account=SAMPLES[fields["sample"]]
                    added,duplicates=store.import_lines(parse_csv((ROOT/"fixtures"/file).read_text(),market,account))
                    message=f"Imported {added} orders; {duplicates} unchanged duplicates."
                elif action=="ship":
                    changed=store.ship(int(fields["order_id"]))
                    message="Shipment confirmed." if changed else "Already shipped; no duplicate movement."
                elif action=="map":
                    account=fields["account"]
                    if account not in ("demo-wb-a","demo-wb-b","demo-ozon"):
                        raise ValueError("Unknown account")
                    store.map_sku("ozon" if account=="demo-ozon" else "wildberries",account,fields["external_sku"],fields["sku"])
                    message="Mapping saved."
                elif action=="return":
                    changed=store.return_item(int(fields["order_id"]),fields["sku"],int(fields["quantity"]),fields["condition"],fields["reference"])
                    message="Return recorded." if changed else "Return already recorded."
                else:
                    raise ValueError("Unknown action")
                self.respond(message)
            except (ValueError, KeyError) as exc:
                self.respond(f"Review required: {exc}",400)
            except __import__("sqlite3").IntegrityError:
                self.respond("Mapping already exists or product not found.",400)
    return Handler

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",type=Path,default=ROOT/"data"/"demo.sqlite3")
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    args.db.parent.mkdir(parents=True,exist_ok=True)
    store=Store(args.db);store.seed()
    server=HTTPServer(("127.0.0.1",args.port),build_handler(store))
    print(f"Portfolio demo: http://127.0.0.1:{args.port}",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
