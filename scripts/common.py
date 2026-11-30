"""Shared helpers: config, DRY_RUN, logging, HTTP with retries."""
import datetime as _dt
import json
import os
import pathlib
import sys
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SECRETS = ROOT / ".secrets"
LOGS = DATA / "logs"


def load_dotenv():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


load_dotenv()


def dry_run() -> bool:
    """DRY_RUN defaults to TRUE. Only an explicit 'false' turns it off."""
    return os.environ.get("DRY_RUN", "true").strip().lower() not in ("false", "0", "no")


def config() -> dict:
    return json.loads((DATA / "config.json").read_text())


def save_config(cfg: dict):
    (DATA / "config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")


def today() -> str:
    return _dt.date.today().isoformat()


def log(event: str, **fields):
    """Append one JSON line to data/logs/YYYY-MM-DD.jsonl. Never pass secrets here."""
    LOGS.mkdir(parents=True, exist_ok=True)
    rec = {"ts": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
           "dry_run": dry_run(), "event": event, **fields}
    with open(LOGS / f"{today()}.jsonl", "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def would(action: str, **fields):
    """Record a write that was skipped because of DRY_RUN."""
    return log("DRY_RUN_SKIPPED", action=action, **fields)


def out(obj):
    """Print compact JSON for the calling agent."""
    print(json.dumps(obj, indent=1, ensure_ascii=False, default=str))


def request(method, url, retries=4, **kw):
    kw.setdefault("timeout", 120)
    for i in range(retries):
        try:
            r = requests.request(method, url, **kw)
        except requests.RequestException as e:
            if i == retries - 1:
                raise
            time.sleep(2 ** i)
            continue
        if r.status_code in (429, 500, 502, 503, 504) and i < retries - 1:
            time.sleep(int(r.headers.get("Retry-After", 2 ** i)))
            continue
        return r
    return r


def die(msg, **fields):
    log("ERROR", message=msg, **fields)
    out({"error": msg, **fields})
    sys.exit(1)
