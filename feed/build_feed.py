#!/usr/bin/env python3
"""Збирає YML-фід для Prom.ua з фіду Dropt.

Для кожного артикулу з feed/arts.txt створює пропозицію з id і vendorCode
`DRT-<артикул>` (той самий код, що у товарів на Prom), ціною за формулою
магазину та наявністю з Dropt. Результат: feed/prom.xml
"""
import math
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from xml.sax.saxutils import escape

SRC = os.environ.get("DROPT_FEED_URL") or "https://dropt.in.ua/index.php?route=export/prom&markup=0"
HERE = os.path.dirname(os.path.abspath(__file__))
PREFIX = "DRT-"


def shop_price(drop: float) -> int:
    # (дроп + max(50, 25%)) / 0.853, округлення вгору до 5 грн
    return int(math.ceil((drop + max(50.0, 0.25 * drop)) / 0.853 / 5) * 5)


def main() -> int:
    arts = open(os.path.join(HERE, "arts.txt"), encoding="utf-8").read().split()
    wanted = set(arts)
    req = urllib.request.Request(SRC, headers={"User-Agent": "opticstor-feed/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = r.read()
    found = {}
    for _, el in ET.iterparse(__import__("io").BytesIO(data), events=("end",)):
        if el.tag != "offer":
            continue
        art = (el.findtext("vendorCode") or "").strip()
        if art in wanted:
            try:
                price = float(el.findtext("price"))
            except (TypeError, ValueError):
                el.clear()
                continue
            qty = el.findtext("quantity_in_stock")
            avail = el.get("available", "true") == "true"
            if qty is not None and qty.strip().isdigit() and int(qty) <= 0:
                avail = False
            found[art] = (price, avail, qty)
        el.clear()
    if len(found) < len(wanted) * 0.5:
        print(f"Підозріло мало товарів у фіді Dropt: {len(found)} з {len(wanted)}", file=sys.stderr)
        return 1
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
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
                       f'<quantity_in_stock>{q}</quantity_in_stock><name>{escape(code)}</name></offer>\n')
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
