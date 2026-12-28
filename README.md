# Marketplace ERP Integration | Portfolio Demo

**Asaad M. Baz · E-commerce operations × systems integration**

A runnable, independent reconstruction of an order-management workflow inspired by a real ERP implementation I worked on. It uses synthetic data only. It is not the former employer's production code, server backup, or an active marketplace connection.

## Project overview

The original project began as an operational problem, not a software exercise. A marketplace business needed to manage orders, inventory and returns from Ozon, two Wildberries accounts and its own online store. Processing information separately across sales channels made it harder to know what was available in the warehouse, prepare shipments and keep stock records consistent.

I proposed a centralized ERP system, explained its business value to the owner, and set it up on an existing company computer. The goal was to make day-to-day operations more reliable, reduce manual work and avoid avoidable stock discrepancies and shipping delays without requiring a new enterprise IT infrastructure.

### Problems addressed and solutions

| Operational problem | Approach in the original project | Business value |
|---|---|---|
| Different order formats across marketplaces | Developed Python parsing and mapping logic for marketplace-specific order data and integrated the workflow with the ERP. | Less repetitive manual processing and a common workflow across channels. |
| Different product identifiers across sales accounts | Mapped marketplace product identifiers to internal ERP SKUs. | Easier matching of orders to the correct warehouse products. |
| Fragmented inventory and shipment records | Configured centralized stock, warehouse, sales-order and shipment workflows in Dolibarr. | Better visibility into available inventory and order fulfillment. |
| Resalable and damaged returns mixed together | Configured separate handling for usable inventory and damaged returns. | Helps prevent damaged products from returning to available stock and makes inventory losses easier to identify. |
| Risk of losing business data if the local computer failed | Configured persistent storage, periodic encrypted backups and off-device copies. | A recovery path that does not depend on the original machine remaining operational. |
| Maintaining a local service | Configured Podman containers, networking, ports, logging and automatic startup. | More manageable services and a way to investigate operational errors. |

These are the business problems the original implementation was intended to address. No measured time savings, error-rate reductions or revenue increases are attributed to the ERP here because the original production environment and its metrics are unavailable.

## My original contribution

- Proposed and implemented an ERP workflow on a local Fedora server using Podman, Dolibarr and MariaDB.
- Configured networking, ports, logging, persistent data and periodic encrypted backups.
- Worked on marketplace-specific Python report parsing, SKU mapping, order review and shipment processing; integrated retail platforms and the company website with the ERP workflow.
- Explained the commercial value of the implementation to the business owner.

The original deployment is no longer accessible. I have reconstructed a representative workflow here with assistance from AI development tools; the demo contains new code and fictional data, not original employer assets. It demonstrates the technical approach rather than claiming exact parity with the original system.

## Try it locally

Requires Python 3.10+; no internet, credentials, or containers needed for the CSV workflow.

```sh
python3 -m demo.server
```

Open **http://127.0.0.1:8765**. Import the sample Ozon and Wildberries reports. Approve a shipment, re-import to verify duplicate handling, and try an insufficient-stock order. Resolve the unmatched SKU before shipment. Record a resalable or damaged return and review the movement log.

The localhost-only UI is a learning and portfolio tool, not an authenticated public service. The included PDF adapter reads deliberately synthetic fixture layouts using optional PyMuPDF. Real marketplace export layouts may differ.

[View a read-only HTML preview of the example workflow](docs/demo-preview.html) (download and open locally).

## How the portfolio demo demonstrates the solutions

The reconstruction turns the original workflow into repeatable examples using fictional order and inventory records:

1. **Import an order twice.** The same marketplace order is not created again, protecting against repeated report uploads.
2. **Import an order with an unknown product identifier.** The order waits for SKU mapping rather than modifying the wrong product's stock.
3. **Try to ship more than is available.** The shipment is blocked until the inventory discrepancy is resolved; stock is updated only when a valid shipment is confirmed.
4. **Process a return.** Resalable units return to available stock, while damaged units remain separate.
5. **Create and restore a backup.** A local SQLite snapshot demonstrates the recovery approach without access to the former employer's data.

These safeguards are implemented and tested in this repository. They illustrate the approach to the original business problems, not a claim that every demo feature was deployed in production.

## What this demo implements

| Workflow | Behavior |
|---|---|
| Report ingestion | Separate Ozon/Wildberries-shaped synthetic CSV fixtures; optional PDF parser |
| Normalization | Common order-line model; per-account SKU mapping |
| Duplicate handling | Identical imports are ignored; conflicting duplicates are rejected |
| Inventory review | Blocks unmatched products and insufficient stock |
| Dispatch | Atomic stock updates with a movement ledger; repeat-safe |
| Returns | Resalable and damaged units tracked separately |
| Integration example | Illustrative Dolibarr request plan, no network calls |
| Backup | Consistent local SQLite snapshot, optional GPG encryption |

## Architecture

```mermaid
flowchart LR
    O[Ozon report] --> P[Python parser]
    W[Wildberries reports] --> P
    P --> M[SKU mapping]
    M --> R[Shipment review]
    R --> S[(Local ERP simulation)]
    S --> A[Movement ledger and returns]
```

[Historical architecture and design decisions](docs/architecture.md) · [Optional Podman/Dolibarr lab and backup runbook](docs/runbook.md)

The optional lab uses official Dolibarr and MariaDB container images. It is separate from the demo and has not been run as part of this reconstruction.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

The reconstruction passed 10 automated tests and an end-to-end HTTP workflow check, including import, deduplication, shipment confirmation, rejected stock shortages, SKU mapping, returns, and a restored SQLite snapshot comparison. Container startup, real marketplace APIs and interactive GPG encryption were not tested.

Install PyMuPDF separately only if you want to exercise the optional PDF adapter. Tests automatically skip that case when PyMuPDF is absent.

## Scope and privacy

No real customer, company, supplier, sales, inventory, order or credential data is included. This is not a production-ready ERP connector. Actual Ozon/Wildberries APIs and Dolibarr writes require version-specific validation and authorization. The Dolibarr application itself is a third-party open-source project and is not included or claimed as my own work.

GitHub: https://github.com/Asaad96
