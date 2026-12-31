#!/usr/bin/env python3
"""Fetch latest USD-base FX rates from Frankfurter into Tools/fx-rates.json."""

from __future__ import annotations

import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API_URL = "https://api.frankfurter.dev/v1/latest?from=USD"
OUT_PATH = Path(__file__).resolve().parents[2] / "Tools" / "fx-rates.json"
USER_AGENT = "kushagrakarira.github.io fx-rates snapshot"


def main() -> int:
    req = urllib.request.Request(API_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = json.loads(resp.read().decode("utf-8"))

    date = raw.get("date")
    rates = raw.get("rates")
    if not isinstance(date, str) or not isinstance(rates, dict) or "INR" not in rates:
        print("Unexpected Frankfurter response; keeping existing snapshot.", file=sys.stderr)
        return 1

    normalized_rates = {"USD": 1.0}
    for code in sorted(rates):
        val = rates[code]
        if isinstance(val, (int, float)) and val > 0:
            normalized_rates[str(code).upper()] = val

    if OUT_PATH.exists():
        try:
            existing = json.loads(OUT_PATH.read_text(encoding="utf-8"))
            if existing.get("date") == date and existing.get("rates") == normalized_rates:
                print(f"FX rates already up to date ({date}).")
                return 0
        except (OSError, json.JSONDecodeError):
            pass

    payload = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "date": date,
        "base": "USD",
        "rates": normalized_rates,
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(normalized_rates)} FX rates ({date}) to {OUT_PATH}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
