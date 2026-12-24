#!/usr/bin/env python3
"""Check an event brief. Exit code 1 if any ERROR."""
import sys, datetime as dt
from collections import defaultdict
import yaml

def day(v):
    return v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v))

def check(b):
    err, warn = [], []
    for k in ("brand","retailer","objective","store","address","start_date","end_date","fx_vnd_per_krw","backup_fee_pct","vat_pct"):
        if b.get(k) in (None, ""): err.append(f"missing {k}")
    if err: return err, warn
    s, e = day(b["start_date"]), day(b["end_date"])
    if e < s: return ["end_date is before start_date"], warn
    days = [s + dt.timedelta(i) for i in range((e - s).days + 1)]
    if len(days) != 3 or s.weekday() != 4: warn.append(f"not the usual Fri-Sun: {s:%a %d.%m} to {e:%a %d.%m}")

    stock, tester = defaultdict(int), defaultdict(int)
    for g in b.get("gifts") or []:
        if not g.get("sku") or g.get("qty") is None or g.get("cost") is None:
            err.append(f"gift needs sku, qty, cost: {g.get('name')}"); continue
        (tester if g.get("type") == "tester" else stock)[g["sku"]] += g["qty"]
        if g["sku"] == "TBU": warn.append(f"SKU still TBU: {g.get('name')}")

    need = defaultdict(int)
    for m in b.get("mechanics") or []:
        for x in m.get("gifts") or []:
            if x["sku"] not in stock:
                err.append(f"{m['name']}: {x['sku']} is not in the GWP list"); continue
            if m.get("cap_per_day"): need[x["sku"]] += m["cap_per_day"] * len(days) * x["qty"]
        if not m.get("cap_per_day"): warn.append(f"{m['name']}: no daily cap, demand not checked")
    for sku, n in need.items():
        if n > stock[sku]: err.append(f"{sku}: capped offers need {n}, GWP stock is {stock[sku]}")

    seen = set()
    for p in b.get("posts") or []:
        t = p["type"]; seen.add(t)
        if not p.get("date"): err.append(f"post {t}: no date"); continue
        d = day(p["date"])
        if t == "recap":
            if d <= e: err.append(f"recap dated {d}, before the event ends")
        elif d >= s: err.append(f"post {t} dated {d}, not before day 1 ({s})")
        if t == "remind_d2" and (s - d).days != 2: warn.append(f"remind_d2 is D-{(s-d).days}")
        if t == "remind_d1" and (s - d).days != 1: warn.append(f"remind_d1 is D-{(s-d).days}")
    for t in ("announcement","remind_d2","remind_d1","recap"):
        if t not in seen: warn.append(f"no {t} post")

    covered = {day(p["date"]) for p in b.get("pic") or [] if p.get("date")}
    for d in days:
        if d not in covered: err.append(f"no PIC on {d}")
    for text in b.get("copy_texts") or []:
        for w in b.get("forbidden_words") or []:
            if w.lower() in text.lower(): err.append(f"copy mentions '{w}': {text[:70]}")
    if not b.get("forecast_revenue_vnd"): warn.append("no sales forecast, cost-to-revenue unknown")
    return err, warn

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit("usage: validate_event.py brief.yaml")
    with open(sys.argv[1], encoding="utf-8") as f: err, warn = check(yaml.safe_load(f))
    for m in err: print("ERROR ", m)
    for m in warn: print("WARN  ", m)
    print(f"{len(err)} errors, {len(warn)} warnings")
    sys.exit(1 if err else 0)
