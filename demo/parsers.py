"""Adapters for synthetic marketplace-shaped reports, not official export schemas."""
import csv
import io
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Line:
    marketplace: str
    account: str
    order_id: str
    sku: str
    quantity: int

SCHEMAS = {
    "ozon": ("posting_number", "offer_id", "quantity"),
    "wildberries": ("shipment_id", "vendor_code", "qty"),
}
ACCOUNTS = {"ozon": ("demo-ozon",), "wildberries": ("demo-wb-a", "demo-wb-b")}

def parse_csv(text: str, marketplace: str, account: str) -> list[Line]:
    if marketplace not in SCHEMAS or account not in ACCOUNTS[marketplace]:
        raise ValueError("Unknown demo source")
    order, sku, quantity = SCHEMAS[marketplace]
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not reader.fieldnames or set(reader.fieldnames) != {order, sku, quantity}:
        raise ValueError("Unexpected report columns")
    lines = []
    for row in reader:
        if None in row or not all(isinstance(row.get(k), str) and row[k].strip() for k in (order, sku, quantity)):
            raise ValueError("Missing or extra fields")
        try:
            qty = int(row[quantity])
        except ValueError as exc:
            raise ValueError("Quantity must be a whole number") from exc
        if not 0 < qty <= 10000:
            raise ValueError("Quantity out of range")
        lines.append(Line(marketplace, account, row[order].strip(), row[sku].strip(), qty))
    if not lines:
        raise ValueError("Empty report")
    return lines

def parse_pdf(path: Path, marketplace: str, account: str) -> list[Line]:
    """Read a synthetic PDF containing the same CSV columns and rows as the fixture.
    Actual marketplace PDFs have different layouts and require separate adapters.
    """
    import fitz  # optional PyMuPDF
    with fitz.open(path) as document:
        text = "\n".join(page.get_text() for page in document)
    return parse_csv(text, marketplace, account)
