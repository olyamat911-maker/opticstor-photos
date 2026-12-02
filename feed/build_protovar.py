#!/usr/bin/env python3
"""Availability feed for Protovar items. Prices are FIXED (taken from feed/protovar_items.csv,
supplier price +50%), availability is read from the public product page (every run)."""
import csv, os, re, sys, time, urllib.request, concurrent.futures as cf
from xml.sax.saxutils import escape
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "protovar_items.csv")
OUT = os.path.join(HERE, "protovar.xml")
STATE = os.path.join(HERE, "protovar_state.csv")   # last known availability
UA = "Mozilla/5.0 (compatible; OpticStorFeed/1.0)"

def fetch(pid):
    for attempt in range(3):
        try:
            req = urllib.request.Request(f"https://protovar.com.ua/p/{pid}", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=25) as r:
                html = r.read().decode("utf-8", "ignore")
            m = re.search(r'"availability"\s*:\s*"https?://schema.org/(\w+)"', html)
            if m:
                return pid, m.group(1).lower() in ("instock", "limitedavailability", "onlineonly")
            if re.search(r"Немає в наявності|Нема в наявності|Закінчився|Очікується", html, re.I):
                return pid, False
            if re.search(r"В наявності", html, re.I):
                return pid, True
            return pid, None
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return pid, False
        except Exception:
            pass
        time.sleep(1.5 * (attempt + 1))
    return pid, None

def main():
    items = list(csv.DictReader(open(SRC, encoding="utf8")))
    prev = {}
    if os.path.exists(STATE):
        prev = {r["id"]: r["avail"] == "1" for r in csv.DictReader(open(STATE, encoding="utf8"))}
    res = {}
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        for pid, av in ex.map(fetch, [i["id"] for i in items]):
            res[pid] = av
            time.sleep(0.05)
    ok = sum(v is not None for v in res.values())
    print(f"checked {ok}/{len(items)}")
    if ok < 0.7 * len(items):
        print("too many failures - keeping previous feed"); sys.exit(1)
    rows = []
    for i in items:
        av = res[i["id"]]
        if av is None: av = prev.get(i["id"], True)
        rows.append((i, av))
    with open(OUT, "w", encoding="utf8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<shop><catalog><category id="1">Товари</category></catalog><items>\n')
        for i, av in rows:
            f.write(f'<item id="PV-{i["id"]}" selling_type="r" available="{"true" if av else "false"}"><categoryId>1</categoryId><vendorCode>{escape(i["code"])}</vendorCode><priceuah>{i["price"]}</priceuah></item>\n')
        f.write('</items></shop>\n')
    with open(STATE, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f); w.writerow(["id", "avail"])
        for i, av in rows: w.writerow([i["id"], "1" if av else "0"])
    print("available:", sum(a for _, a in rows), "of", len(rows))

main()
