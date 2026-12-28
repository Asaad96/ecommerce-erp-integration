# Architecture and design notes

## Historical implementation (business case)
On a company-owned Fedora computer, Asaad Baz configured Dolibarr ERP/CRM and MariaDB using Podman. The work included container networking, port configuration, application logs, inventory workflow and encrypted off-device backups. A Python order manager supported marketplace-specific report parsing and SKU mapping before shipment processing. Archived development versions contain separate parsing, mapping, review, shipment and stock-safety modules. The original deployed server is no longer available to the author; this repository is not an export or a copy of that production installation.

```mermaid
flowchart LR
    O[Ozon reports] --> P[Python order manager]
    W[Wildberries reports] --> P
    P --> M[SKU mapping and review]
    M --> E[Dolibarr REST API]
    subgraph Fedora host
      E --> D[(MariaDB)]
      E --> F[Persistent documents]
      P
    end
    D --> B[Encrypted off-device backup]
    F --> B
```

## Independent portable demo
The demo replaces the live ERP with a small SQLite transactional model. This allows employers to try the workflow without marketplace credentials or Docker. The optional deployment folder is a separate lab configuration, not a connection to the demo.

```mermaid
flowchart LR
    S[Synthetic CSV or PDF fixture] --> A[Source-specific parser]
    A --> N[Normalized order lines]
    N --> R[Review and alias matching]
    R --> V{Stock sufficient?}
    V -->|No| Q[Pending: resolve discrepancy]
    V -->|Yes| T[Atomic shipment transaction]
    T --> DB[(SQLite: stock and movement ledger)]
    DB --> U[Return classification]
```

### Invariants
- A marketplace/account/order reference identifies an order; duplicate reports do not create new orders.
- Conflicting duplicate data is rejected, not silently overwritten.
- SKU aliases are scoped by marketplace and account.
- Stock is never reduced until shipment confirmation. All order lines are validated as one atomic transaction.
- Multiple aliases pointing to one product are aggregated before stock validation.
- A shipped order cannot be applied twice.
- Resalable returns restore available stock; damaged returns are counted separately.
- A return cannot exceed shipped units; repeated return references are idempotent.
- The API request preview is illustrative and cannot send requests.

### Production follow-up
Real deployment requires platform-specific contracts and authentication, API schema verification against the installed Dolibarr version, role-based access, TLS, durable synchronization, retry and reconciliation rules, encrypted off-device backup retention, and a tested disaster-recovery procedure. This repo does not prove that these production properties were tested against current services.
