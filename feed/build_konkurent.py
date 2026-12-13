#!/usr/bin/env python3
"""Feed for Konkurent Optical items (SKU KO-...). Prices are FIXED (feed/konkurent_items.csv:
our retail prices 500-1000 UAH). Availability is read from the supplier feed (env KONKURENT_FEED_URL):
a card is available if at least one of its variants (same group_id) is available."""
import csv, os, re, sys, urllib.request
from xml.sax.saxutils import escape
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "konkurent_items.csv")
OUT = os.path.join(HERE, "konkurent.xml")
STATE = os.path.join(HERE, "konkurent_state.csv")

def live_availability(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; OpticStorFeed/1.0)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        xml = r.read().decode("utf-8", "ignore")
    res = {}
    for m in re.finditer(r"<offer\b([^>]*)>", xml):
        a = m.group(1)
        g = re.search(r'group_id="(\d+)"', a)
        av = re.search(r'available="(\w+)"', a)
        if g and av:
            res[g.group(1)] = res.get(g.group(1), False) or av.group(1) == "true"
    return res

def main():
    items = list(csv.DictReader(open(SRC, encoding="utf8")))
    prev = {}
    if os.path.exists(STATE):
        prev = {r["gid"]: r["avail"] == "1" for r in csv.DictReader(open(STATE, encoding="utf8"))}
    live = {}
    url = os.environ.get("KONKURENT_FEED_URL", "").strip()
    if url:
        try:
            live = live_availability(url)
            print(f"supplier offers groups: {len(live)}")
        except Exception as e:
            print("supplier feed failed:", e)
    if live and sum(i["gid"] in live for i in items) < 0.7 * len(items):
        print("too few items matched - keeping previous availability"); live = {}
    rows = []
    for i in items:
        av = live.get(i["gid"], prev.get(i["gid"], True)) if live else prev.get(i["gid"], True)
        rows.append((i, av))
    with open(OUT, "w", encoding="utf8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<shop><catalog><category id="1">Товари</category></catalog><items>\n')
        for i, av in rows:
            f.write(f'<item id="{i["gid"]}" selling_type="r" available="{"true" if av else "false"}"><categoryId>1</categoryId><vendorCode>{escape(i["sku"])}</vendorCode><priceuah>{i["price"]}</priceuah></item>\n')
        f.write('</items></shop>\n')
    with open(STATE, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f); w.writerow(["gid", "avail"])
        for i, av in rows: w.writerow([i["gid"], "1" if av else "0"])
    print(f"written {len(rows)} items, available {sum(av for _, av in rows)}")

if __name__ == "__main__":
    main()
