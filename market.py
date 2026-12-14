"""Public-edition adapters for TWSE MIS and STOCK_DAY. All times are Taipei."""

import json
import math
import re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

TW = timezone(timedelta(hours=8))
MIS = "https://mis.twse.com.tw/stock/api/getStockInfo.jsp"
DAY = "https://www.twse.com.tw/exchangeReport/STOCK_DAY"


def symbols(text):
    keys = []
    for value in text.lower().split(","):
        value = value.strip()
        if not re.fullmatch(r"(?:(?:otc|tse)_)?[0-9]{4,6}[a-z]?", value):
            raise ValueError("Expected 2330,tse_0050,otc_6488")
        keys.append(value if "_" in value else "tse_" + value)
    if len(keys) > 20:
        raise ValueError("Maximum 20 symbols")
    return list(dict.fromkeys(keys))


def fetch(url, **query):
    req = Request(
        url + "?" + urlencode(query), headers={"User-Agent": "Taiwan-Stock-AI/1.0"}
    )
    with urlopen(req, timeout=12) as response:
        return json.load(response)


def positive(value):
    try:
        n = float(str(value).replace(",", ""))
        return n if math.isfinite(n) and n > 0 else None
    except ValueError:
        return None


def book(prices, sizes):
    levels = []
    qty = str(sizes).split("_")
    for i, p in enumerate(str(prices).split("_")[:5]):
        if positive(p):
            levels.append([positive(p), positive(qty[i]) if i < len(qty) else None])
    return levels


def quote(raw, now):
    ts = datetime.strptime(raw["d"] + " " + raw["t"], "%Y%m%d %H:%M:%S").replace(
        tzinfo=TW
    )
    age = (now - ts).total_seconds()
    regular = age >= 0 and "09:00:00" <= raw["t"] <= "13:30:00"
    last = positive(raw.get("z")) if regular else None
    ref = positive(raw.get("y"))
    if not last:
        status = "missing"
    elif ts.date() != now.date() or now.strftime("%H:%M") >= "13:30":
        status = "archive"
    else:
        status = "recent" if age <= 90 else "stale"
    return {
        "symbol": raw["ex"] + "_" + raw["c"],
        "name": raw.get("n", ""),
        "time": ts.isoformat(),
        "status": status,
        "last": last,
        "ref": ref,
        "pct": round(100 * (last - ref) / ref, 2) if last and ref else None,
        "open": positive(raw.get("o")),
        "high": positive(raw.get("h")),
        "low": positive(raw.get("l")),
        "lots": positive(raw.get("v")),
        "bids": book(raw.get("b"), raw.get("g")),
        "asks": book(raw.get("a"), raw.get("f")),
    }


def collect(keys):
    data = fetch(MIS, ex_ch="|".join(k + ".tw" for k in keys), json=1, delay=0)
    now = datetime.now(TW)
    found = {}
    for raw in data.get("msgArray", []):
        try:
            item = quote(raw, now)
        except (ValueError, KeyError, TypeError):
            continue
        found[item["symbol"]] = item
    if not found.keys() & set(keys):
        raise ValueError("No quotes returned")
    return {
        "fetched": now.isoformat(timespec="seconds"),
        "quotes": [
            found.get(k, {"symbol": k, "status": "missing", "last": None}) for k in keys
        ],
    }


def daily(rows):
    for row in rows:
        y, m, d = map(int, row[0].split("/"))
        yield {
            "date": date(y + 1911, m, d).isoformat(),
            "shares": positive(row[1]),
            "open": positive(row[3]),
            "high": positive(row[4]),
            "low": positive(row[5]),
            "close": positive(row[6]),
        }


def history(key, month):
    if not key.startswith("tse_") or not re.fullmatch(r"[0-9]{6}", month):
        raise ValueError("STOCK_DAY: use a listed symbol and YYYYMM")
    datetime.strptime(month, "%Y%m")
    response = fetch(DAY, stockNo=key[4:], date=month + "01", response="json")
    if response.get("stat") != "OK" or not response.get("data"):
        raise ValueError("No daily data")
    return list(daily(response["data"]))
