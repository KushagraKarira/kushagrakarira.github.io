#!/usr/bin/env python3
"""Fetch official METAR/TAF JSON from aviationweather.gov into Tools/metar.json."""

from __future__ import annotations

import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

STATIONS = [
    # India
    "VAUD", "VAAH", "VIJP", "VIDP", "VABB", "VAPO", "VOBL", "VOHS", "VOMM", "VECC",
    # Major global hubs
    "KJFK", "KIAD", "KORD", "EGLL", "LFPG", "OMDB", "WSSS", "UUEE", "ZBAA", "RJTT", "YSSY",
]

BASE_URL = "https://aviationweather.gov/api/data"
OUT_PATH = Path(__file__).resolve().parents[2] / "Tools" / "metar.json"
USER_AGENT = "kushagrakarira.github.io metar snapshot"


def fetch_json(endpoint: str) -> list[dict]:
    ids = ",".join(STATIONS)
    url = f"{BASE_URL}/{endpoint}?ids={ids}&format=json"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data if isinstance(data, list) else []


def main() -> int:
    metars = fetch_json("metar")
    try:
        tafs = fetch_json("taf")
    except Exception as exc:
        print(f"Warning: TAF fetch failed ({exc}); keeping METAR data only.", file=sys.stderr)
        tafs = []

    if not metars:
        print("No METAR rows returned; keeping existing snapshot.", file=sys.stderr)
        return 1

    taf_by_icao: dict[str, dict] = {}
    for row in tafs:
        icao = str(row.get("icaoId") or "").upper()
        raw_taf = row.get("rawTAF") or row.get("rawTaf")
        if icao and isinstance(raw_taf, str) and raw_taf.strip():
            taf_by_icao[icao] = row

    stations: dict[str, dict] = {}
    for row in metars:
        icao = str(row.get("icaoId") or "").upper()
        raw_ob = row.get("rawOb")
        if not icao or not isinstance(raw_ob, str) or not raw_ob.strip():
            continue
        entry: dict = {"rawOb": raw_ob.strip()}
        taf = taf_by_icao.get(icao)
        if taf:
            raw_taf = (taf.get("rawTAF") or taf.get("rawTaf") or "").strip()
            if raw_taf:
                entry["rawTaf"] = raw_taf
        for src, dst in (
            ("obsTime", "obsTime"),
            ("reportTime", "reportTime"),
            ("fltCat", "fltCat"),
            ("temp", "temp"),
            ("dewp", "dewp"),
            ("wdir", "wdir"),
            ("wspd", "wspd"),
            ("wgst", "wgst"),
            ("visib", "visib"),
            ("altim", "altim"),
            ("elev", "elev"),
            ("wxString", "wxString"),
        ):
            val = row.get(src)
            if val is not None and val != "":
                entry[dst] = val
        stations[icao] = entry

    # Keep any station that returned a TAF even if its METAR was missing.
    for icao, taf in taf_by_icao.items():
        if icao not in stations:
            raw_taf = (taf.get("rawTAF") or taf.get("rawTaf") or "").strip()
            if raw_taf:
                stations[icao] = {"rawTaf": raw_taf}

    ordered = {k: stations[k] for k in sorted(stations)}

    if OUT_PATH.exists():
        try:
            existing = json.loads(OUT_PATH.read_text(encoding="utf-8"))
            if existing.get("stations") == ordered:
                print(f"METAR/TAF snapshot already up to date ({len(ordered)} stations).")
                return 0
        except (OSError, json.JSONDecodeError):
            pass

    payload = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "stations": ordered,
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(ordered)} METAR/TAF stations to {OUT_PATH}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
