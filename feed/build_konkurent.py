#!/usr/bin/env python3
"""Feed for Konkurent Optical items (SKU KO-...).
Price = supplier wholesale price (max over available variants) + markup, markup 500..800 UAH growing with the
wholesale price (cheap -> 500, expensive -> 800), rounded to 5 UAH. Recomputed on every run, so when the
supplier changes wholesale prices the markup is kept. Availability comes from the supplier feed
(env KONKURENT_FEED_URL): a card is available if at least one variant (same group_id) is available.
feed/konkurent_items.csv holds last known wholesale price (opt) used when the supplier feed is unreachable."""
import csv, os, re, sys, urllib.request
from xml.sax.saxutils import escape
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "konkurent_items.csv")
OUT = os.path.join(HERE, "konkurent.xml")
STATE = os.path.join(HERE, "konkurent_state.csv")

LO, HI, M_MIN, M_MAX = 30.0, 170.0, 500.0, 800.0

def retail(opt):
    t = min(1.0, max(0.0, (opt - LO) / (HI - LO)))
    return int(round((opt + M_MIN + (M_MAX - M_MIN) * t) / 5.0)) * 5

def live_availability(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; OpticStorFeed/1.0)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        xml = r.read().decode("utf-8", "ignore")
    res, opt = {}, {}
    for m in re.finditer(r"<offer\b([^>]*)>(.*?)</offer>", xml, re.S):
        a, body = m.group(1), m.group(2)
        g = re.search(r'group_id="(\d+)"', a)
        av = re.search(r'available="(\w+)"', a)
        pr = re.search(r"<price>([\d.,]+)</price>", body)
        if g and av:
            gid = g.group(1); ok = av.group(1) == "true"
            res[gid] = res.get(gid, False) or ok
            if pr and ok:
                opt[gid] = max(opt.get(gid, 0.0), float(pr.group(1).replace(",", ".")))
    return res, opt

def main():
    items = list(csv.DictReader(open(SRC, encoding="utf8")))
    prev = {}
    if os.path.exists(STATE):
        prev = {r["gid"]: r["avail"] == "1" for r in csv.DictReader(open(STATE, encoding="utf8"))}
    live, lopt = {}, {}
    url = os.environ.get("KONKURENT_FEED_URL", "").strip()
    if url:
        try:
            live, lopt = live_availability(url)
            print(f"supplier offers groups: {len(live)}")
        except Exception as e:
            print("supplier feed failed:", e)
    if live and sum(i["gid"] in live for i in items) < 0.7 * len(items):
        print("too few items matched - keeping previous availability"); live, lopt = {}, {}
    rows = []
    for i in items:
        o = lopt.get(i["gid"]) or float(i["opt"])
        i["opt"] = str(int(o)); i["price"] = str(retail(o))
        av = live.get(i["gid"], prev.get(i["gid"], True)) if live else prev.get(i["gid"], True)
        rows.append((i, av))
    with open(OUT, "w", encoding="utf8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<shop><catalog><category id="1">Товари</category></catalog><items>\n')
        for i, av in rows:
            f.write(f'<item id="{i["gid"]}" selling_type="r" available="{"true" if av else "false"}"><categoryId>1</categoryId><vendorCode>{escape(i["sku"])}</vendorCode><priceuah>{i["price"]}</priceuah></item>\n')
        f.write('</items></shop>\n')
    with open(SRC, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=["gid", "sku", "price", "opt"]); w.writeheader()
        for i, _ in rows: w.writerow({k: i[k] for k in ("gid", "sku", "price", "opt")})
    with open(STATE, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f); w.writerow(["gid", "avail"])
        for i, av in rows: w.writerow([i["gid"], "1" if av else "0"])
    print(f"written {len(rows)} items, available {sum(av for _, av in rows)}")

if __name__ == "__main__":
    main()
