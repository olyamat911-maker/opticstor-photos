#!/usr/bin/env python3
"""Збирає YML-фід для Prom.ua з фіду постачальника Pyramex.

Для кожної пропозиції бере артикул (vendorCode), ціну постачальника (price) та наявність (available),
додає до ціни націнку +20% (округлення до гривні) і прибирає старі ціни/знижки (oldprice).
Результат: feed/pyramex.xml. Prom підтягує його раз на 4 години (тільки оновлення цін і наявності).
"""
import re
import os
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from xml.sax.saxutils import escape

HERE0 = os.path.dirname(os.path.abspath(__file__))
_url_file = os.path.join(HERE0, "pyramex_url.txt")
SRC = os.environ.get("PYRAMEX_FEED_URL") or (open(_url_file, encoding="utf-8").read().strip() if os.path.exists(_url_file) else None)
MARKUP = float(os.environ.get("PYRAMEX_MARKUP_PERCENT") or "20")
MIN_OFFERS = 300  # захист: якщо у фіді менше — не перезаписуємо файл
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "pyramex.xml")


def download(url: str) -> bytes:
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (feed-bot)"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(10 * (attempt + 1))
    raise SystemExit(f"Не вдалося завантажити фід: {last}")


def main() -> None:
    if not SRC:
        raise SystemExit("Не задано PYRAMEX_FEED_URL")
    root = ET.fromstring(download(SRC))
    offers = root.findall(".//offer")
    rows = []
    seen = set()
    for el in offers:
        code = (el.findtext("vendorCode") or "").strip()
        price_txt = (el.findtext("price") or "").strip()
        if not code or not price_txt or code in seen:
            continue
        try:
            price = float(price_txt)
        except ValueError:
            continue
        seen.add(code)
        new_price = int(round(price * (1 + MARKUP / 100.0)))
        avail = "true" if el.get("available") == "true" else "false"
        name = (el.findtext("name_ua") or el.findtext("name") or code).strip()
        # Окуляри: завжди "в наявності" (відправка до 4 робочих днів). Захист слуху — статус постачальника.
        if not re.search(r"навушник|наушник|беруш|слух", name, re.I):
            avail = "true"
        rows.append((code, new_price, avail, name))
    if len(rows) < MIN_OFFERS:
        raise SystemExit(f"Підозріло мало позицій у фіді ({len(rows)}), файл не оновлено")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    out = [f'<?xml version="1.0" encoding="UTF-8"?>\n<yml_catalog date="{now}">\n<shop>\n<name>OpticStor</name>\n'
           '<company>OpticStor</company>\n<url>https://opticstor.prom.ua/</url>\n'
           '<currencies><currency id="UAH" rate="1"/></currencies>\n'
           '<categories><category id="1">Товари</category></categories>\n<offers>\n']
    for code, price, avail, name in rows:
        c = escape(code)
        out.append(f'<offer id="{c}" available="{avail}"><price>{price}</price><currencyId>UAH</currencyId>'
                   f'<categoryId>1</categoryId><vendorCode>{c}</vendorCode><name>{escape(name)}</name></offer>\n')
    out.append("</offers>\n</shop>\n</yml_catalog>\n")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("".join(out))
    print(f"Записано {len(rows)} позицій у {OUT}")


if __name__ == "__main__":
    main()
