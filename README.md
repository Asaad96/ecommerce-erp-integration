# Marketplace ERP Integration | Portfolio Demo

**Asaad M. Baz · E-commerce operations × systems integration**

A runnable, independent reconstruction of an order-management workflow inspired by a real ERP implementation I worked on. It uses synthetic data only. It is not the former employer's production code, server backup, or an active marketplace connection.

## Business problem

Managing orders from Ozon and multiple Wildberries accounts required consistent product identification, visibility into available stock, and a review step before dispatch. Returns needed to be classified as resalable or damaged. A centralized ERP reduced fragmented manual work and made inventory operations easier to track.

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
