#!/usr/bin/env python3
"""Fetch Nifty 50 NSE quotes and annual balance sheets into static JSON files.

Uses only Python's standard library and keyless Yahoo Finance JSON endpoints so
the GitHub Actions workflow runs quickly with zero third-party dependencies.
"""

from __future__ import annotations

import concurrent.futures
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
STOCKS_PATH = REPO_ROOT / "Tools" / "india-stocks.json"
BALANCE_SHEETS_PATH = REPO_ROOT / "Tools" / "india-balance-sheets.json"

USER_AGENT = "Mozilla/5.0"
YAHOO_HOSTS = ("query1.finance.yahoo.com", "query2.finance.yahoo.com")

# Nifty 50 NSE constituents (Yahoo Finance tickers).
NIFTY_50: list[str] = [
    "ADANIENT.NS",
    "ADANIPORTS.NS",
    "APOLLOHOSP.NS",
    "ASIANPAINT.NS",
    "AXISBANK.NS",
    "BAJAJ-AUTO.NS",
    "BAJFINANCE.NS",
    "BAJAJFINSV.NS",
    "BEL.NS",
    "BHARTIARTL.NS",
    "CIPLA.NS",
    "COALINDIA.NS",
    "DRREDDY.NS",
    "EICHERMOT.NS",
    "ETERNAL.NS",
    "GRASIM.NS",
    "HCLTECH.NS",
    "HDFCBANK.NS",
    "HDFCLIFE.NS",
    "HEROMOTOCO.NS",
    "HINDALCO.NS",
    "HINDUNILVR.NS",
    "ICICIBANK.NS",
    "INDUSINDBK.NS",
    "INFY.NS",
    "ITC.NS",
    "JIOFIN.NS",
    "JSWSTEEL.NS",
    "KOTAKBANK.NS",
    "LT.NS",
    "M&M.NS",
    "MARUTI.NS",
    "NESTLEIND.NS",
    "NTPC.NS",
    "ONGC.NS",
    "POWERGRID.NS",
    "RELIANCE.NS",
    "SBILIFE.NS",
    "SBIN.NS",
    "SHRIRAMFIN.NS",
    "SUNPHARMA.NS",
    "TATACONSUM.NS",
    "TMPV.NS",
    "TATASTEEL.NS",
    "TCS.NS",
    "TECHM.NS",
    "TITAN.NS",
    "TRENT.NS",
    "ULTRACEMCO.NS",
    "WIPRO.NS",
]

# Maps Yahoo fundamentals-timeseries keys -> clean camelCase output keys.
BALANCE_SHEET_FIELDS: dict[str, str] = {
    "annualTotalAssets": "totalAssets",
    "annualTotalLiabilitiesNetMinorityInterest": "totalLiabilities",
    "annualStockholdersEquity": "stockholdersEquity",
    "annualTotalEquityGrossMinorityInterest": "totalEquity",
    "annualCommonStockEquity": "commonStockEquity",
    "annualRetainedEarnings": "retainedEarnings",
    "annualCashAndCashEquivalents": "cashAndCashEquivalents",
    "annualCashCashEquivalentsAndShortTermInvestments": "cashAndShortTermInvestments",
    "annualCurrentAssets": "currentAssets",
    "annualCurrentLiabilities": "currentLiabilities",
    "annualWorkingCapital": "workingCapital",
    "annualTotalNonCurrentAssets": "totalNonCurrentAssets",
    "annualTotalNonCurrentLiabilitiesNetMinorityInterest": "totalNonCurrentLiabilities",
    "annualTotalDebt": "totalDebt",
    "annualNetDebt": "netDebt",
    "annualLongTermDebt": "longTermDebt",
    "annualCurrentDebt": "currentDebt",
    "annualNetPPE": "netPPE",
    "annualGoodwillAndOtherIntangibleAssets": "goodwillAndIntangibles",
    "annualInventory": "inventory",
    "annualAccountsReceivable": "accountsReceivable",
    "annualAccountsPayable": "accountsPayable",
    "annualInvestedCapital": "investedCapital",
    "annualTangibleBookValue": "tangibleBookValue",
    "annualOrdinarySharesNumber": "ordinarySharesNumber",
    "annualShareIssued": "sharesIssued",
}


def fetch_json(path: str, retries: int = 3) -> dict[str, Any]:
    last_err: Exception | None = None
    for attempt in range(retries):
        host = YAHOO_HOSTS[attempt % len(YAHOO_HOSTS)]
        url = f"https://{host}{path}"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            last_err = err
            if err.code in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
        except Exception as err:  # noqa: BLE001
            last_err = err
            if attempt + 1 < retries:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    raise RuntimeError(f"Failed to fetch {path}: {last_err}")


def fetch_quote(symbol: str) -> dict[str, Any] | None:
    encoded = urllib.parse.quote(symbol, safe="")
    data = fetch_json(f"/v8/finance/chart/{encoded}?range=2d&interval=1d")
    results = data.get("chart", {}).get("result") or []
    if not results:
        return None
    entry = results[0]
    meta = entry.get("meta") or {}
    price = meta.get("regularMarketPrice")
    if price is None:
        return None

    prev_close = meta.get("previousClose") or meta.get("chartPreviousClose")
    change = meta.get("fulldayChange")
    if change is None and prev_close is not None:
        change = round(price - prev_close, 2)
    change_pct = meta.get("regularMarketChangePercent")
    if change_pct is None:
        change_pct = meta.get("fulldayChangePercent")
    if change_pct is None and prev_close:
        change_pct = round(((price - prev_close) / prev_close) * 100, 3)

    opens = ((entry.get("indicators") or {}).get("quote") or [{}])[0].get("open") or []
    open_price = next((v for v in reversed(opens) if v is not None), None)

    return {
        "symbol": symbol,
        "name": meta.get("longName") or meta.get("shortName") or symbol,
        "exchange": "NSE",
        "currency": meta.get("currency") or "INR",
        "price": round(float(price), 2),
        "change": round(float(change), 2) if change is not None else None,
        "changePercentage": round(float(change_pct), 2) if change_pct is not None else None,
        "open": round(float(open_price), 2) if open_price is not None else None,
        "previousClose": round(float(prev_close), 2) if prev_close is not None else None,
        "dayLow": round(float(meta["regularMarketDayLow"]), 2) if meta.get("regularMarketDayLow") is not None else None,
        "dayHigh": round(float(meta["regularMarketDayHigh"]), 2) if meta.get("regularMarketDayHigh") is not None else None,
        "yearLow": round(float(meta["fiftyTwoWeekLow"]), 2) if meta.get("fiftyTwoWeekLow") is not None else None,
        "yearHigh": round(float(meta["fiftyTwoWeekHigh"]), 2) if meta.get("fiftyTwoWeekHigh") is not None else None,
        "volume": int(meta["regularMarketVolume"]) if meta.get("regularMarketVolume") is not None else None,
        "marketTime": meta.get("regularMarketTime"),
    }


def fetch_balance_sheet(symbol: str, company_name: str | None = None) -> dict[str, Any] | None:
    encoded = urllib.parse.quote(symbol, safe="")
    now = int(time.time())
    start = now - 3 * 365 * 86400
    types = ",".join(BALANCE_SHEET_FIELDS.keys())
    path = f"/ws/fundamentals-timeseries/v1/finance/timeseries/{encoded}?type={types}&period1={start}&period2={now}"
    data = fetch_json(path)
    results = data.get("timeseries", {}).get("result") or []
    if not results:
        return None

    # Collect per-date snapshots so every metric on the chosen statement matches the same period.
    by_date: dict[str, dict[str, Any]] = {}
    currency = "INR"
    for series in results:
        keys = [k for k in series.keys() if k not in ("meta", "timestamp")]
        if not keys:
            continue
        raw_key = keys[0]
        out_key = BALANCE_SHEET_FIELDS.get(raw_key)
        if not out_key:
            continue
        for point in series.get(raw_key) or []:
            if not isinstance(point, dict):
                continue
            as_of = point.get("asOfDate")
            raw_val = (point.get("reportedValue") or {}).get("raw")
            if not as_of or raw_val is None:
                continue
            if point.get("currencyCode"):
                currency = point["currencyCode"]
            by_date.setdefault(as_of, {})[out_key] = raw_val

    if not by_date:
        return None

    latest_date = max(by_date.keys())
    fields = by_date[latest_date]
    statement: dict[str, Any] = {
        "symbol": symbol,
        "name": company_name or symbol,
        "date": latest_date,
        "reportedCurrency": currency,
    }
    for out_key in BALANCE_SHEET_FIELDS.values():
        if out_key in fields:
            statement[out_key] = fields[out_key]
    return statement


def load_existing(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def write_if_changed(path: Path, payload: dict[str, Any]) -> bool:
    """Write JSON only when data (excluding updatedAt) has actually changed."""
    existing = load_existing(path)
    old_cmp = {k: v for k, v in existing.items() if k != "updatedAt"}
    new_cmp = {k: v for k, v in payload.items() if k != "updatedAt"}
    if old_cmp == new_cmp:
        print(f"Unchanged: {path.relative_to(REPO_ROOT)}")
        return False
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Updated:   {path.relative_to(REPO_ROOT)} ({path.stat().st_size:,} bytes)")
    return True


def fetch_symbol(
    symbol: str,
    prev_sheet: dict[str, Any] | None,
    refresh_sheets: bool,
) -> tuple[str, dict[str, Any] | None, dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    quote: dict[str, Any] | None = None
    sheet: dict[str, Any] | None = None

    try:
        quote = fetch_quote(symbol)
        if not quote:
            errors.append(f"quote empty for {symbol}")
    except Exception as err:  # noqa: BLE001
        errors.append(f"quote failed for {symbol}: {err}")

    if refresh_sheets or not prev_sheet:
        time.sleep(0.1)
        try:
            sheet = fetch_balance_sheet(symbol, quote["name"] if quote else None)
            if not sheet:
                errors.append(f"balance sheet empty for {symbol}")
        except Exception as err:  # noqa: BLE001
            errors.append(f"balance sheet failed for {symbol}: {err}")
    else:
        sheet = prev_sheet
        if quote and quote.get("name"):
            sheet["name"] = quote["name"]

    # Derive market cap from live price * reported ordinary shares when both exist.
    if quote and sheet:
        shares = sheet.get("ordinarySharesNumber") or sheet.get("sharesIssued")
        if shares and quote.get("price"):
            quote["marketCap"] = round(float(quote["price"]) * float(shares))

    time.sleep(0.1)
    return symbol, quote, sheet, errors


def main() -> int:
    prev_stocks_raw = load_existing(STOCKS_PATH).get("stocks") or []
    prev_stocks = {s["symbol"]: s for s in prev_stocks_raw if isinstance(s, dict) and "symbol" in s}
    prev_sheets_doc = load_existing(BALANCE_SHEETS_PATH)
    prev_sheets = prev_sheets_doc.get("statements") or {}

    # Refresh annual balance sheets on Mondays, when forced via --sheets, or when missing.
    force_sheets = "--sheets" in sys.argv[1:]
    refresh_sheets = force_sheets or not prev_sheets or datetime.now(timezone.utc).weekday() == 0

    quotes: dict[str, dict[str, Any]] = {}
    sheets: dict[str, dict[str, Any]] = {}
    fresh_quotes = 0
    fresh_sheets = 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(fetch_symbol, sym, prev_sheets.get(sym), refresh_sheets) for sym in NIFTY_50]
        for fut in concurrent.futures.as_completed(futures):
            sym, quote, sheet, errs = fut.result()
            for msg in errs:
                print(f"WARN: {msg}", file=sys.stderr)
            if quote:
                quotes[sym] = quote
                fresh_quotes += 1
            elif sym in prev_stocks:
                quotes[sym] = prev_stocks[sym]
            if sheet:
                sheets[sym] = sheet
                if refresh_sheets or sym not in prev_sheets:
                    fresh_sheets += 1
            elif sym in prev_sheets:
                sheets[sym] = prev_sheets[sym]

    print(
        f"Fetched {fresh_quotes}/{len(NIFTY_50)} quotes, "
        f"{len(sheets)}/{len(NIFTY_50)} balance sheets ({fresh_sheets} refreshed)."
    )
    if fresh_quotes < 40:
        print("ERROR: Too few fresh quotes fetched; aborting without overwriting snapshots.", file=sys.stderr)
        return 1

    # Sort stocks by marketCap descending (fallback: symbol).
    sorted_stocks = sorted(
        quotes.values(),
        key=lambda s: (-(s.get("marketCap") or 0), s["symbol"]),
    )
    sorted_sheets = {sym: sheets[sym] for sym in sorted(sheets.keys())}

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    stocks_payload = {
        "updatedAt": now_iso,
        "exchange": "NSE",
        "index": "NIFTY 50",
        "currency": "INR",
        "stocks": sorted_stocks,
    }
    sheets_payload = {
        "updatedAt": now_iso,
        "exchange": "NSE",
        "index": "NIFTY 50",
        "currency": "INR",
        "statements": sorted_sheets,
    }

    write_if_changed(STOCKS_PATH, stocks_payload)
    write_if_changed(BALANCE_SHEETS_PATH, sheets_payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
