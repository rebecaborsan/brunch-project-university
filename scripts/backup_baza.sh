#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
python3 - "$@" <<'PY'
from configparser import ConfigParser
from datetime import datetime
import os
from pathlib import Path
import subprocess
import sys

config = ConfigParser()
config.read("database.ini")
baza = config["database"]
destinatie = Path(sys.argv[1] if len(sys.argv) > 1 else f"backup/brunch-{datetime.now():%Y%m%d-%H%M%S}.sql")
destinatie.parent.mkdir(parents=True, exist_ok=True)
with destinatie.open("xb") as fisier:
    try:
        subprocess.run(
            ["pg_dump", "--data-only", "--inserts", "--no-owner", "--no-privileges",
             "-h", baza["host"], "-p", baza["port"], "-U", baza["user"], baza["name"]],
            env={**os.environ, "PGPASSWORD": baza["password"]},
            stdout=fisier,
            check=True,
        )
    except BaseException:
        destinatie.unlink()
        raise
print(destinatie)
PY
