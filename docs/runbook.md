# Optional local ERP lab

The core demo requires only Python. The separate container lab illustrates the historic deployment approach; it was not started in the environment where the demo was built.

1. Install a supported Podman and Compose provider or Docker Compose.
2. Copy `deployment/.env.example` to `deployment/.env`; choose a supported official Dolibarr image tag and fill all three passwords with unique lab values.
3. From `deployment/`, run `podman compose config` to inspect the configuration, then `podman compose up -d` (or use `docker compose`).
4. Open http://localhost:8080 after startup. Enable the REST API module only if needed. Create a least-privilege lab user and an API key. Never reuse business credentials.
5. The local API explorer is at `/api/index.php/explorer`. Validate stock movement input fields against this installed version before attempting any write. The shipped Python demo has no network client.
6. View logs with `podman compose logs`. Stop with `podman compose down` without `-v` if you want to preserve persistent data.

Official references:
- [Dolibarr container image documentation](https://github.com/Dolibarr/dolibarr-docker)
- [Dolibarr REST API developer guide](https://wiki.dolibarr.org/index.php?title=Module_Web_Services_API_REST)

## Backup workflow

Demonstrate a consistent SQLite snapshot separately:

```sh
python3 scripts/backup_demo.py data/demo.sqlite3 backups/demo.sqlite3
python3 scripts/backup_demo.py data/demo.sqlite3 backups/demo.sqlite3.gpg --encrypt
```

The second command requires GnuPG and prompts for a passphrase. Store a copy off-device only in an authorized account. To test restore, decrypt into a fresh path with GnuPG, then use that path with `python3 -m demo.server --db restored.sqlite3 --port 8766`. Never overwrite the working database during a restoration drill.

A live Dolibarr backup must include a consistent MariaDB dump and persistent documents/custom modules, not just a container image; use lab-only data to test recovery. The historical project used encrypted periodic Google Drive backups; this independent demo does not connect to that account.
