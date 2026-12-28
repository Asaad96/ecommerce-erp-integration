"""Consistent SQLite demo backup, optionally encrypted locally via GPG.
No uploads, no network requests, no automatic deletion.
"""
import argparse
import os
import sqlite3
import subprocess
import tempfile
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database",type=Path)
    parser.add_argument("destination",type=Path)
    parser.add_argument("--encrypt",action="store_true",help="GPG prompts for passphrase")
    args=parser.parse_args()
    if not args.database.is_file():
        parser.error("Database not found")
    if args.destination.exists():
        parser.error("Destination already exists")
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        snapshot=Path(temp)/"snapshot.sqlite3"
        source=sqlite3.connect(args.database.resolve().as_uri()+"?mode=ro",uri=True)
        target=sqlite3.connect(snapshot)
        try:
            source.backup(target)
            if target.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                raise RuntimeError("Backup integrity check failed")
        finally:
            target.close();source.close()
        if args.encrypt:
            subprocess.run(["gpg","--symmetric","--cipher-algo","AES256","--output",str(args.destination),str(snapshot)],check=True)
            args.destination.chmod(0o600)
        else:
            with args.destination.open("xb") as file:
                os.fchmod(file.fileno(),0o600)
                file.write(snapshot.read_bytes())
    print("Snapshot saved:",args.destination)
if __name__=="__main__":main()
