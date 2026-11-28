#!/usr/bin/env python3
"""Збирає YML-фід для Prom.ua з фіду Dropt.

Для кожного артикулу з feed/arts.txt створює пропозицію з id і vendorCode
`DRT-<артикул>` (той самий код, що у товарів на Prom), ціною за формулою магазину + 40% зверху
та наявністю з Dropt. Результат: feed/prom.xml
"""
import math
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from xml.sax.saxutils import escape

SRC = os.environ.get("DROPT_FEED_URL") or "https://dropt.in.ua/index.php?route=export/prom&markup=0&ids=uniq"
HERE = os.path.dirname(os.path.abspath(__file__))
PREFIX = "DRT-"


EXTRA_MARKUP = float(os.environ.get("EXTRA_MARKUP_PERCENT") or "40")  # додаткова націнка, %


def base_price(drop: float) -> float:
    # формула магазину: (дроп + max(50, 25%)) / 0.853, округлення вгору до 5 грн
    return math.ceil((drop + max(50.0, 0.25 * drop)) / 0.853 / 5) * 5


def shop_price(drop: float) -> int:
    # ціна за формулою магазину + ще 40% зверху, округлення вгору до 1 грн
    return int(math.ceil(base_price(drop) * (1 + EXTRA_MARKUP / 100.0) - 1e-9))


NEW_TARGET = int(os.environ.get("NEW_COUNT", "1365"))


def build_new(root, offers, wanted, now):
    """Фід нових товарів (повні картки) для одноразового імпорту на Prom."""
    fixed_path = os.path.join(HERE, "arts_new.txt")
    picked = []
    if os.path.exists(fixed_path):  # список нових товарів зафіксований при першому запуску
        fixed = open(fixed_path, encoding="utf-8").read().split()
        by_art = {}
        for el in offers:
            a = (el.findtext("vendorCode") or "").strip()
            if a in fixed and (a not in by_art or (el.get("available") == "true" and by_art[a].get("available") != "true")):
                by_art[a] = el
        for a in fixed:
            if a in by_art and by_art[a].findtext("price") is not None:
                picked.append((a, by_art[a], float(by_art[a].findtext("price"))))
    else:
        seen = set(wanted)
        for el in offers:
            art = (el.findtext("vendorCode") or "").strip()
            if not art or art in seen or el.get("available") != "true":
                continue
            if not el.findall("picture") or el.findtext("price") is None:
                continue
            try:
                drop = float(el.findtext("price"))
            except ValueError:
                continue
            seen.add(art)
            picked.append((art, el, drop))
            if len(picked) >= NEW_TARGET:
                break
        with open(fixed_path, "w", encoding="utf-8") as f:
            f.write(" ".join(a for a, _, _ in picked))
    used_cat = {el.findtext("categoryId") for _, el, _ in picked}
    out = [f'<?xml version="1.0" encoding="UTF-8"?>\n<yml_catalog date="{now}">\n<shop>\n<name>OpticStor</name>\n'
           '<company>OpticStor</company>\n<url>https://opticstor.prom.ua/</url>\n'
           '<currencies><currency id="UAH" rate="1"/></currencies>\n<categories>\n']
    for c in root.findall(".//categories/category"):
        if c.get("id") in used_cat:
            out.append(ET.tostring(c, encoding="unicode").strip() + "\n")
    out.append("</categories>\n<offers>\n")
    for art, el, drop in picked:
        code = PREFIX + art
        for tag in ("url", "prices", "quantity_in_stock", "vendorCode", "price", "model"):
            for x in el.findall(tag):
                el.remove(x)
        el.set("id", code)
        el.set("available", el.get("available", "true"))
        ET.SubElement(el, "vendorCode").text = code
        ET.SubElement(el, "price").text = str(shop_price(drop))
        ET.SubElement(el, "quantity_in_stock").text = "1"
        out.append(ET.tostring(el, encoding="unicode").strip() + "\n")
    out.append("</offers>\n</shop>\n</yml_catalog>\n")
    with open(os.path.join(HERE, "new.xml"), "w", encoding="utf-8") as f:
        f.write("".join(out))
    print(f"Нових товарів для імпорту: {len(picked)}")
    return [(a, drop, el) for a, el, drop in picked]


def main() -> int:
    arts = open(os.path.join(HERE, "arts.txt"), encoding="utf-8").read().split()
    wanted = set(arts)
    req = urllib.request.Request(SRC, headers={"User-Agent": "opticstor-feed/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = r.read()
    found = {}
    root = ET.fromstring(data)
    offers = root.findall(".//offer")
    for el in offers:
        art = (el.findtext("vendorCode") or "").strip()
        if art in wanted:
            try:
                price = float(el.findtext("price"))
            except (TypeError, ValueError):
                continue
            qty = el.findtext("quantity_in_stock")
            avail = el.get("available", "true") == "true"
            if qty is not None and qty.strip().isdigit() and int(qty) <= 0:
                avail = False
            if art not in found or (avail and not found[art][1]):
                found[art] = (price, avail, qty)
    if len(found) < len(wanted) * 0.5:
        print(f"Підозріло мало товарів у фіді Dropt: {len(found)} з {len(wanted)}", file=sys.stderr)
        return 1
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    # Старі товари (додані вручну) Prom не може зіставити з фідом і створює дублі,
    # тому в фід оновлення входять лише товари, створені самим фідом.
    arts = []
    names = {}
    for a, drop, el in build_new(root, offers, wanted, now):
        arts.append(a)
        found[a] = (drop, el.get("available") == "true", "1")
        names[a] = (el.findtext("name_ua") or el.findtext("name") or PREFIX + a).strip()
    out = [f'<?xml version="1.0" encoding="UTF-8"?>\n<yml_catalog date="{now}">\n<shop>\n'
           '<name>OpticStor</name>\n<company>OpticStor</company>\n<url>https://opticstor.prom.ua/</url>\n'
           '<currencies><currency id="UAH" rate="1"/></currencies>\n'
           '<categories><category id="1">Товари</category></categories>\n<offers>\n']
    for art in arts:
        code = PREFIX + art
        if art in found:
            price, avail, qty = found[art]
            p = shop_price(price)
            av = "true" if avail else "false"
            q = qty if (avail and qty and qty.strip().isdigit()) else ("1" if avail else "0")
            out.append(f'<offer id="{code}" available="{av}"><price>{p}</price><currencyId>UAH</currencyId>'
                       f'<categoryId>1</categoryId><vendorCode>{code}</vendorCode>'
                       f'<quantity_in_stock>{q}</quantity_in_stock><name>{escape(names.get(art, code))}</name></offer>\n')
        else:  # товару немає у фіді постачальника — позначаємо «немає в наявності»
            out.append(f'<offer id="{code}" available="false"><price>9999</price><currencyId>UAH</currencyId>'
                       f'<categoryId>1</categoryId><vendorCode>{code}</vendorCode>'
                       f'<quantity_in_stock>0</quantity_in_stock><name>{escape(code)}</name></offer>\n')
    out.append("</offers>\n</shop>\n</yml_catalog>\n")
    with open(os.path.join(HERE, "prom.xml"), "w", encoding="utf-8") as f:
        f.write("".join(out))
    print(f"Готово: {len(found)} з {len(arts)} артикулів знайдено у Dropt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
